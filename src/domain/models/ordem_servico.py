"""Entidade OrdemServico (OS) - Núcleo Operacional."""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from src.domain.enums.status_servico import StatusServico


@dataclass
class OrdemServico:
    """Representa a entrada e execução de um serviço de torrefação."""
    cliente_id: int
    tipo_servico_id: int
    peso_kg_verde: Decimal
    preco_unitario_congelado: Decimal
    data_entrada: date
    desconto: Decimal = Decimal("0.00")
    status: StatusServico = StatusServico.PARA_FAZER
    observacoes: Optional[str] = None
    peso_torrado_kg: Optional[Decimal] = None
    id: Optional[int] = None
    fatura_id: Optional[int] = None
    criado_em: Optional[datetime] = None
    atualizado_em: Optional[datetime] = None

    def __post_init__(self) -> None:
        if not isinstance(self.peso_kg_verde, Decimal):
            self.peso_kg_verde = Decimal(str(self.peso_kg_verde))
        if not isinstance(self.preco_unitario_congelado, Decimal):
            self.preco_unitario_congelado = Decimal(str(self.preco_unitario_congelado))
        if not isinstance(self.desconto, Decimal):
            self.desconto = Decimal(str(self.desconto))
        if self.peso_torrado_kg is not None and not isinstance(self.peso_torrado_kg, Decimal):
            self.peso_torrado_kg = Decimal(str(self.peso_torrado_kg))
        if isinstance(self.status, str):
            self.status = StatusServico(self.status)
        self.validar()

    def validar(self) -> None:
        if self.peso_kg_verde <= Decimal("0.00"):
            raise ValueError("O peso de café verde deve ser positivo.")
        if self.preco_unitario_congelado < Decimal("0.00"):
            raise ValueError("O preço unitário não pode ser negativo.")
        if self.desconto < Decimal("0.00"):
            raise ValueError("O desconto não pode ser negativo.")
        if self.peso_torrado_kg is not None:
            if self.peso_torrado_kg <= Decimal("0.00"):
                raise ValueError("O peso pós-torra deve ser maior que zero.")
            if self.peso_torrado_kg > self.peso_kg_verde:
                raise ValueError("O peso pós-torra não pode ser maior que o peso de café verde.")

    @property
    def quebra_percentual(self) -> Optional[Decimal]:
        """Calcula quebra (%) de massa pós-torra (estritamente informativo; não altera cobrança)."""
        if self.peso_torrado_kg is None:
            return None
        quebra = ((self.peso_kg_verde - self.peso_torrado_kg) / self.peso_kg_verde) * Decimal("100")
        return quebra.quantize(Decimal("0.01"))

    @property
    def valor_bruto(self) -> Decimal:
        return (self.peso_kg_verde * self.preco_unitario_congelado).quantize(Decimal("0.01"))

    @property
    def valor_total(self) -> Decimal:
        return max(Decimal("0.00"), self.valor_bruto - self.desconto).quantize(Decimal("0.01"))
