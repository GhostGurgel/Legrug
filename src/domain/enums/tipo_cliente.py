"""Enum de Tipo de Cliente."""
from enum import Enum


class TipoCliente(str, Enum):
    """Classificação de cobrança do cliente."""
    AVULSO = "AVULSO"          # Paga na retirada/entrega do lote
    MENSALISTA = "MENSALISTA"  # Acumula no mês e fecha via nota consolidada

    @property
    def label(self) -> str:
        labels = {
            self.AVULSO: "Avulso",
            self.MENSALISTA: "Mensalista / Grande Cliente",
        }
        return labels[self]
