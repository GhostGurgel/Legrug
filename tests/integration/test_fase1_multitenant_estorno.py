"""Testes de integração da Fase 1 (Legrug v2.0): Multi-Tenant, Estorno Imutável e Backup Automático."""
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.application.dtos.fatura_dto import GerarFaturaDTO
from src.application.use_cases.fatura_use_cases import GerenciarFaturamentoUseCase
from src.domain.enums.status_servico import StatusServico
from src.domain.enums.tipo_cliente import TipoCliente
from src.domain.models.cliente import Cliente
from src.domain.models.ordem_servico import OrdemServico
from src.domain.models.tipo_servico import TipoServico
from src.infrastructure.database.backup_service import BackupService
from src.infrastructure.database.connection import DatabaseManager
from src.infrastructure.repositories.sqlite_cliente_repository import SqliteClienteRepository
from src.infrastructure.repositories.sqlite_fatura_repository import SqliteFaturaRepository
from src.infrastructure.repositories.sqlite_ordem_servico_repository import (
    SqliteOrdemServicoRepository,
)
from src.infrastructure.repositories.sqlite_tipo_servico_repository import (
    SqliteTipoServicoRepository,
)


def test_estorno_imutavel_preserva_registro_e_grava_auditoria():
    db = DatabaseManager(":memory:")
    c_r = SqliteClienteRepository(db)
    s_r = SqliteTipoServicoRepository(db)
    o_r = SqliteOrdemServicoRepository(db)
    f_r = SqliteFaturaRepository(db)

    cli = c_r.salvar(Cliente(nome="Produtor Exemplo", tipo=TipoCliente.MENSALISTA))
    srv = s_r.salvar(TipoServico(nome="T", preco_kg_verde=Decimal("6.00")))
    os1 = o_r.salvar(
        OrdemServico(
            cliente_id=cli.id,
            tipo_servico_id=srv.id,
            peso_kg_verde=Decimal("30.00"),
            preco_unitario_congelado=Decimal("6.00"),
            data_entrada=date(2026, 11, 27),
            status=StatusServico.FEITO,
        )
    )

    uc = GerenciarFaturamentoUseCase(f_r, o_r, c_r)
    fat = uc.gerar_fatura(GerarFaturaDTO(cliente_id=cli.id, ordem_ids=[os1.id]))

    # 1. Estornar fatura (zero DELETE físico!)
    assert uc.excluir_fatura(fat.id, motivo="Teste de estorno de nota") is True
    assert f_r.buscar_por_id(fat.id) is None  # Não aparece como ativa
    assert o_r.buscar_por_id(os1.id).fatura_id is None  # OS liberada

    # 2. Verificar que a fatura ainda existe fisicamente no SQLite marcada como ESTORNADA
    with db.session() as conn:
        row = conn.execute("SELECT status, estornado, motivo_estorno FROM faturas_cobranca WHERE id = ?", (fat.id,)).fetchone()
        assert row["status"] == "ESTORNADA"
        assert row["estornado"] == 1
        assert row["motivo_estorno"] == "Teste de estorno de nota"

    # 3. Estornar OS e verificar audit_log
    assert o_r.excluir(os1.id, motivo="Lançamento em duplicidade") is True
    assert o_r.buscar_por_id(os1.id) is None
    auditoria = db.listar_auditoria()
    assert len(auditoria) == 2
    assert auditoria[0]["acao"] == "ESTORNO"
    assert auditoria[0]["motivo"] == "Lançamento em duplicidade"


def test_backup_automatico_diario_e_idempotencia(tmp_path: Path):
    db_file = tmp_path / "legrug.db"
    bkp_dir = tmp_path / "backups"
    DatabaseManager(str(db_file))

    svc = BackupService(db_path=str(db_file), backup_dir=bkp_dir)
    r1 = svc.executar_backup_automatico_diario(manter_ultimos=30)
    assert r1["executado"] is True
    assert Path(bkp_dir / r1["arquivo"]).exists()

    # Segunda execução no mesmo dia não duplica
    r2 = svc.executar_backup_automatico_diario(manter_ultimos=30)
    assert r2["executado"] is False
