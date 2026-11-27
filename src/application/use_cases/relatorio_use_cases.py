"""Casos de uso para Relatórios Gerenciais da Torrefação (Faturamento Mensal e por Cliente)."""
import csv
import io
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional

from src.domain.repositories.relatorio_repository import RelatorioRepository

MESES_PT = [
    (1, "Janeiro"), (2, "Fevereiro"), (3, "Março"), (4, "Abril"),
    (5, "Maio"), (6, "Junho"), (7, "Julho"), (8, "Agosto"),
    (9, "Setembro"), (10, "Outubro"), (11, "Novembro"), (12, "Dezembro"),
]


def _fmt_brl(v: Decimal) -> str:
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _fmt_kg(v: Decimal) -> str:
    return f"{v:,.2f} kg".replace(",", "X").replace(".", ",").replace("X", ".")


def _calc_liquido(row: Dict[str, Any]) -> Decimal:
    peso = Decimal(row["peso_kg_verde"])
    preco = Decimal(row["preco_unitario_congelado"])
    desc = Decimal(row["desconto"])
    return max(Decimal("0.00"), (peso * preco) - desc).quantize(Decimal("0.01"))


class GerarRelatoriosUseCase:
    """Agregações financeiras e de volume com precisão Decimal exata."""

    def __init__(self, relatorio_repo: RelatorioRepository) -> None:
        self.relatorio_repo = relatorio_repo

    def painel_faturamento_mensal(self, ano: int) -> Dict[str, Any]:
        """US-05.1: Faturamento bruto mês a mês, pago vs pendente e total de kg verde."""
        ordens = self.relatorio_repo.faturamento_mensal(ano)

        por_mes: Dict[int, Dict[str, Any]] = {
            num: {
                "mes": num,
                "mes_nome": nome,
                "qtd_lotes": 0,
                "peso_kg": Decimal("0.00"),
                "valor_pago": Decimal("0.00"),
                "valor_pendente": Decimal("0.00"),
                "valor_total": Decimal("0.00"),
            }
            for num, nome in MESES_PT
        }

        tot_lotes = 0
        tot_kg = Decimal("0.00")
        tot_pago = Decimal("0.00")
        tot_pendente = Decimal("0.00")

        for r in ordens:
            m = int(r["mes"])
            if m not in por_mes:
                continue
            peso = Decimal(r["peso_kg_verde"])
            liq = _calc_liquido(r)

            por_mes[m]["qtd_lotes"] += 1
            por_mes[m]["peso_kg"] += peso
            por_mes[m]["valor_total"] += liq
            if r["status"] == "PAGO":
                por_mes[m]["valor_pago"] += liq
                tot_pago += liq
            else:
                por_mes[m]["valor_pendente"] += liq
                tot_pendente += liq

            tot_lotes += 1
            tot_kg += peso

        tot_geral = tot_pago + tot_pendente
        maior_valor = max((m["valor_total"] for m in por_mes.values()), default=Decimal("0.00"))

        meses_lista = []
        for num, _ in MESES_PT:
            m = por_mes[num]
            pct_barra = int((m["valor_total"] / maior_valor) * 100) if maior_valor > 0 else 0
            meses_lista.append({
                "mes": m["mes"],
                "mes_nome": m["mes_nome"],
                "qtd_lotes": m["qtd_lotes"],
                "peso_kg": str(m["peso_kg"].quantize(Decimal("0.01"))),
                "peso_formatado": _fmt_kg(m["peso_kg"]),
                "valor_pago": str(m["valor_pago"].quantize(Decimal("0.01"))),
                "valor_pago_formatado": _fmt_brl(m["valor_pago"]),
                "valor_pendente": str(m["valor_pendente"].quantize(Decimal("0.01"))),
                "valor_pendente_formatado": _fmt_brl(m["valor_pendente"]),
                "valor_total": str(m["valor_total"].quantize(Decimal("0.01"))),
                "valor_total_formatado": _fmt_brl(m["valor_total"]),
                "pct_barra": pct_barra,
            })

        return {
            "ano": ano,
            "resumo": {
                "total_lotes": tot_lotes,
                "total_kg": str(tot_kg.quantize(Decimal("0.01"))),
                "total_kg_formatado": _fmt_kg(tot_kg),
                "total_pago_formatado": _fmt_brl(tot_pago),
                "total_pendente_formatado": _fmt_brl(tot_pendente),
                "total_geral_formatado": _fmt_brl(tot_geral),
            },
            "meses": meses_lista,
        }

    def relatorio_por_cliente(
        self, ano: Optional[int] = None, mes: Optional[int] = None, cliente_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """US-05.2: Ranking consolidado de clientes + distribuição por serviço + extrato individual."""
        rows_cli = self.relatorio_repo.faturamento_por_cliente(ano=ano, mes=mes)
        agrupado: Dict[int, Dict[str, Any]] = {}

        for r in rows_cli:
            cid = r["cliente_id"]
            if cliente_id and cid != cliente_id:
                continue
            peso = Decimal(r["peso_kg_verde"])
            liq = _calc_liquido(r)

            if cid not in agrupado:
                agrupado[cid] = {
                    "cliente_id": cid,
                    "cliente_nome": r["cliente_nome"],
                    "cliente_tipo": r["cliente_tipo"],
                    "qtd_lotes": 0,
                    "peso_kg": Decimal("0.00"),
                    "valor_pago": Decimal("0.00"),
                    "valor_pendente": Decimal("0.00"),
                    "valor_total": Decimal("0.00"),
                }
            agrupado[cid]["qtd_lotes"] += 1
            agrupado[cid]["peso_kg"] += peso
            agrupado[cid]["valor_total"] += liq
            if r["status"] == "PAGO":
                agrupado[cid]["valor_pago"] += liq
            else:
                agrupado[cid]["valor_pendente"] += liq

        ranking = sorted(agrupado.values(), key=lambda x: x["valor_total"], reverse=True)
        ranking_fmt = [
            {
                "cliente_id": x["cliente_id"],
                "cliente_nome": x["cliente_nome"],
                "cliente_tipo": x["cliente_tipo"],
                "qtd_lotes": x["qtd_lotes"],
                "peso_kg": str(x["peso_kg"].quantize(Decimal("0.01"))),
                "peso_formatado": _fmt_kg(x["peso_kg"]),
                "valor_pago_formatado": _fmt_brl(x["valor_pago"]),
                "valor_pendente_formatado": _fmt_brl(x["valor_pendente"]),
                "valor_total": str(x["valor_total"].quantize(Decimal("0.01"))),
                "valor_total_formatado": _fmt_brl(x["valor_total"]),
            }
            for x in ranking
        ]

        # Distribuição por tipo de serviço
        rows_srv = self.relatorio_repo.servicos_por_tipo(ano=ano, mes=mes, cliente_id=cliente_id)
        por_srv: Dict[str, Dict[str, Any]] = {}
        for r in rows_srv:
            nome = r["servico_nome"]
            peso = Decimal(r["peso_kg_verde"])
            liq = _calc_liquido(r)
            if nome not in por_srv:
                por_srv[nome] = {"servico_nome": nome, "qtd": 0, "peso": Decimal("0.00"), "valor": Decimal("0.00")}
            por_srv[nome]["qtd"] += 1
            por_srv[nome]["peso"] += peso
            por_srv[nome]["valor"] += liq

        servicos_fmt = [
            {
                "servico_nome": s["servico_nome"],
                "qtd_lotes": s["qtd"],
                "peso_formatado": _fmt_kg(s["peso"]),
                "valor_formatado": _fmt_brl(s["valor"]),
            }
            for s in sorted(por_srv.values(), key=lambda x: x["valor"], reverse=True)
        ]

        # Extrato detalhado se um cliente específico foi filtrado
        detalhes_fmt = []
        if cliente_id:
            for d in self.relatorio_repo.detalhamento_cliente(cliente_id=cliente_id, ano=ano, mes=mes):
                peso = Decimal(d["peso_kg_verde"])
                liq = _calc_liquido(d)
                dt_obj = date.fromisoformat(d["data_entrada"])
                detalhes_fmt.append({
                    "id": d["id"],
                    "data_formatada": dt_obj.strftime("%d/%m/%Y"),
                    "servico_nome": d["servico_nome"],
                    "peso_formatado": _fmt_kg(peso),
                    "valor_formatado": _fmt_brl(liq),
                    "status": d["status"],
                    "observacoes": d["observacoes"] or "-",
                })

        return {
            "ranking_clientes": ranking_fmt,
            "por_servico": servicos_fmt,
            "detalhes_cliente": detalhes_fmt,
        }

    def exportar_clientes_csv(
        self, ano: Optional[int] = None, mes: Optional[int] = None, cliente_id: Optional[int] = None
    ) -> str:
        """Gera CSV compatível com Excel em português (UTF-8 BOM + separador ponto e vírgula)."""
        dados = self.relatorio_por_cliente(ano=ano, mes=mes, cliente_id=cliente_id)
        buffer = io.StringIO()
        buffer.write("\ufeff")  # UTF-8 BOM para acentuação correta no Excel Windows
        writer = csv.writer(buffer, delimiter=";")

        if cliente_id and dados["detalhes_cliente"]:
            writer.writerow(["Data", "Serviço", "Peso Verde (kg)", "Valor Total", "Status", "Observações"])
            for item in dados["detalhes_cliente"]:
                writer.writerow([
                    item["data_formatada"],
                    item["servico_nome"],
                    item["peso_formatado"],
                    item["valor_formatado"],
                    item["status"],
                    item["observacoes"],
                ])
        else:
            writer.writerow(["Cliente", "Modalidade", "Lotes", "Café Verde (kg)", "Pago", "Pendente", "Total Faturado"])
            for cli in dados["ranking_clientes"]:
                writer.writerow([
                    cli["cliente_nome"],
                    cli["cliente_tipo"],
                    cli["qtd_lotes"],
                    cli["peso_formatado"],
                    cli["valor_pago_formatado"],
                    cli["valor_pendente_formatado"],
                    cli["valor_total_formatado"],
                ])

        return buffer.getvalue()
