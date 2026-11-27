"""Implementações SQLite para Relatórios Gerenciais e Rendimento de Torra."""
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from src.domain.models.registro_rendimento import RegistroRendimento
from src.domain.repositories.relatorio_repository import (
    RelatorioRepository,
    RendimentoRepository,
)
from src.infrastructure.database.connection import DatabaseManager


class SqliteRendimentoRepository(RendimentoRepository):
    """Persistência do módulo desacoplado de quebra/rendimento pós-torra."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def salvar(self, registro: RegistroRendimento) -> RegistroRendimento:
        agora = datetime.now().isoformat()
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO registros_rendimento (
                    data_torra, cliente_id, ordem_servico_id, lote_descricao,
                    peso_verde_kg, peso_torrado_kg, quebra_percentual, observacoes, criado_em
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    registro.data_torra.isoformat(),
                    registro.cliente_id,
                    registro.ordem_servico_id,
                    registro.lote_descricao,
                    str(registro.peso_verde_kg),
                    str(registro.peso_torrado_kg),
                    str(registro.quebra_percentual),
                    registro.observacoes,
                    agora,
                ),
            )
            registro.id = cursor.lastrowid
            registro.criado_em = datetime.fromisoformat(agora)
        return registro

    def listar_todos(self, cliente_id: Optional[int] = None) -> List[Dict[str, Any]]:
        query = """
            SELECT r.*, c.nome AS cliente_nome
            FROM registros_rendimento r
            LEFT JOIN clientes c ON r.cliente_id = c.id
            WHERE 1=1
        """
        params: List[Any] = []
        if cliente_id is not None:
            query += " AND r.cliente_id = ?"
            params.append(cliente_id)
        query += " ORDER BY r.data_torra DESC, r.id DESC"

        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def excluir(self, registro_id: int) -> bool:
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM registros_rendimento WHERE id = ?", (registro_id,))
            return cursor.rowcount > 0


class SqliteRelatorioRepository(RelatorioRepository):
    """Consultas agregadas otimizadas para relatórios de faturamento e volume."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def faturamento_mensal(self, ano: int) -> List[Dict[str, Any]]:
        """Retorna todas as ordens do ano para agregação exata com Decimal na aplicação."""
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT strftime('%m', data_entrada) AS mes,
                       peso_kg_verde, preco_unitario_congelado, desconto, status
                FROM ordens_servico
                WHERE data_entrada LIKE ?
                """,
                (f"{ano:04d}-%",),
            )
            return [dict(r) for r in cursor.fetchall()]

    def faturamento_por_cliente(
        self, ano: Optional[int] = None, mes: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        query = """
            SELECT o.cliente_id, c.nome AS cliente_nome, c.tipo AS cliente_tipo,
                   o.peso_kg_verde, o.preco_unitario_congelado, o.desconto, o.status
            FROM ordens_servico o
            INNER JOIN clientes c ON o.cliente_id = c.id
            WHERE 1=1
        """
        params: List[Any] = []
        if ano and mes:
            query += " AND o.data_entrada LIKE ?"
            params.append(f"{ano:04d}-{mes:02d}%")
        elif ano:
            query += " AND o.data_entrada LIKE ?"
            params.append(f"{ano:04d}%")

        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]

    def servicos_por_tipo(
        self, ano: Optional[int] = None, mes: Optional[int] = None, cliente_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        query = """
            SELECT s.nome AS servico_nome,
                   o.peso_kg_verde, o.preco_unitario_congelado, o.desconto, o.status
            FROM ordens_servico o
            INNER JOIN tipos_servico s ON o.tipo_servico_id = s.id
            WHERE 1=1
        """
        params: List[Any] = []
        if ano and mes:
            query += " AND o.data_entrada LIKE ?"
            params.append(f"{ano:04d}-{mes:02d}%")
        elif ano:
            query += " AND o.data_entrada LIKE ?"
            params.append(f"{ano:04d}%")
        if cliente_id:
            query += " AND o.cliente_id = ?"
            params.append(cliente_id)

        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]

    def detalhamento_cliente(
        self, cliente_id: int, ano: Optional[int] = None, mes: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        query = """
            SELECT o.id, o.data_entrada, c.nome AS cliente_nome, s.nome AS servico_nome,
                   o.peso_kg_verde, o.preco_unitario_congelado, o.desconto, o.status, o.observacoes
            FROM ordens_servico o
            INNER JOIN clientes c ON o.cliente_id = c.id
            INNER JOIN tipos_servico s ON o.tipo_servico_id = s.id
            WHERE o.cliente_id = ?
        """
        params: List[Any] = [cliente_id]
        if ano and mes:
            query += " AND o.data_entrada LIKE ?"
            params.append(f"{ano:04d}-{mes:02d}%")
        elif ano:
            query += " AND o.data_entrada LIKE ?"
            params.append(f"{ano:04d}%")
        query += " ORDER BY o.data_entrada DESC, o.id DESC"

        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
