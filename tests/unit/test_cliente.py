"""Testes unitários da entidade Cliente."""
import pytest

from src.domain.enums.tipo_cliente import TipoCliente
from src.domain.models.cliente import Cliente


def test_criar_cliente_valido():
    cliente = Cliente(nome="Fazenda Vista Linda", tipo=TipoCliente.MENSALISTA, telefone="11999998888")
    assert cliente.nome == "Fazenda Vista Linda"
    assert cliente.tipo == TipoCliente.MENSALISTA
    assert cliente.telefone == "11999998888"
    assert cliente.ativo is True

def test_criar_cliente_nome_vazio_deve_falhar():
    with pytest.raises(ValueError, match="nome do cliente é obrigatório"):
        Cliente(nome="   ")

def test_criar_cliente_string_tipo_converte_para_enum():
    cliente = Cliente(nome="Café do Ponto", tipo="AVULSO")
    assert cliente.tipo == TipoCliente.AVULSO
