"""Testes unitários de FaturaCobranca e resiliência do NotaCobrancaRenderer."""
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from src.domain.models.fatura_cobranca import FaturaCobranca
from src.infrastructure.pdf.nota_renderer import NotaCobrancaRenderer


def test_criar_fatura_valida_e_valor_liquido():
    fat = FaturaCobranca(
        cliente_id=15,
        data_emissao=date(2026, 11, 27),
        valor_bruto=Decimal("1106.25"),
        peso_total_kg=Decimal("221.25"),
        desconto_extra=Decimal("6.25"),
        itens_ids=[1, 2, 3],
    )
    assert fat.valor_liquido == Decimal("1100.00")
    assert fat.status == "EMITIDA"


def test_fatura_peso_invalido_deve_falhar():
    with pytest.raises(ValueError, match="peso total da fatura deve ser superior a zero"):
        FaturaCobranca(
            cliente_id=15,
            data_emissao=date(2026, 11, 27),
            valor_bruto=Decimal("100.00"),
            peso_total_kg=Decimal("0.00"),
        )


def test_renderer_usa_template_oficial_e_injeta_json():
    renderer = NotaCobrancaRenderer()
    html = renderer.renderizar_html({
        "numero_nota": "OS-2026-0001",
        "cliente_nome": "Produtor Exemplo",
        "valor_liquido_formatado": "R$ 1.106,25",
        "itens": [],
    })
    assert "OS-2026-0001" in html
    assert "Produtor Exemplo" in html
    assert "GRÃO A DOIS HUNTERS" in html


def test_renderer_fallback_quando_template_nao_existe():
    renderer = NotaCobrancaRenderer(templates_dir=Path("diretorio_inexistente_xyz"))
    html = renderer.renderizar_html({
        "numero_nota": "OS-2026-9999",
        "cliente_nome": "Cliente Fallback",
        "data_emissao_formatada": "27/11/2026",
        "valor_liquido_formatado": "R$ 500,00",
        "itens": [],
        "empresa": {"chave_pix": "pix@teste.com"},
    })
    assert "Modo Fallback Ativado" in html
    assert "OS-2026-9999" in html
    assert "Cliente Fallback" in html
