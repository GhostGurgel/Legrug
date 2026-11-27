"""Implementação SQLite do repositório de Ordens de Serviço."""
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from src.domain.enums.status_servico import StatusServico
from src.domain.models.ordem_servico import OrdemServico
from src.domain.repositories.ordem_servico_repository import OrdemServicoRepository
from src.infrastructure.database.connection import DatabaseManager

class SqliteOrdemServicoRepository(OrdemServicoRepository):
    """Repositório de ordens de serviço no SQLite."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def salvar(self, ordem: OrdemServico) -> OrdemServico:
        agora = datetime.now().isoformat()
        peso_str = str(ordem.peso_kg_verde)
        preco_str = str(ordem.preco_unitario_congelado)
        desc_str = str(ordem.desconto)
        data_str = ordem.data_entrada.isoformat()

        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            if ordem.id is None:
                cursor.execute(
                    """
                    INSERT INTO ordens_servico (
                        cliente_id, tipo_servico_id, peso_kg_verde, preco_unitario_congelado,
                        data_entrada, desconto, status, observacoes, fatura_id, criado_em, atualizado_em
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ordem.cliente_id,
                        ordem.tipo_servico_id,
                        peso_str,
                        preco_str,
                        data_str,
                        desc_str,
                        ordem.status.value,
                        ordem.observacoes,
                        ordem.fatura_id,
                        agora,
                        agora,
                    ),
                )
                ordem.id = cursor.lastrowid
                ordem.criado_em = datetime.fromisoformat(agora)
                ordem.atualizado_em = datetime.fromisoformat(agora)
            else:
                cursor.execute(
                    """
                    UPDATE ordens_servico
                    SET cliente_id = ?, tipo_servico_id = ?, peso_kg_verde = ?,
                        preco_unitario_congelado = ?, data_entrada = ?, desconto = ?,
                        status = ?, observacoes = ?, fatura_id = ?, atualizado_em = ?
                    WHERE id = ?
                    """,
                    (
                        ordem.cliente_id,
                        ordem.tipo_servico_id,
                        peso_str,
                        preco_str,
                        data_str,
                        desc_str,
                        ordem.status.value,
                        ordem.observacoes,
                        ordem.fatura_id,
                        agora,
                        ordem.id,
                    ),
                )
                ordem.atualizado_em = datetime.fromisoformat(agora)
        return ordem

    def buscar_por_id(self, ordem_id: int) -> Optional[OrdemServico]:
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM ordens_servico WHERE id = ?", (ordem_id,))
            row = cursor.fetchone()
            if not row:
                return None
            return self._mapear_linha(row)

    def listar(
        self,
        mes: Optional[int] = None,
        ano: Optional[int] = None,
        cliente_id: Optional[int] = None,
        status: Optional[StatusServico] = None,
    ) -> List[OrdemServico]:
        query = "SELECT * FROM ordens_servico WHERE 1=1"
        params: List[Any] = []

        if mes is not None and ano is not None:
            mes_str = f"{ano:04d}-{mes:02d}%"
            query += " AND data_entrada LIKE ?"
            params.append(mes_str)
        elif ano is not None:
            ano_str = f"{ano:04d}%"
            query += " AND data_entrada LIKE ?"
            params.append(ano_str)

        if cliente_id is not None:
            query += " AND cliente_id = ?"
            params.append(cliente_id)

        if status is not None:
            query += " AND status = ?"
            params.append(status.value)

        query += " ORDER BY data_entrada DESC, id DESC"

        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [self._mapear_linha(r) for r in rows]

    def listar_com_detalhes(
        self,
        mes: Optional[int] = None,
        ano: Optional[int] = None,
        cliente_id: Optional[int] = None,
        status: Optional[StatusServico] = None,
    ) -> List[Dict[str, Any]]:
        """Retorna as ordens com dados do cliente e serviço em uma única consulta otimizada."""
        query = """
            SELECT 
                o.*,
                c.nome AS cliente_nome,
                c.tipo AS cliente_tipo,
                s.nome AS servico_nome
            FROM ordens_servico o
            INNER JOIN clientes c ON o.cliente_id = c.id
            INNER JOIN tipos_servico s ON o.tipo_servico_id = s.id
            WHERE 1=1
        """
        params: List[Any] = []

        if mes is not None and ano is not None:
            mes_str = f"{ano:04d}-{mes:02d}%"
            query += " AND o.data_entrada LIKE ?"
            params.append(mes_str)
        elif ano is not None:
            ano_str = f"{ano:04d}%"
            query += " AND o.data_entrada LIKE ?"
            params.append(ano_str)

        if cliente_id is not None:
            query += " AND o.cliente_id = ?"
            params.append(cliente_id)

        if status is not None:
            query += " AND o.status = ?"
            params.append(status.value)

        query += " ORDER BY o.data_entrada DESC, o.id DESC"

        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

    def atualizar_status(self, ordem_id: int, novo_status: StatusServico) -> Optional[OrdemServico]:
        agora = datetime.now().isoformat()
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE ordens_servico SET status = ?, atualizado_em = ? WHERE id = ?",
                (novo_status.value, agora, ordem_id),
            )
            if cursor.rowcount == 0:
                return None
        return self.buscar_por_id(ordem_id)

    def excluir(self, ordem_id: int) -> bool:
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM ordens_servico WHERE id = ?", (ordem_id,))
            return cursor.rowcount > 0

    @staticmethod
    def _mapear_linha(row: Any) -> OrdemServico:
        return OrdemServico(
            id=row["id"],
            cliente_id=row["cliente_id"],
            tipo_servico_id=row["tipo_servico_id"],
            peso_kg_verde=Decimal(row["peso_kg_verde"]),
            preco_unitario_congelado=Decimal(row["preco_unitario_congelado"]),
            data_entrada=date.fromisoformat(row["data_entrada"]),
            desconto=Decimal(row["desconto"]),
            status=StatusServico(row["status"]),
            observacoes=row["observacoes"],
            fatura_id=row["fatura_id"],
            criado_em=datetime.fromisoformat(row["criado_em"]) if row["criado_em"] else None,
            atualizado_em=datetime.fromisoformat(row["atualizado_em"]) if row["atualizado_em"] else None,
        )
