"""Testes de integração com SQLite para Ordens de Serviço."""
from datetime import date
from decimal import Decimal

import pytest

from src.domain.enums.status_servico import StatusServico
from src.domain.enums.tipo_cliente import TipoCliente
from src.domain.models.cliente import Cliente
from src.domain.models.ordem_servico import OrdemServico
from src.domain.models.tipo_servico import TipoServico
from src.infrastructure.database.connection import DatabaseManager
from src.infrastructure.repositories.sqlite_cliente_repository import (
    SqliteClienteRepository,
)
from src.infrastructure.repositories.sqlite_ordem_servico_repository import (
    SqliteOrdemServicoRepository,
)
from src.infrastructure.repositories.sqlite_tipo_servico_repository import (
    SqliteTipoServicoRepository,
)


@pytest.fixture
def db_completo():
    db = DatabaseManager(db_path=":memory:")
    c_repo = SqliteClienteRepository(db)
    s_repo = SqliteTipoServicoRepository(db)

    # Cadastrar cliente e serviço de teste
    c = c_repo.salvar(Cliente(nome="Produtor Exemplo", tipo=TipoCliente.MENSALISTA))
    s = s_repo.salvar(TipoServico(nome="Torra + Moagem", preco_kg_verde=Decimal("4.80")))
    return db, c.id, s.id

def test_persistencia_ordem_servico(db_completo):
    db, cliente_id, servico_id = db_completo
    repo = SqliteOrdemServicoRepository(db)

    os = OrdemServico(
        cliente_id=cliente_id,
        tipo_servico_id=servico_id,
        peso_kg_verde=Decimal("120.00"),
        preco_unitario_congelado=Decimal("4.80"),
        data_entrada=date(2026, 11, 15),
        desconto=Decimal("16.00"),
        observacoes="Lote especial",
    )

    salva = repo.salvar(os)
    assert salva.id is not None
    assert salva.id > 0

    # Busca por ID
    buscada = repo.buscar_por_id(salva.id)
    assert buscada is not None
    assert buscada.peso_kg_verde == Decimal("120.00")
    assert buscada.status == StatusServico.PARA_FAZER
    assert buscada.valor_total == Decimal("560.00")  # (120 * 4.80) - 16 = 576 - 16 = 560

    # Alternar status
    atualizada = repo.atualizar_status(salva.id, StatusServico.FEITO)
    assert atualizada is not None
    assert atualizada.status == StatusServico.FEITO

    # Listagem por mês/ano
    do_mes = repo.listar(mes=11, ano=2026)
    assert len(do_mes) == 1

    de_outro_mes = repo.listar(mes=10, ano=2026)
    assert len(de_outro_mes) == 0

    # Consulta com detalhes (Join)
    detalhes = repo.listar_com_detalhes(mes=11, ano=2026)
    assert len(detalhes) == 1
    assert detalhes[0]["cliente_nome"] == "Produtor Exemplo"
    assert detalhes[0]["servico_nome"] == "Torra + Moagem"
