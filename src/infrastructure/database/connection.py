"""Gerenciador de Conexão, Schema Multi-Tenant v2 e Trilha de Auditoria no SQLite."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Generator, Optional

from src.config import DATABASE_PATH
from src.shared.tenant import DEFAULT_EMPRESA_ID

SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS empresas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome_fantasia TEXT NOT NULL,
    cnpj TEXT,
    plano TEXT NOT NULL DEFAULT 'LOCAL',
    ativo INTEGER NOT NULL DEFAULT 1,
    criado_em TEXT NOT NULL
);

INSERT OR IGNORE INTO empresas (id, nome_fantasia, cnpj, plano, ativo, criado_em)
VALUES (1, 'Minha Torrefação', '00.000.000/0001-00', 'LOCAL', 1, '2026-01-01T00:00:00');

CREATE TABLE IF NOT EXISTS clientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    empresa_id INTEGER NOT NULL DEFAULT 1,
    nome TEXT NOT NULL UNIQUE,
    tipo TEXT NOT NULL DEFAULT 'AVULSO',
    telefone TEXT,
    email TEXT,
    observacoes TEXT,
    ativo INTEGER NOT NULL DEFAULT 1,
    criado_em TEXT NOT NULL,
    atualizado_em TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tipos_servico (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    empresa_id INTEGER NOT NULL DEFAULT 1,
    nome TEXT NOT NULL UNIQUE,
    preco_kg_verde TEXT NOT NULL,
    descricao TEXT,
    ativo INTEGER NOT NULL DEFAULT 1,
    criado_em TEXT NOT NULL,
    atualizado_em TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ordens_servico (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    empresa_id INTEGER NOT NULL DEFAULT 1,
    cliente_id INTEGER NOT NULL,
    tipo_servico_id INTEGER NOT NULL,
    peso_kg_verde TEXT NOT NULL,
    preco_unitario_congelado TEXT NOT NULL,
    data_entrada TEXT NOT NULL,
    desconto TEXT NOT NULL DEFAULT '0.00',
    status TEXT NOT NULL DEFAULT 'PARA_FAZER',
    observacoes TEXT,
    peso_torrado_kg TEXT,
    fatura_id INTEGER,
    estornado INTEGER NOT NULL DEFAULT 0,
    estornado_em TEXT,
    motivo_estorno TEXT,
    criado_em TEXT NOT NULL,
    atualizado_em TEXT NOT NULL,
    FOREIGN KEY (cliente_id) REFERENCES clientes(id),
    FOREIGN KEY (tipo_servico_id) REFERENCES tipos_servico(id)
);

CREATE TABLE IF NOT EXISTS faturas_cobranca (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    empresa_id INTEGER NOT NULL DEFAULT 1,
    numero_nota TEXT NOT NULL UNIQUE,
    cliente_id INTEGER NOT NULL,
    data_emissao TEXT NOT NULL,
    referencia_mes INTEGER,
    referencia_ano INTEGER,
    peso_total_kg TEXT NOT NULL,
    valor_bruto TEXT NOT NULL,
    desconto_extra TEXT NOT NULL DEFAULT '0.00',
    valor_liquido TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'EMITIDA',
    observacoes TEXT,
    estornado INTEGER NOT NULL DEFAULT 0,
    estornado_em TEXT,
    motivo_estorno TEXT,
    criado_em TEXT NOT NULL,
    pago_em TEXT,
    FOREIGN KEY (cliente_id) REFERENCES clientes(id)
);

CREATE TABLE IF NOT EXISTS configuracoes_empresa (
    chave TEXT PRIMARY KEY,
    empresa_id INTEGER NOT NULL DEFAULT 1,
    valor TEXT NOT NULL
);

INSERT OR IGNORE INTO configuracoes_empresa (chave, valor) VALUES
    ('nome_empresa', 'MINHA TORREFAÇÃO'),
    ('slogan', 'CAFÉS ESPECIAIS • GESTÃO DE TORREFAÇÃO'),
    ('endereco', 'Endereço não configurado'),
    ('cnpj', '00.000.000/0001-00'),
    ('telefone', '(00) 00000-0000'),
    ('email', 'contato@suatorrefacao.com.br'),
    ('chave_pix', 'Configure sua chave PIX em Dados da Nota'),
    ('responsavel', 'Responsável pela Torrefação');

CREATE TABLE IF NOT EXISTS registros_rendimento (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    empresa_id INTEGER NOT NULL DEFAULT 1,
    data_torra TEXT NOT NULL,
    cliente_id INTEGER,
    ordem_servico_id INTEGER,
    lote_descricao TEXT,
    peso_verde_kg TEXT NOT NULL,
    peso_torrado_kg TEXT NOT NULL,
    quebra_percentual TEXT NOT NULL,
    observacoes TEXT,
    estornado INTEGER NOT NULL DEFAULT 0,
    estornado_em TEXT,
    motivo_estorno TEXT,
    criado_em TEXT NOT NULL,
    FOREIGN KEY (cliente_id) REFERENCES clientes(id),
    FOREIGN KEY (ordem_servico_id) REFERENCES ordens_servico(id)
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    empresa_id INTEGER NOT NULL DEFAULT 1,
    entidade TEXT NOT NULL,
    entidade_id INTEGER NOT NULL,
    acao TEXT NOT NULL,
    motivo TEXT,
    dados_json TEXT,
    criado_em TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_clientes_nome ON clientes(nome);
CREATE INDEX IF NOT EXISTS idx_ordens_servico_cliente ON ordens_servico(cliente_id);
CREATE INDEX IF NOT EXISTS idx_ordens_servico_data ON ordens_servico(data_entrada);
CREATE INDEX IF NOT EXISTS idx_ordens_servico_status ON ordens_servico(status);
CREATE INDEX IF NOT EXISTS idx_ordens_servico_fatura ON ordens_servico(fatura_id);
CREATE INDEX IF NOT EXISTS idx_faturas_cliente ON faturas_cobranca(cliente_id);
CREATE INDEX IF NOT EXISTS idx_audit_empresa ON audit_log(empresa_id, criado_em DESC);
"""

# Colunas adicionadas na migração idempotente da v1.0 -> v2.0 (Fase 1)
MIGRACOES_V2 = [
    ("clientes", "empresa_id", "INTEGER NOT NULL DEFAULT 1"),
    ("tipos_servico", "empresa_id", "INTEGER NOT NULL DEFAULT 1"),
    ("ordens_servico", "empresa_id", "INTEGER NOT NULL DEFAULT 1"),
    ("ordens_servico", "estornado", "INTEGER NOT NULL DEFAULT 0"),
    ("ordens_servico", "estornado_em", "TEXT"),
    ("ordens_servico", "motivo_estorno", "TEXT"),
    ("ordens_servico", "peso_torrado_kg", "TEXT"),
    ("faturas_cobranca", "empresa_id", "INTEGER NOT NULL DEFAULT 1"),
    ("faturas_cobranca", "estornado", "INTEGER NOT NULL DEFAULT 0"),
    ("faturas_cobranca", "estornado_em", "TEXT"),
    ("faturas_cobranca", "motivo_estorno", "TEXT"),
    ("configuracoes_empresa", "empresa_id", "INTEGER NOT NULL DEFAULT 1"),
    ("registros_rendimento", "empresa_id", "INTEGER NOT NULL DEFAULT 1"),
    ("registros_rendimento", "estornado", "INTEGER NOT NULL DEFAULT 0"),
    ("registros_rendimento", "estornado_em", "TEXT"),
    ("registros_rendimento", "motivo_estorno", "TEXT"),
]


class DatabaseManager:
    """Responsável por gerenciar conexões SQLite, migrações v2 e trilha de auditoria."""

    def __init__(self, db_path: str = DATABASE_PATH) -> None:
        self.db_path = db_path
        self._memory_conn: Optional[sqlite3.Connection] = None
        if self.db_path == ":memory:":
            self._memory_conn = sqlite3.connect(":memory:", timeout=30.0)
            self._memory_conn.row_factory = sqlite3.Row
            self._memory_conn.execute("PRAGMA foreign_keys = ON;")
        else:
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.inicializar_banco()

    def get_connection(self) -> sqlite3.Connection:
        """Cria uma nova conexão com WAL mode e row factory (ou reutiliza conexão :memory:)."""
        if self._memory_conn is not None:
            return self._memory_conn
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        return conn

    @contextmanager
    def session(self) -> Generator[sqlite3.Connection, None, None]:
        """Context manager transacional com commit e rollback automático."""
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            if self._memory_conn is None:
                conn.close()

    def inicializar_banco(self) -> None:
        """Executa o script DDL inicial e aplica migrações idempotentes da v2.0."""
        with self.session() as conn:
            conn.executescript(SCHEMA_SQL)
            self._migrar_schema_v2(conn)

    @staticmethod
    def _migrar_schema_v2(conn: sqlite3.Connection) -> None:
        """Adiciona colunas de multi-tenant (empresa_id) e estorno sem perda de dados."""
        cache_colunas: Dict[str, set] = {}
        for tabela, coluna, definicao in MIGRACOES_V2:
            if tabela not in cache_colunas:
                rows = conn.execute(f"PRAGMA table_info({tabela})").fetchall()
                cache_colunas[tabela] = {r["name"] for r in rows}
            if coluna not in cache_colunas[tabela]:
                conn.execute(f"ALTER TABLE {tabela} ADD COLUMN {coluna} {definicao};")
                cache_colunas[tabela].add(coluna)

        # Índices compostos multi-tenant garantidos após migração das colunas
        conn.execute("CREATE INDEX IF NOT EXISTS idx_clientes_empresa ON clientes(empresa_id, nome);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ordens_empresa_estorno ON ordens_servico(empresa_id, estornado, data_entrada);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_faturas_empresa_estorno ON faturas_cobranca(empresa_id, estornado);")

    def registrar_auditoria(
        self,
        conn: sqlite3.Connection,
        entidade: str,
        entidade_id: int,
        acao: str,
        motivo: Optional[str] = None,
        dados: Optional[Dict[str, Any]] = None,
        empresa_id: int = DEFAULT_EMPRESA_ID,
    ) -> None:
        """Grava evento imutável na trilha de auditoria dentro da transação ativa."""
        conn.execute(
            """
            INSERT INTO audit_log (empresa_id, entidade, entidade_id, acao, motivo, dados_json, criado_em)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                empresa_id,
                entidade,
                entidade_id,
                acao,
                motivo,
                json.dumps(dados, ensure_ascii=False) if dados else None,
                datetime.now().isoformat(),
            ),
        )

    def listar_auditoria(
        self, empresa_id: int = DEFAULT_EMPRESA_ID, limite: int = 100
    ) -> list[Dict[str, Any]]:
        """Retorna os últimos eventos registrados na trilha de auditoria."""
        with self.session() as conn:
            rows = conn.execute(
                """
                SELECT id, empresa_id, entidade, entidade_id, acao, motivo, dados_json, criado_em
                FROM audit_log
                WHERE empresa_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (empresa_id, limite),
            ).fetchall()
            return [dict(r) for r in rows]
