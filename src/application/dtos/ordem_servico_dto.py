"""DTOs para Ordens de Serviço."""
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass
class CriarOrdemServicoDTO:
    cliente_id: int
    tipo_servico_id: int
    peso_kg_verde: Decimal
    data_entrada: str  # YYYY-MM-DD
    desconto: Decimal = Decimal("0.00")
    observacoes: Optional[str] = None
    peso_torrado_kg: Optional[Decimal] = None
    desconto_percentual: Optional[Decimal] = None


@dataclass
class AtualizarOrdemServicoDTO:
    id: int
    cliente_id: int
    tipo_servico_id: int
    peso_kg_verde: Decimal
    data_entrada: str  # YYYY-MM-DD
    desconto: Decimal = Decimal("0.00")
    observacoes: Optional[str] = None
    desconto_percentual: Optional[Decimal] = None

@dataclass
class OrdemServicoOutputDTO:
    id: int
    cliente_id: int
    cliente_nome: str
    cliente_tipo: str
    tipo_servico_id: int
    servico_nome: str
    peso_kg_verde: str
    peso_formatado: str
    preco_unitario: str
    preco_unitario_formatado: str
    data_entrada: str
    data_entrada_formatada: str
    desconto: str
    desconto_formatado: str
    valor_bruto: str
    valor_bruto_formatado: str
    valor_total: str
    valor_total_formatado: str
    status: str
    status_label: str
    observacoes: Optional[str]
    peso_torrado_kg: Optional[str] = None
    peso_torrado_formatado: Optional[str] = None
    quebra_percentual: Optional[str] = None
