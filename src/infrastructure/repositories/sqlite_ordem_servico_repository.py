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
        torrado_str = str(ordem.peso_torrado_kg) if ordem.peso_torrado_kg is not None else None

        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            if ordem.id is None:
                cursor.execute(
                    """
                    INSERT INTO ordens_servico (
                        cliente_id, tipo_servico_id, peso_kg_verde, preco_unitario_congelado,
                        data_entrada, desconto, status, observacoes, peso_torrado_kg, fatura_id, criado_em, atualizado_em
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                        torrado_str,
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
                        status = ?, observacoes = ?, peso_torrado_kg = ?, fatura_id = ?, atualizado_em = ?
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
                        torrado_str,
                        ordem.fatura_id,
                        agora,
                        ordem.id,
                    ),
                )
                ordem.atualizado_em = datetime.fromisoformat(agora)
        return ordem

    def buscar_por_id(self, ordem_id: int, empresa_id: int = 1) -> Optional[OrdemServico]:
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM ordens_servico WHERE id = ? AND empresa_id = ? AND estornado = 0",
                (ordem_id, empresa_id),
            )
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
        empresa_id: int = 1,
    ) -> List[OrdemServico]:
        query = "SELECT * FROM ordens_servico WHERE empresa_id = ? AND estornado = 0"
        params: List[Any] = [empresa_id]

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
        empresa_id: int = 1,
    ) -> List[Dict[str, Any]]:
        """Retorna as ordens ativas (não estornadas) com dados do cliente e serviço."""
        query = """
            SELECT
                o.*,
                c.nome AS cliente_nome,
                c.tipo AS cliente_tipo,
                s.nome AS servico_nome
            FROM ordens_servico o
            INNER JOIN clientes c ON o.cliente_id = c.id
            INNER JOIN tipos_servico s ON o.tipo_servico_id = s.id
            WHERE o.empresa_id = ? AND o.estornado = 0
        """
        params: List[Any] = [empresa_id]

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

    def atualizar_rendimento(self, ordem_id: int, peso_torrado_kg: Optional[Decimal]) -> Optional[OrdemServico]:
        agora = datetime.now().isoformat()
        torrado_str = str(peso_torrado_kg) if peso_torrado_kg is not None else None
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE ordens_servico SET peso_torrado_kg = ?, atualizado_em = ? WHERE id = ? AND estornado = 0",
                (torrado_str, agora, ordem_id),
            )
            if cursor.rowcount == 0:
                return None
        return self.buscar_por_id(ordem_id)

    def excluir(self, ordem_id: int, motivo: str = "Estorno operacional", empresa_id: int = 1) -> bool:
        """REGRA LEGRUG v2: Zero DELETE físico — realiza estorno imutável com auditoria."""
        agora = datetime.now().isoformat()
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE ordens_servico
                SET estornado = 1, estornado_em = ?, motivo_estorno = ?, atualizado_em = ?
                WHERE id = ? AND empresa_id = ? AND estornado = 0
                """,
                (agora, motivo, agora, ordem_id, empresa_id),
            )
            if cursor.rowcount > 0:
                self.db_manager.registrar_auditoria(
                    conn, "ordem_servico", ordem_id, "ESTORNO", motivo=motivo, empresa_id=empresa_id
                )
                return True
            return False

    def excluir_em_lote(
        self, ordem_ids: List[int], motivo: str = "Estorno em lote", empresa_id: int = 1
    ) -> int:
        """REGRA LEGRUG v2: Estorno atômico em lote (zero DELETE físico) com trilha de auditoria."""
        ids_unicos = [int(i) for i in dict.fromkeys(ordem_ids) if int(i) > 0]
        if not ids_unicos:
            return 0
        agora = datetime.now().isoformat()
        estornadas = 0
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            for oid in ids_unicos:
                cursor.execute(
                    """
                    UPDATE ordens_servico
                    SET estornado = 1, estornado_em = ?, motivo_estorno = ?, atualizado_em = ?
                    WHERE id = ? AND empresa_id = ? AND estornado = 0
                    """,
                    (agora, motivo, agora, oid, empresa_id),
                )
                if cursor.rowcount > 0:
                    self.db_manager.registrar_auditoria(
                        conn, "ordem_servico", oid, "ESTORNO_LOTE", motivo=motivo, empresa_id=empresa_id
                    )
                    estornadas += 1
        return estornadas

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
            peso_torrado_kg=Decimal(row["peso_torrado_kg"]) if "peso_torrado_kg" in row.keys() and row["peso_torrado_kg"] is not None else None,
            fatura_id=row["fatura_id"],
            criado_em=datetime.fromisoformat(row["criado_em"]) if row["criado_em"] else None,
            atualizado_em=datetime.fromisoformat(row["atualizado_em"]) if row["atualizado_em"] else None,
        )
