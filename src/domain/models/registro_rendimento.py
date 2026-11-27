"""Entidade RegistroRendimento - Módulo desacoplado de quebra/perda pós-torra."""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Optional


@dataclass
class RegistroRendimento:
    """Registra o peso pós-torra para cálculo de quebra (%) sem afetar cobrança."""
    data_torra: date
    peso_verde_kg: Decimal
    peso_torrado_kg: Decimal
    cliente_id: Optional[int] = None
    ordem_servico_id: Optional[int] = None
    lote_descricao: Optional[str] = None
    observacoes: Optional[str] = None
    id: Optional[int] = None
    criado_em: Optional[datetime] = None

    def __post_init__(self) -> None:
        if not isinstance(self.peso_verde_kg, Decimal):
            self.peso_verde_kg = Decimal(str(self.peso_verde_kg))
        if not isinstance(self.peso_torrado_kg, Decimal):
            self.peso_torrado_kg = Decimal(str(self.peso_torrado_kg))
        self.validar()

    def validar(self) -> None:
        if self.peso_verde_kg <= Decimal("0.00"):
            raise ValueError("O peso de café verde deve ser maior que zero.")
        if self.peso_torrado_kg <= Decimal("0.00"):
            raise ValueError("O peso de café torrado deve ser maior que zero.")
        if self.peso_torrado_kg > self.peso_verde_kg:
            raise ValueError("O peso torrado não pode ser maior que o peso de café verde de entrada.")

    @property
    def perda_kg(self) -> Decimal:
        """Perda absoluta de massa em kg."""
        return (self.peso_verde_kg - self.peso_torrado_kg).quantize(Decimal("0.01"))

    @property
    def quebra_percentual(self) -> Decimal:
        """Fórmula oficial: ((PesoVerde - PesoTorrado) / PesoVerde) * 100."""
        pct = ((self.peso_verde_kg - self.peso_torrado_kg) / self.peso_verde_kg) * Decimal("100")
        return pct.quantize(Decimal("0.01"))
