"""Casos de uso para Faturamento Individual, Fechamento Mensal em Lote e Emissão de Notas."""
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional

from src.application.dtos.fatura_dto import FaturaResumoOutputDTO, GerarFaturaDTO
from src.domain.models.fatura_cobranca import FaturaCobranca
from src.domain.repositories.cliente_repository import ClienteRepository
from src.domain.repositories.fatura_repository import FaturaRepository
from src.domain.repositories.ordem_servico_repository import OrdemServicoRepository

MESES_NOMES = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro",
}


def _fmt_brl(valor: Decimal) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _fmt_kg(peso: Decimal) -> str:
    return f"{peso:,.2f} kg".replace(",", "X").replace(".", ",").replace("X", ".")


class GerenciarFaturamentoUseCase:
    """Orquestrador de fechamento de cobrança, baixa em lote e payload de nota PDF."""

    def __init__(
        self,
        fatura_repo: FaturaRepository,
        ordem_repo: OrdemServicoRepository,
        cliente_repo: ClienteRepository,
    ) -> None:
        self.fatura_repo = fatura_repo
        self.ordem_repo = ordem_repo
        self.cliente_repo = cliente_repo

    def listar_pendentes_para_faturamento(
        self,
        cliente_id: Optional[int] = None,
        mes: Optional[int] = None,
        ano: Optional[int] = None,
        incluir_para_fazer: bool = True,
    ) -> List[Dict[str, Any]]:
        """Lista ordens ainda não pagas (FEITO e opcionalmente PARA_FAZER) para seleção em lote."""
        linhas = self.ordem_repo.listar_com_detalhes(mes=mes, ano=ano, cliente_id=cliente_id)
        pendentes = []
        for r in linhas:
            if r["status"] == "PAGO":
                continue
            if not incluir_para_fazer and r["status"] == "PARA_FAZER":
                continue

            peso = Decimal(r["peso_kg_verde"])
            preco = Decimal(r["preco_unitario_congelado"])
            desc = Decimal(r["desconto"])
            total = max(Decimal("0.00"), (peso * preco) - desc)
            dt_obj = date.fromisoformat(r["data_entrada"])

            pendentes.append({
                "id": r["id"],
                "cliente_id": r["cliente_id"],
                "cliente_nome": r["cliente_nome"],
                "cliente_tipo": r["cliente_tipo"],
                "servico_nome": r["servico_nome"],
                "data_entrada": r["data_entrada"],
                "data_entrada_formatada": dt_obj.strftime("%d/%m/%Y"),
                "peso_kg_verde": str(peso),
                "peso_formatado": _fmt_kg(peso),
                "preco_unitario": str(preco),
                "preco_unitario_formatado": _fmt_brl(preco),
                "desconto": str(desc),
                "valor_total": str(total),
                "valor_total_formatado": _fmt_brl(total),
                "status": r["status"],
                "fatura_id": r["fatura_id"],
                "ja_faturada": r["fatura_id"] is not None,
                "observacoes": r["observacoes"],
                "peso_torrado_kg": r.get("peso_torrado_kg"),
            })
        return pendentes

    def gerar_fatura(self, dto: GerarFaturaDTO) -> FaturaResumoOutputDTO:
        if not dto.ordem_ids:
            raise ValueError("Selecione pelo menos um serviço para gerar a nota de cobrança.")

        cliente = self.cliente_repo.buscar_por_id(dto.cliente_id)
        if not cliente:
            raise ValueError(f"Cliente ID {dto.cliente_id} não encontrado.")

        peso_total = Decimal("0.00")
        valor_bruto = Decimal("0.00")
        ordens_validas_ids: List[int] = []

        for oid in dto.ordem_ids:
            ordem = self.ordem_repo.buscar_por_id(oid)
            if not ordem:
                raise ValueError(f"Ordem de serviço ID {oid} não encontrada.")
            if ordem.cliente_id != dto.cliente_id:
                raise ValueError(f"A ordem #{oid} não pertence ao cliente selecionado.")
            peso_total += ordem.peso_kg_verde
            valor_bruto += ordem.valor_total
            ordens_validas_ids.append(oid)

        fatura = FaturaCobranca(
            cliente_id=dto.cliente_id,
            data_emissao=date.today(),
            valor_bruto=valor_bruto,
            peso_total_kg=peso_total,
            itens_ids=ordens_validas_ids,
            desconto_extra=Decimal(str(dto.desconto_extra)),
            referencia_mes=dto.referencia_mes,
            referencia_ano=dto.referencia_ano,
            observacoes=dto.observacoes.strip() if dto.observacoes else None,
        )

        salva = self.fatura_repo.criar_fatura_com_ordens(fatura, marcar_pago=dto.marcar_pago)
        return self._montar_resumo(salva, cliente.nome, len(ordens_validas_ids))

    def confirmar_pagamento_em_lote(self, fatura_id: int) -> Optional[Dict[str, Any]]:
        """Marca a fatura como PAGA e altera atomicamente todas as suas OSs para PAGO."""
        atualizada = self.fatura_repo.marcar_fatura_paga_em_lote(fatura_id)
        if not atualizada:
            return None
        return self.obter_dados_para_nota(fatura_id)

    def reverter_pagamento_em_lote(
        self, fatura_id: int, motivo: str = "Reversão de pagamento para Em Aberto"
    ) -> Optional[Dict[str, Any]]:
        """Reverte a fatura de PAGA para EMITIDA (Em Aberto) e todas as suas OSs para FEITO."""
        revertida = self.fatura_repo.reverter_pagamento_em_lote(fatura_id, motivo=motivo)
        if not revertida:
            return None
        return self.obter_dados_para_nota(fatura_id)

    def excluir_fatura(self, fatura_id: int, motivo: str = "Estorno de nota de cobrança") -> bool:
        """Estorna a fatura emitida (sem apagar registro) e libera as ordens vinculadas."""
        return self.fatura_repo.excluir(fatura_id, motivo=motivo)

    def listar_faturas(self, cliente_id: Optional[int] = None) -> List[Dict[str, Any]]:
        rows = self.fatura_repo.listar_todas(cliente_id=cliente_id)
        resultado = []
        for r in rows:
            dt = date.fromisoformat(r["data_emissao"])
            peso = Decimal(r["peso_total_kg"])
            bruto = Decimal(r["valor_bruto"])
            desc = Decimal(r["desconto_extra"])
            liq = Decimal(r["valor_liquido"])
            resultado.append({
                "id": r["id"],
                "numero_nota": r["numero_nota"],
                "cliente_id": r["cliente_id"],
                "cliente_nome": r["cliente_nome"],
                "data_emissao": r["data_emissao"],
                "data_emissao_formatada": dt.strftime("%d/%m/%Y"),
                "referencia_texto": self._fmt_referencia(r["referencia_mes"], r["referencia_ano"]),
                "qtd_itens": r["qtd_itens"],
                "peso_total_kg": str(peso),
                "peso_total_formatado": _fmt_kg(peso),
                "valor_bruto_formatado": _fmt_brl(bruto),
                "desconto_extra_formatado": _fmt_brl(desc),
                "valor_liquido": str(liq),
                "valor_liquido_formatado": _fmt_brl(liq),
                "status": r["status"],
                "observacoes": r["observacoes"],
            })
        return resultado

    def obter_dados_para_nota(self, fatura_id: int) -> Optional[Dict[str, Any]]:
        """Monta o payload completo consumido pelo template HTML/CSS/JS da Nota de Cobrança."""
        fat = self.fatura_repo.buscar_por_id(fatura_id)
        if not fat:
            return None

        itens_raw = self.fatura_repo.buscar_itens_da_fatura(fatura_id)
        empresa = self.fatura_repo.obter_config_empresa()

        itens_fmt = []
        for it in itens_raw:
            peso = Decimal(it["peso_kg_verde"])
            preco = Decimal(it["preco_unitario_congelado"])
            desc = Decimal(it["desconto"])
            total = max(Decimal("0.00"), (peso * preco) - desc)
            dt_it = date.fromisoformat(it["data_entrada"])
            rendimento_desc = None
            pt_raw = it.get("peso_torrado_kg")
            if pt_raw is not None and peso > Decimal("0.00"):
                pt_dec = Decimal(pt_raw)
                quebra_dec = (((peso - pt_dec) / peso) * Decimal("100")).quantize(Decimal("0.01"))
                rendimento_desc = (
                    f"Rendimento: {_fmt_kg(pt_dec)} torrado "
                    f"(quebra {f'{quebra_dec:.2f}%'.replace('.', ',')})"
                )
            itens_fmt.append({
                "id": it["id"],
                "data_entrada_formatada": dt_it.strftime("%d/%m/%Y"),
                "servico_nome": it["servico_nome"],
                "peso_formatado": _fmt_kg(peso),
                "preco_unitario_formatado": _fmt_brl(preco),
                "valor_total_formatado": _fmt_brl(total),
                "observacoes": it["observacoes"],
                "rendimento_descricao": rendimento_desc,
            })

        dt_em = date.fromisoformat(fat["data_emissao"])
        return {
            "id": fat["id"],
            "numero_nota": fat["numero_nota"],
            "cliente_id": fat["cliente_id"],
            "cliente_nome": fat["cliente_nome"],
            "cliente_telefone": fat["cliente_telefone"],
            "cliente_email": fat["cliente_email"],
            "data_emissao": fat["data_emissao"],
            "data_emissao_formatada": dt_em.strftime("%d/%m/%Y"),
            "referencia_texto": self._fmt_referencia(fat["referencia_mes"], fat["referencia_ano"]),
            "peso_total_formatado": _fmt_kg(Decimal(fat["peso_total_kg"])),
            "valor_bruto_formatado": _fmt_brl(Decimal(fat["valor_bruto"])),
            "desconto_extra_formatado": _fmt_brl(Decimal(fat["desconto_extra"])),
            "valor_liquido_formatado": _fmt_brl(Decimal(fat["valor_liquido"])),
            "status": fat["status"],
            "observacoes": fat["observacoes"],
            "itens": itens_fmt,
            "empresa": empresa,
        }

    def obter_config_empresa(self) -> Dict[str, str]:
        return self.fatura_repo.obter_config_empresa()

    def salvar_config_empresa(self, dados: Dict[str, str]) -> Dict[str, str]:
        return self.fatura_repo.salvar_config_empresa(dados)

    @staticmethod
    def _fmt_referencia(mes: Optional[int], ano: Optional[int]) -> str:
        if mes and ano:
            return f"Referência: {MESES_NOMES.get(mes, str(mes))}/{ano}"
        if ano:
            return f"Referência: {ano}"
        return "Nota Avulsa / Consolidada"

    def _montar_resumo(
        self, fatura: FaturaCobranca, cliente_nome: str, qtd_itens: int
    ) -> FaturaResumoOutputDTO:
        return FaturaResumoOutputDTO(
            id=fatura.id or 0,
            numero_nota=fatura.numero_nota or "",
            cliente_id=fatura.cliente_id,
            cliente_nome=cliente_nome,
            data_emissao=fatura.data_emissao.isoformat(),
            data_emissao_formatada=fatura.data_emissao.strftime("%d/%m/%Y"),
            referencia_texto=self._fmt_referencia(fatura.referencia_mes, fatura.referencia_ano),
            qtd_itens=qtd_itens,
            peso_total_kg=str(fatura.peso_total_kg),
            peso_total_formatado=_fmt_kg(fatura.peso_total_kg),
            valor_bruto=str(fatura.valor_bruto),
            valor_bruto_formatado=_fmt_brl(fatura.valor_bruto),
            desconto_extra=str(fatura.desconto_extra),
            desconto_extra_formatado=_fmt_brl(fatura.desconto_extra),
            valor_liquido=str(fatura.valor_liquido),
            valor_liquido_formatado=_fmt_brl(fatura.valor_liquido),
            status=fatura.status,
            observacoes=fatura.observacoes,
        )
