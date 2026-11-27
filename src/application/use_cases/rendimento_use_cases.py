"""Casos de uso para o Módulo Desacoplado de Rendimento de Torra (Quebra %)."""
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional

from src.domain.models.registro_rendimento import RegistroRendimento
from src.domain.repositories.relatorio_repository import RendimentoRepository


class GerenciarRendimentoUseCase:
    """Controle opcional de quebra de massa pós-torra (independente da cobrança)."""

    def __init__(self, rendimento_repo: RendimentoRepository) -> None:
        self.rendimento_repo = rendimento_repo

    def registrar(
        self,
        data_torra: str,
        peso_verde_kg: Decimal,
        peso_torrado_kg: Decimal,
        cliente_id: Optional[int] = None,
        ordem_servico_id: Optional[int] = None,
        lote_descricao: Optional[str] = None,
        observacoes: Optional[str] = None,
    ) -> Dict[str, Any]:
        reg = RegistroRendimento(
            data_torra=date.fromisoformat(data_torra),
            peso_verde_kg=Decimal(str(peso_verde_kg)),
            peso_torrado_kg=Decimal(str(peso_torrado_kg)),
            cliente_id=cliente_id,
            ordem_servico_id=ordem_servico_id,
            lote_descricao=lote_descricao.strip() if lote_descricao else None,
            observacoes=observacoes.strip() if observacoes else None,
        )
        salvo = self.rendimento_repo.salvar(reg)
        return {
            "id": salvo.id,
            "data_torra": salvo.data_torra.isoformat(),
            "data_formatada": salvo.data_torra.strftime("%d/%m/%Y"),
            "peso_verde_kg": str(salvo.peso_verde_kg),
            "peso_torrado_kg": str(salvo.peso_torrado_kg),
            "perda_kg": str(salvo.perda_kg),
            "quebra_percentual": str(salvo.quebra_percentual),
            "lote_descricao": salvo.lote_descricao,
            "observacoes": salvo.observacoes,
        }

    def listar(self, cliente_id: Optional[int] = None) -> Dict[str, Any]:
        rows = self.rendimento_repo.listar_todos(cliente_id=cliente_id)
        itens = []
        soma_verde = Decimal("0.00")
        soma_torrado = Decimal("0.00")

        for r in rows:
            pv = Decimal(r["peso_verde_kg"])
            pt = Decimal(r["peso_torrado_kg"])
            qb = Decimal(r["quebra_percentual"])
            perda = (pv - pt).quantize(Decimal("0.01"))
            soma_verde += pv
            soma_torrado += pt
            dt = date.fromisoformat(r["data_torra"])

            itens.append({
                "id": r["id"],
                "data_torra": r["data_torra"],
                "data_formatada": dt.strftime("%d/%m/%Y"),
                "cliente_id": r["cliente_id"],
                "cliente_nome": r["cliente_nome"] or "Avulso / Interno",
                "lote_descricao": r["lote_descricao"] or "-",
                "peso_verde_formatado": f"{pv:.2f} kg".replace(".", ","),
                "peso_torrado_formatado": f"{pt:.2f} kg".replace(".", ","),
                "perda_formatada": f"{perda:.2f} kg".replace(".", ","),
                "quebra_percentual": str(qb),
                "quebra_formatada": f"{qb:.2f}%".replace(".", ","),
                "observacoes": r["observacoes"] or "-",
            })

        media_quebra = (
            (((soma_verde - soma_torrado) / soma_verde) * Decimal("100")).quantize(Decimal("0.01"))
            if soma_verde > 0
            else Decimal("0.00")
        )

        return {
            "media_quebra_formatada": f"{media_quebra:.2f}%".replace(".", ","),
            "total_registros": len(itens),
            "itens": itens,
        }

    def excluir(self, registro_id: int, motivo: str = "Estorno de registro de rendimento") -> bool:
        return self.rendimento_repo.excluir(registro_id, motivo=motivo)
