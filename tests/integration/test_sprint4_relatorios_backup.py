"""Testes de integração da Sprint 4: Relatórios, Rendimento e Backup Atômico."""
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.application.use_cases.relatorio_use_cases import GerarRelatoriosUseCase
from src.application.use_cases.rendimento_use_cases import GerenciarRendimentoUseCase
from src.domain.enums.status_servico import StatusServico
from src.domain.enums.tipo_cliente import TipoCliente
from src.domain.models.cliente import Cliente
from src.domain.models.ordem_servico import OrdemServico
from src.domain.models.tipo_servico import TipoServico
from src.infrastructure.database.backup_service import BackupService
from src.infrastructure.database.connection import DatabaseManager
from src.infrastructure.repositories.sqlite_cliente_repository import SqliteClienteRepository
from src.infrastructure.repositories.sqlite_ordem_servico_repository import (
    SqliteOrdemServicoRepository,
)
from src.infrastructure.repositories.sqlite_relatorio_repository import (
    SqliteRelatorioRepository,
    SqliteRendimentoRepository,
)
from src.infrastructure.repositories.sqlite_tipo_servico_repository import (
    SqliteTipoServicoRepository,
)


def test_relatorios_e_csv_e_rendimento():
    db = DatabaseManager(":memory:")
    c_repo = SqliteClienteRepository(db)
    s_repo = SqliteTipoServicoRepository(db)
    o_repo = SqliteOrdemServicoRepository(db)
    rel_repo = SqliteRelatorioRepository(db)
    rend_repo = SqliteRendimentoRepository(db)

    cli = c_repo.salvar(Cliente(nome="Produtor Exemplo", tipo=TipoCliente.MENSALISTA))
    srv = s_repo.salvar(TipoServico(nome="T Promo", preco_kg_verde=Decimal("5.00")))
    o_repo.salvar(
        OrdemServico(
            cliente_id=cli.id,
            tipo_servico_id=srv.id,
            peso_kg_verde=Decimal("60.00"),
            preco_unitario_congelado=Decimal("5.00"),
            data_entrada=date(2026, 11, 10),
            status=StatusServico.PAGO,
        )
    )

    rel_uc = GerarRelatoriosUseCase(rel_repo)
    mensal = rel_uc.painel_faturamento_mensal(2026)
    assert mensal["resumo"]["total_lotes"] == 1
    assert mensal["resumo"]["total_pago_formatado"] == "R$ 300,00"

    csv_out = rel_uc.exportar_clientes_csv(ano=2026)
    assert "Produtor Exemplo" in csv_out
    assert "R$ 300,00" in csv_out

    rend_uc = GerenciarRendimentoUseCase(rend_repo)
    reg = rend_uc.registrar(
        data_torra="2026-11-10",
        peso_verde_kg=Decimal("60.00"),
        peso_torrado_kg=Decimal("50.40"),
        cliente_id=cli.id,
        lote_descricao="Lote Teste",
    )
    assert reg["quebra_percentual"] == "16.00"
    lista = rend_uc.listar()
    assert lista["total_registros"] == 1
    assert lista["media_quebra_formatada"] == "16,00%"


def test_backup_e_restauracao_atomica(tmp_path: Path):
    db_file = tmp_path / "teste.db"
    bkp_dir = tmp_path / "backups"
    db = DatabaseManager(str(db_file))
    c_repo = SqliteClienteRepository(db)
    c_repo.salvar(Cliente(nome="Produtor Backup", tipo=TipoCliente.AVULSO))

    bkp_svc = BackupService(db_path=str(db_file), backup_dir=bkp_dir)
    info = bkp_svc.criar_backup()
    assert Path(info["caminho"]).exists()

    res = bkp_svc.restaurar_backup(info["arquivo"])
    assert "backup_preventivo" in res
    assert len(bkp_svc.listar_backups()) >= 2
