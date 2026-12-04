"""DTOs para entrada e saída da Tabela de Preços de Serviços."""
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass
class CriarTipoServicoDTO:
    nome: str
    preco_kg_verde: Decimal
    descricao: Optional[str] = None

@dataclass
class AtualizarTipoServicoDTO:
    id: int
    nome: str
    preco_kg_verde: Decimal
    descricao: Optional[str] = None
    ativo: bool = True

@dataclass
class TipoServicoOutputDTO:
    id: int
    nome: str
    preco_kg_verde: str
    preco_formatado: str
    descricao: Optional[str]
    ativo: bool
