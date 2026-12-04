"""Testes unitários do Módulo Desacoplado de Rendimento de Torra."""
from datetime import date
from decimal import Decimal

import pytest

from src.domain.models.registro_rendimento import RegistroRendimento


def test_calculo_quebra_percentual_exato():
    # 60 kg verde -> 50.40 kg torrado = 9.60 kg perda = 16.00% quebra
    reg = RegistroRendimento(
        data_torra=date(2026, 11, 27),
        peso_verde_kg=Decimal("60.00"),
        peso_torrado_kg=Decimal("50.40"),
        lote_descricao="Gourmet Lote 1626",
    )
    assert reg.perda_kg == Decimal("9.60")
    assert reg.quebra_percentual == Decimal("16.00")


def test_peso_torrado_maior_que_verde_deve_falhar():
    with pytest.raises(ValueError, match="peso torrado não pode ser maior"):
        RegistroRendimento(
            data_torra=date(2026, 11, 27),
            peso_verde_kg=Decimal("50.00"),
            peso_torrado_kg=Decimal("55.00"),
        )
