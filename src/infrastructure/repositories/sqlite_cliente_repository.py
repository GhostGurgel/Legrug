"""Implementação SQLite do repositório de Clientes."""
from datetime import datetime
from typing import List, Optional

from src.domain.enums.tipo_cliente import TipoCliente
from src.domain.models.cliente import Cliente
from src.domain.repositories.cliente_repository import ClienteRepository
from src.infrastructure.database.connection import DatabaseManager


class SqliteClienteRepository(ClienteRepository):
    """Repositório de persistência de clientes em SQLite."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def salvar(self, cliente: Cliente) -> Cliente:
        agora = datetime.now().isoformat()
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            if cliente.id is None:
                cursor.execute(
                    """
                    INSERT INTO clientes (nome, tipo, telefone, email, observacoes, ativo, criado_em, atualizado_em)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cliente.nome,
                        cliente.tipo.value,
                        cliente.telefone,
                        cliente.email,
                        cliente.observacoes,
                        1 if cliente.ativo else 0,
                        agora,
                        agora,
                    ),
                )
                cliente.id = cursor.lastrowid
                cliente.criado_em = datetime.fromisoformat(agora)
                cliente.atualizado_em = datetime.fromisoformat(agora)
            else:
                cursor.execute(
                    """
                    UPDATE clientes
                    SET nome = ?, tipo = ?, telefone = ?, email = ?, observacoes = ?, ativo = ?, atualizado_em = ?
                    WHERE id = ?
                    """,
                    (
                        cliente.nome,
                        cliente.tipo.value,
                        cliente.telefone,
                        cliente.email,
                        cliente.observacoes,
                        1 if cliente.ativo else 0,
                        agora,
                        cliente.id,
                    ),
                )
                cliente.atualizado_em = datetime.fromisoformat(agora)
        return cliente

    def buscar_por_id(self, cliente_id: int) -> Optional[Cliente]:
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM clientes WHERE id = ?", (cliente_id,))
            row = cursor.fetchone()
            if not row:
                return None
            return self._mapear_linha(row)

    def buscar_por_nome(self, nome: str) -> Optional[Cliente]:
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM clientes WHERE LOWER(nome) = LOWER(?)", (nome.strip(),))
            row = cursor.fetchone()
            if not row:
                return None
            return self._mapear_linha(row)

    def listar_todos(self, apenas_ativos: bool = True) -> List[Cliente]:
        query = "SELECT * FROM clientes"
        params = []
        if apenas_ativos:
            query += " WHERE ativo = 1"
        query += " ORDER BY nome ASC"

        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [self._mapear_linha(r) for r in rows]

    def pesquisar(self, termo: str) -> List[Cliente]:
        termo_like = f"%{termo.strip()}%"
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM clientes WHERE nome LIKE ? AND ativo = 1 ORDER BY nome ASC",
                (termo_like,),
            )
            rows = cursor.fetchall()
            return [self._mapear_linha(r) for r in rows]

    def excluir(self, cliente_id: int, motivo: str = "Desativação de cliente") -> bool:
        """REGRA LEGRUG v2: Zero DELETE físico — desativa cliente preservando histórico das OSs."""
        agora = datetime.now().isoformat()
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE clientes SET ativo = 0, atualizado_em = ? WHERE id = ? AND ativo = 1",
                (agora, cliente_id),
            )
            if cursor.rowcount > 0:
                self.db_manager.registrar_auditoria(
                    conn, "cliente", cliente_id, "DESATIVACAO", motivo=motivo
                )
                return True
            return False

    @staticmethod
    def _mapear_linha(row) -> Cliente:
        return Cliente(
            id=row["id"],
            nome=row["nome"],
            tipo=TipoCliente(row["tipo"]),
            telefone=row["telefone"],
            email=row["email"],
            observacoes=row["observacoes"],
            ativo=bool(row["ativo"]),
            criado_em=datetime.fromisoformat(row["criado_em"]) if row["criado_em"] else None,
            atualizado_em=datetime.fromisoformat(row["atualizado_em"]) if row["atualizado_em"] else None,
        )
