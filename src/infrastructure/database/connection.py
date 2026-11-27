"""Gerenciador de Conexão e Schema do SQLite."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator
from src.config import DATABASE_PATH

SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS clientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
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
    nome TEXT NOT NULL UNIQUE,
    preco_kg_verde TEXT NOT NULL,
    descricao TEXT,
    ativo INTEGER NOT NULL DEFAULT 1,
    criado_em TEXT NOT NULL,
    atualizado_em TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ordens_servico (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id INTEGER NOT NULL,
    tipo_servico_id INTEGER NOT NULL,
    peso_kg_verde TEXT NOT NULL,
    preco_unitario_congelado TEXT NOT NULL,
    data_entrada TEXT NOT NULL,
    desconto TEXT NOT NULL DEFAULT '0.00',
    status TEXT NOT NULL DEFAULT 'PARA_FAZER',
    observacoes TEXT,
    fatura_id INTEGER,
    criado_em TEXT NOT NULL,
    atualizado_em TEXT NOT NULL,
    FOREIGN KEY (cliente_id) REFERENCES clientes(id),
    FOREIGN KEY (tipo_servico_id) REFERENCES tipos_servico(id)
);

CREATE INDEX IF NOT EXISTS idx_clientes_nome ON clientes(nome);
CREATE INDEX IF NOT EXISTS idx_ordens_servico_cliente ON ordens_servico(cliente_id);
CREATE INDEX IF NOT EXISTS idx_ordens_servico_data ON ordens_servico(data_entrada);
CREATE INDEX IF NOT EXISTS idx_ordens_servico_status ON ordens_servico(status);
"""

class DatabaseManager:
    """Responsável por gerenciar conexões SQLite e garantir a inicialização das tabelas."""

    def __init__(self, db_path: str = DATABASE_PATH) -> None:
        self.db_path = db_path
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.inicializar_banco()

    def get_connection(self) -> sqlite3.Connection:
        """Cria uma nova conexão com WAL mode e row factory."""
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        if self.db_path != ":memory:":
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
            conn.close()

    def inicializar_banco(self) -> None:
        """Executa o script DDL inicial se o schema ainda não existir."""
        with self.session() as conn:
            conn.executescript(SCHEMA_SQL)
