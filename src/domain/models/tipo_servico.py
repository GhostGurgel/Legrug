"""Entidade TipoServico com precificação por kg verde."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


@dataclass
class TipoServico:
    """Entidade que representa um serviço oferecido pela torrefação e seu preço por kg verde."""
    nome: str
    preco_kg_verde: Decimal
    descricao: Optional[str] = None
    ativo: bool = True
    id: Optional[int] = None
    criado_em: Optional[datetime] = None
    atualizado_em: Optional[datetime] = None

    def __post_init__(self) -> None:
        if not isinstance(self.preco_kg_verde, Decimal):
            self.preco_kg_verde = Decimal(str(self.preco_kg_verde))
        self.validar()

    def validar(self) -> None:
        """Validações de negócio."""
        if not self.nome or not self.nome.strip():
            raise ValueError("O nome do serviço é obrigatório.")
        self.nome = self.nome.strip()
        if self.preco_kg_verde < Decimal("0.00"):
            raise ValueError("O preço por kg verde não pode ser negativo.")

    def calcular_valor(self, peso_kg_verde: Decimal, desconto: Decimal = Decimal("0.00")) -> Decimal:
        """Calcula o valor total do serviço com base no peso de entrada e desconto."""
        if peso_kg_verde <= Decimal("0.00"):
            raise ValueError("O peso de café verde deve ser superior a zero.")
        bruto = peso_kg_verde * self.preco_kg_verde
        liquido = bruto - desconto
        return max(Decimal("0.00"), liquido)
