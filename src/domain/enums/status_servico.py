"""Enum de Status da Ordem de Serviço."""
from enum import Enum


class StatusServico(str, Enum):
    """Representa os estados possíveis de um serviço na torrefação."""
    PARA_FAZER = "PARA_FAZER"
    FEITO = "FEITO"
    PAGO = "PAGO"

    @property
    def label(self) -> str:
        labels = {
            self.PARA_FAZER: "Para Fazer",
            self.FEITO: "Feito",
            self.PAGO: "Pago",
        }
        return labels[self]
