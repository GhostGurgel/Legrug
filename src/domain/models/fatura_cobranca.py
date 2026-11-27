"""Entidade FaturaCobranca - Consolidação de serviços para emissão de Nota de Cobrança."""
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional


@dataclass
class FaturaCobranca:
    """Representa uma nota de cobrança (avulsa ou mensal consolidada)."""
    cliente_id: int
    data_emissao: date
    valor_bruto: Decimal
    peso_total_kg: Decimal
    itens_ids: List[int] = field(default_factory=list)
    desconto_extra: Decimal = Decimal("0.00")
    status: str = "EMITIDA"  # EMITIDA | PAGA
    numero_nota: Optional[str] = None
    referencia_mes: Optional[int] = None
    referencia_ano: Optional[int] = None
    observacoes: Optional[str] = None
    id: Optional[int] = None
    criado_em: Optional[datetime] = None
    pago_em: Optional[datetime] = None

    def __post_init__(self) -> None:
        if not isinstance(self.valor_bruto, Decimal):
            self.valor_bruto = Decimal(str(self.valor_bruto))
        if not isinstance(self.peso_total_kg, Decimal):
            self.peso_total_kg = Decimal(str(self.peso_total_kg))
        if not isinstance(self.desconto_extra, Decimal):
            self.desconto_extra = Decimal(str(self.desconto_extra))
        self.validar()

    def validar(self) -> None:
        if self.cliente_id <= 0:
            raise ValueError("Cliente inválido para emissão da fatura.")
        if self.valor_bruto < Decimal("0.00"):
            raise ValueError("O valor bruto da fatura não pode ser negativo.")
        if self.desconto_extra < Decimal("0.00"):
            raise ValueError("O desconto extra não pode ser negativo.")
        if self.peso_total_kg <= Decimal("0.00"):
            raise ValueError("O peso total da fatura deve ser superior a zero.")
        if self.status not in ("EMITIDA", "PAGA"):
            raise ValueError(f"Status de fatura inválido: {self.status}")

    @property
    def valor_liquido(self) -> Decimal:
        """Valor final a pagar após desconto extra da nota."""
        return max(Decimal("0.00"), self.valor_bruto - self.desconto_extra).quantize(Decimal("0.01"))
