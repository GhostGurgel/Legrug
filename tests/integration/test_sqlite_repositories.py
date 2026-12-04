"""Testes de integração com SQLite (em memória) para repositórios."""
from decimal import Decimal

import pytest

from src.domain.enums.tipo_cliente import TipoCliente
from src.domain.models.cliente import Cliente
from src.domain.models.tipo_servico import TipoServico
from src.infrastructure.database.connection import DatabaseManager
from src.infrastructure.repositories.sqlite_cliente_repository import (
    SqliteClienteRepository,
)
from src.infrastructure.repositories.sqlite_tipo_servico_repository import (
    SqliteTipoServicoRepository,
)


@pytest.fixture
def db_memoria():
    db = DatabaseManager(db_path=":memory:")
    return db

def test_persistencia_cliente(db_memoria):
    repo = SqliteClienteRepository(db_memoria)
    cliente = Cliente(
        nome="Sítio do Cedro",
        tipo=TipoCliente.MENSALISTA,
        telefone="35988887777",
        observacoes="Produtor especial",
    )
    salvo = repo.salvar(cliente)
    assert salvo.id is not None
    assert salvo.id > 0

    buscado = repo.buscar_por_id(salvo.id)
    assert buscado is not None
    assert buscado.nome == "Sítio do Cedro"
    assert buscado.tipo == TipoCliente.MENSALISTA
    assert buscado.telefone == "35988887777"

    # Atualização
    buscado.nome = "Sítio do Cedro Atualizado"
    buscado.telefone = "35999990000"
    atualizado = repo.salvar(buscado)
    assert atualizado.nome == "Sítio do Cedro Atualizado"

    # Listagem
    todos = repo.listar_todos()
    assert len(todos) == 1

def test_persistencia_tipo_servico(db_memoria):
    repo = SqliteTipoServicoRepository(db_memoria)
    servico = TipoServico(
        nome="Moagem e Empacotamento",
        preco_kg_verde=Decimal("3.75"),
        descricao="Serviço combinado",
    )
    salvo = repo.salvar(servico)
    assert salvo.id is not None
    assert salvo.id > 0

    buscado = repo.buscar_por_id(salvo.id)
    assert buscado is not None
    assert buscado.nome == "Moagem e Empacotamento"
    assert buscado.preco_kg_verde == Decimal("3.75")

    # Atualizar preço
    buscado.preco_kg_verde = Decimal("4.00")
    atualizado = repo.salvar(buscado)
    assert atualizado.preco_kg_verde == Decimal("4.00")

    # Buscar por nome
    por_nome = repo.buscar_por_nome("moagem e empacotamento")
    assert por_nome is not None
    assert por_nome.id == salvo.id
