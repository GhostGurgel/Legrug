"""Testes de integração de Faturamento Consolidado e Baixa Atômica em Lote."""
from datetime import date
from decimal import Decimal

import pytest

from src.application.dtos.fatura_dto import GerarFaturaDTO
from src.application.use_cases.fatura_use_cases import GerenciarFaturamentoUseCase
from src.domain.enums.status_servico import StatusServico
from src.domain.enums.tipo_cliente import TipoCliente
from src.domain.models.cliente import Cliente
from src.domain.models.ordem_servico import OrdemServico
from src.domain.models.tipo_servico import TipoServico
from src.infrastructure.database.connection import DatabaseManager
from src.infrastructure.repositories.sqlite_cliente_repository import (
    SqliteClienteRepository,
)
from src.infrastructure.repositories.sqlite_fatura_repository import (
    SqliteFaturaRepository,
)
from src.infrastructure.repositories.sqlite_ordem_servico_repository import (
    SqliteOrdemServicoRepository,
)
from src.infrastructure.repositories.sqlite_tipo_servico_repository import (
    SqliteTipoServicoRepository,
)


@pytest.fixture
def ambiente_faturamento():
    db = DatabaseManager(db_path=":memory:")
    c_repo = SqliteClienteRepository(db)
    s_repo = SqliteTipoServicoRepository(db)
    o_repo = SqliteOrdemServicoRepository(db)
    f_repo = SqliteFaturaRepository(db)

    cliente = c_repo.salvar(Cliente(nome="Produtor Exemplo", tipo=TipoCliente.MENSALISTA, telefone="(00) 00000-0000"))
    servico = s_repo.salvar(TipoServico(nome="T Promo", preco_kg_verde=Decimal("5.00")))

    ordem_ids = []
    for dia in range(1, 6):
        os_salva = o_repo.salvar(
            OrdemServico(
                cliente_id=cliente.id,
                tipo_servico_id=servico.id,
                peso_kg_verde=Decimal("60.00"),
                preco_unitario_congelado=Decimal("5.00"),
                data_entrada=date(2026, 11, dia),
                status=StatusServico.FEITO,
                observacoes=f"Gourmet Lote 0{dia}",
            )
        )
        ordem_ids.append(os_salva.id)

    uc = GerenciarFaturamentoUseCase(f_repo, o_repo, c_repo)
    return uc, o_repo, cliente.id, ordem_ids


def test_fechamento_em_lote_5_servicos_e_baixa_atomica(ambiente_faturamento):
    uc, o_repo, cliente_id, ordem_ids = ambiente_faturamento

    # 1. Verifica que os 5 serviços aparecem como pendentes
    pendentes = uc.listar_pendentes_para_faturamento(cliente_id=cliente_id, mes=11, ano=2026)
    assert len(pendentes) == 5

    # 2. Gera fatura consolidada em aberto com os 5 lotes (5 * 60kg * R$ 5 = R$ 1.500,00)
    fatura = uc.gerar_fatura(
        GerarFaturaDTO(
            cliente_id=cliente_id,
            ordem_ids=ordem_ids,
            desconto_extra=Decimal("50.00"),
            referencia_mes=11,
            referencia_ano=2026,
            observacoes="Fechamento mensal de Novembro",
            marcar_pago=False,
        )
    )
    assert fatura.numero_nota == "OS-2026-0001"
    assert fatura.status == "EMITIDA"
    assert fatura.valor_bruto == "1500.00"
    assert fatura.valor_liquido == "1450.00"
    assert fatura.qtd_itens == 5

    # 3. Confirma pagamento em lote e verifica atomicidade nas 5 OSs
    nota_paga = uc.confirmar_pagamento_em_lote(fatura.id)
    assert nota_paga is not None
    assert nota_paga["status"] == "PAGA"
    assert len(nota_paga["itens"]) == 5

    for oid in ordem_ids:
        ordem = o_repo.buscar_por_id(oid)
        assert ordem is not None
        assert ordem.status == StatusServico.PAGO
        assert ordem.fatura_id == fatura.id

    # 4. Nenhuma ordem pendente deve restar para o cliente no mês
    pendentes_apos = uc.listar_pendentes_para_faturamento(cliente_id=cliente_id, mes=11, ano=2026)
    assert len(pendentes_apos) == 0
