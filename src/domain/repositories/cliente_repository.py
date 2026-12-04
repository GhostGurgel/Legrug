"""Interface abstrata para o repositório de Clientes."""
from typing import List, Optional, Protocol

from src.domain.models.cliente import Cliente


class ClienteRepository(Protocol):
    """Contrato abstrato de persistência para a entidade Cliente."""

    def salvar(self, cliente: Cliente) -> Cliente:
        """Insere ou atualiza um cliente."""
        ...

    def buscar_por_id(self, cliente_id: int) -> Optional[Cliente]:
        """Recupera cliente pelo identificador."""
        ...

    def buscar_por_nome(self, nome: str) -> Optional[Cliente]:
        """Recupera cliente exatamente pelo nome."""
        ...

    def listar_todos(self, apenas_ativos: bool = True) -> List[Cliente]:
        """Lista os clientes cadastrados."""
        ...

    def pesquisar(self, termo: str) -> List[Cliente]:
        """Pesquisa clientes que contenham o termo no nome."""
        ...
