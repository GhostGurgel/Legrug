"""Contrato abstrato do repositório de Faturas de Cobrança."""
from typing import Any, Dict, List, Optional, Protocol

from src.domain.models.fatura_cobranca import FaturaCobranca


class FaturaRepository(Protocol):
    """Interface de persistência para faturas e baixa em lote."""

    def criar_fatura_com_ordens(
        self, fatura: FaturaCobranca, marcar_pago: bool = False
    ) -> FaturaCobranca:
        """Cria a fatura, vincula as ordens selecionadas e opcionalmente dá baixa em lote."""
        ...

    def marcar_fatura_paga_em_lote(self, fatura_id: int) -> Optional[FaturaCobranca]:
        """Altera atomicamente a fatura para PAGA e todas as suas OSs vinculadas para PAGO."""
        ...

    def buscar_por_id(self, fatura_id: int) -> Optional[Dict[str, Any]]:
        """Retorna os dados completos da fatura com nome/contato do cliente."""
        ...

    def buscar_itens_da_fatura(self, fatura_id: int) -> List[Dict[str, Any]]:
        """Retorna todas as ordens de serviço vinculadas à fatura."""
        ...

    def listar_todas(self, cliente_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """Lista histórico de faturas emitidas."""
        ...

    def excluir(self, fatura_id: int) -> bool:
        """Remove a fatura e desvincula atomicamente as ordens associadas."""
        ...

    def obter_config_empresa(self) -> Dict[str, str]:
        """Retorna dados institucionais e chave PIX da torrefação."""
        ...

    def salvar_config_empresa(self, dados: Dict[str, str]) -> Dict[str, str]:
        """Atualiza dados institucionais e chave PIX da torrefação."""
        ...
