"""Entidade Cliente."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from src.domain.enums.tipo_cliente import TipoCliente


@dataclass
class Cliente:
    """Entidade que representa um cliente da torrefação."""
    nome: str
    tipo: TipoCliente = TipoCliente.AVULSO
    telefone: Optional[str] = None
    email: Optional[str] = None
    observacoes: Optional[str] = None
    ativo: bool = True
    id: Optional[int] = None
    criado_em: Optional[datetime] = None
    atualizado_em: Optional[datetime] = None

    def __post_init__(self) -> None:
        self.validar()

    def validar(self) -> None:
        """Aplica regras de validação puras do domínio."""
        if not self.nome or not self.nome.strip():
            raise ValueError("O nome do cliente é obrigatório e não pode ser vazio.")
        self.nome = self.nome.strip()
        if isinstance(self.tipo, str):
            self.tipo = TipoCliente(self.tipo)
