"""DTOs para Faturamento e Emissão de Notas de Cobrança."""
from dataclasses import dataclass, field
from decimal import Decimal
from typing import List, Optional


@dataclass
class GerarFaturaDTO:
    cliente_id: int
    ordem_ids: List[int]
    desconto_extra: Decimal = Decimal("0.00")
    referencia_mes: Optional[int] = None
    referencia_ano: Optional[int] = None
    observacoes: Optional[str] = None
    marcar_pago: bool = False


@dataclass
class FaturaResumoOutputDTO:
    id: int
    numero_nota: str
    cliente_id: int
    cliente_nome: str
    data_emissao: str
    data_emissao_formatada: str
    referencia_texto: str
    qtd_itens: int
    peso_total_kg: str
    peso_total_formatado: str
    valor_bruto: str
    valor_bruto_formatado: str
    desconto_extra: str
    desconto_extra_formatado: str
    valor_liquido: str
    valor_liquido_formatado: str
    status: str
    observacoes: Optional[str] = None
    itens: List[dict] = field(default_factory=list)
