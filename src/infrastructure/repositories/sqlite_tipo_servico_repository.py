"""Implementação SQLite do repositório da Tabela de Preços de Serviços."""
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from src.domain.models.tipo_servico import TipoServico
from src.domain.repositories.tipo_servico_repository import TipoServicoRepository
from src.infrastructure.database.connection import DatabaseManager


class SqliteTipoServicoRepository(TipoServicoRepository):
    """Repositório de serviços e preços por kg verde em SQLite."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def salvar(self, tipo_servico: TipoServico) -> TipoServico:
        agora = datetime.now().isoformat()
        preco_str = str(tipo_servico.preco_kg_verde)

        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            if tipo_servico.id is None:
                cursor.execute(
                    """
                    INSERT INTO tipos_servico (nome, preco_kg_verde, descricao, ativo, criado_em, atualizado_em)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        tipo_servico.nome,
                        preco_str,
                        tipo_servico.descricao,
                        1 if tipo_servico.ativo else 0,
                        agora,
                        agora,
                    ),
                )
                tipo_servico.id = cursor.lastrowid
                tipo_servico.criado_em = datetime.fromisoformat(agora)
                tipo_servico.atualizado_em = datetime.fromisoformat(agora)
            else:
                cursor.execute(
                    """
                    UPDATE tipos_servico
                    SET nome = ?, preco_kg_verde = ?, descricao = ?, ativo = ?, atualizado_em = ?
                    WHERE id = ?
                    """,
                    (
                        tipo_servico.nome,
                        preco_str,
                        tipo_servico.descricao,
                        1 if tipo_servico.ativo else 0,
                        agora,
                        tipo_servico.id,
                    ),
                )
                tipo_servico.atualizado_em = datetime.fromisoformat(agora)
        return tipo_servico

    def buscar_por_id(self, tipo_servico_id: int) -> Optional[TipoServico]:
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tipos_servico WHERE id = ?", (tipo_servico_id,))
            row = cursor.fetchone()
            if not row:
                return None
            return self._mapear_linha(row)

    def buscar_por_nome(self, nome: str) -> Optional[TipoServico]:
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tipos_servico WHERE LOWER(nome) = LOWER(?)", (nome.strip(),))
            row = cursor.fetchone()
            if not row:
                return None
            return self._mapear_linha(row)

    def listar_todos(self, apenas_ativos: bool = True) -> List[TipoServico]:
        query = "SELECT * FROM tipos_servico"
        params = []
        if apenas_ativos:
            query += " WHERE ativo = 1"
        query += " ORDER BY nome ASC"

        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [self._mapear_linha(r) for r in rows]

    def excluir(self, tipo_servico_id: int, motivo: str = "Desativação na tabela de preços") -> bool:
        """REGRA LEGRUG v2: Zero DELETE físico — desativa serviço preservando histórico das OSs."""
        agora = datetime.now().isoformat()
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE tipos_servico SET ativo = 0, atualizado_em = ? WHERE id = ? AND ativo = 1",
                (agora, tipo_servico_id),
            )
            if cursor.rowcount > 0:
                self.db_manager.registrar_auditoria(
                    conn, "tipo_servico", tipo_servico_id, "DESATIVACAO", motivo=motivo
                )
                return True
            return False

    @staticmethod
    def _mapear_linha(row) -> TipoServico:
        return TipoServico(
            id=row["id"],
            nome=row["nome"],
            preco_kg_verde=Decimal(row["preco_kg_verde"]),
            descricao=row["descricao"],
            ativo=bool(row["ativo"]),
            criado_em=datetime.fromisoformat(row["criado_em"]) if row["criado_em"] else None,
            atualizado_em=datetime.fromisoformat(row["atualizado_em"]) if row["atualizado_em"] else None,
        )
