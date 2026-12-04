"""Testes unitários da entidade TipoServico e cálculo de valores por kg verde."""
from decimal import Decimal

import pytest

from src.domain.models.tipo_servico import TipoServico


def test_criar_tipo_servico_valido():
    servico = TipoServico(nome="Torra Artesanal", preco_kg_verde=Decimal("4.50"))
    assert servico.nome == "Torra Artesanal"
    assert servico.preco_kg_verde == Decimal("4.50")
    assert servico.ativo is True

def test_preco_negativo_deve_falhar():
    with pytest.raises(ValueError, match="preço por kg verde não pode ser negativo"):
        TipoServico(nome="Torra Especial", preco_kg_verde=Decimal("-1.00"))

def test_calcular_valor_por_kg_verde():
    servico = TipoServico(nome="Torra Padrão", preco_kg_verde=Decimal("5.00"))
    # 60 kg de café verde * R$ 5,00/kg = R$ 300,00
    valor = servico.calcular_valor(peso_kg_verde=Decimal("60.00"))
    assert valor == Decimal("300.00")

def test_calcular_valor_com_desconto():
    servico = TipoServico(nome="Torra Padrão", preco_kg_verde=Decimal("5.00"))
    # 60 kg * 5,00 = 300,00 - 20,00 de desconto = 280,00
    valor = servico.calcular_valor(peso_kg_verde=Decimal("60.00"), desconto=Decimal("20.00"))
    assert valor == Decimal("280.00")

def test_calcular_valor_com_peso_invalido():
    servico = TipoServico(nome="Torra Padrão", preco_kg_verde=Decimal("5.00"))
    with pytest.raises(ValueError, match="peso de café verde deve ser superior a zero"):
        servico.calcular_valor(peso_kg_verde=Decimal("0.00"))
