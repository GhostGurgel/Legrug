"""Interface abstrata para o repositório de Tipos de Serviço."""
from typing import List, Optional, Protocol

from src.domain.models.tipo_servico import TipoServico


class TipoServicoRepository(Protocol):
    """Contrato abstrato de persistência para a tabela de preços de serviços."""

    def salvar(self, tipo_servico: TipoServico) -> TipoServico:
        """Insere ou atualiza um tipo de serviço."""
        ...

    def buscar_por_id(self, tipo_servico_id: int) -> Optional[TipoServico]:
        """Busca serviço pelo identificador."""
        ...

    def buscar_por_nome(self, nome: str) -> Optional[TipoServico]:
        """Busca serviço exatamente pelo nome."""
        ...

    def listar_todos(self, apenas_ativos: bool = True) -> List[TipoServico]:
        """Retorna todos os serviços cadastrados na tabela de preços."""
        ...
