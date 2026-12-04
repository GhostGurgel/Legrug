"""Testes unitários da entidade OrdemServico."""
from datetime import date
from decimal import Decimal

import pytest

from src.domain.enums.status_servico import StatusServico
from src.domain.models.ordem_servico import OrdemServico


def test_criar_ordem_servico_valida():
    os = OrdemServico(
        cliente_id=1,
        tipo_servico_id=2,
        peso_kg_verde=Decimal("60.00"),
        preco_unitario_congelado=Decimal("4.50"),
        data_entrada=date(2026, 11, 27),
        observacoes="Lote 0126 Gourmet",
    )
    assert os.cliente_id == 1
    assert os.tipo_servico_id == 2
    assert os.peso_kg_verde == Decimal("60.00")
    assert os.preco_unitario_congelado == Decimal("4.50")
    assert os.status == StatusServico.PARA_FAZER
    # 60 * 4.50 = 270.00
    assert os.valor_bruto == Decimal("270.00")
    assert os.valor_total == Decimal("270.00")

def test_ordem_servico_com_desconto():
    os = OrdemServico(
        cliente_id=1,
        tipo_servico_id=2,
        peso_kg_verde=Decimal("100.00"),
        preco_unitario_congelado=Decimal("5.00"),
        data_entrada=date(2026, 11, 27),
        desconto=Decimal("30.00"),
    )
    # 100 * 5 = 500 - 30 = 470
    assert os.valor_bruto == Decimal("500.00")
    assert os.valor_total == Decimal("470.00")

def test_ordem_servico_peso_zero_ou_negativo_deve_falhar():
    with pytest.raises(ValueError, match="peso de café verde deve ser positivo"):
        OrdemServico(
            cliente_id=1,
            tipo_servico_id=2,
            peso_kg_verde=Decimal("0.00"),
            preco_unitario_congelado=Decimal("4.50"),
            data_entrada=date(2026, 11, 27),
        )

def test_congelamento_de_preco_nao_muda_se_tabela_mudar():
    # Preço congelado na OS = 4.50
    os = OrdemServico(
        cliente_id=1,
        tipo_servico_id=2,
        peso_kg_verde=Decimal("60.00"),
        preco_unitario_congelado=Decimal("4.50"),
        data_entrada=date(2026, 11, 27),
    )
    assert os.valor_total == Decimal("270.00")
    # Mesmo que um serviço hipotético mude para 6.00 no sistema, a OS mantém o valor congelado
    assert os.preco_unitario_congelado == Decimal("4.50")
