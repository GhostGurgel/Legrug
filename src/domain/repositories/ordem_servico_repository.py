"""Contrato abstrato do repositório de Ordens de Serviço."""
from typing import Any, Dict, List, Optional, Protocol

from src.domain.enums.status_servico import StatusServico
from src.domain.models.ordem_servico import OrdemServico


class OrdemServicoRepository(Protocol):
    """Interface de persistência para as Ordens de Serviço."""

    def salvar(self, ordem: OrdemServico) -> OrdemServico:
        """Insere ou atualiza uma ordem de serviço."""
        ...

    def buscar_por_id(self, ordem_id: int) -> Optional[OrdemServico]:
        """Recupera ordem pelo ID."""
        ...

    def listar(
        self,
        mes: Optional[int] = None,
        ano: Optional[int] = None,
        cliente_id: Optional[int] = None,
        status: Optional[StatusServico] = None,
    ) -> List[OrdemServico]:
        """Lista ordens com filtros opcionais de período, cliente e status."""
        ...

    def listar_com_detalhes(
        self,
        mes: Optional[int] = None,
        ano: Optional[int] = None,
        cliente_id: Optional[int] = None,
        status: Optional[StatusServico] = None,
    ) -> List[Dict[str, Any]]:
        """Lista ordens enriquecidas com dados de cliente e serviço."""
        ...

    def atualizar_status(self, ordem_id: int, novo_status: StatusServico) -> Optional[OrdemServico]:
        """Atualiza o status de uma ordem de forma atômica."""
        ...

    def excluir(self, ordem_id: int) -> bool:
        """Remove uma ordem de serviço."""
        ...
