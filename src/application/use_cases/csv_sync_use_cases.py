"""Casos de uso para Exportação e Importação CSV (Clientes, Tabela de Preços e Ordens de Serviço)."""
import csv
import io
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional, Tuple

from src.domain.enums.status_servico import StatusServico
from src.domain.enums.tipo_cliente import TipoCliente
from src.domain.models.cliente import Cliente
from src.domain.models.ordem_servico import OrdemServico
from src.domain.models.tipo_servico import TipoServico
from src.domain.repositories.cliente_repository import ClienteRepository
from src.domain.repositories.ordem_servico_repository import OrdemServicoRepository
from src.domain.repositories.tipo_servico_repository import TipoServicoRepository


def _parse_decimal(valor: Any, padrao: Optional[Decimal] = None) -> Decimal:
    txt = str(valor or "").strip()
    if not txt:
        if padrao is not None:
            return padrao
        raise ValueError("Valor numérico vazio.")
    # Remove prefixos monetários ou unidades comuns de planilhas/CSVs externos
    txt = txt.replace("R$", "").replace("kg", "").replace("KG", "").strip()
    # Trata separador brasileiro (1.234,56) vs americano (1234.56)
    if "," in txt and "." in txt:
        if txt.rfind(",") > txt.rfind("."):
            txt = txt.replace(".", "").replace(",", ".")
        else:
            txt = txt.replace(",", "")
    elif "," in txt:
        txt = txt.replace(",", ".")
    try:
        return Decimal(txt)
    except InvalidOperation as exc:
        raise ValueError(f"Número inválido: '{valor}'") from exc


def _parse_data(valor: Any) -> date:
    txt = str(valor or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(txt, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Data inválida '{valor}' (use AAAA-MM-DD ou DD/MM/AAAA).")


def _parse_bool(valor: Any, padrao: bool = True) -> bool:
    txt = str(valor or "").strip().lower()
    if not txt:
        return padrao
    return txt in ("1", "true", "sim", "s", "ativo", "yes")


def _parse_tipo_cliente(valor: Any) -> TipoCliente:
    txt = str(valor or "").strip().upper()
    if txt in ("MENSALISTA", "MENSAL", "GRANDE", "GRANDE CLIENTE"):
        return TipoCliente.MENSALISTA
    return TipoCliente.AVULSO


def _parse_status_servico(valor: Any) -> StatusServico:
    txt = str(valor or "").strip().upper().replace(" ", "_")
    mapa = {
        "PARA_FAZER": StatusServico.PARA_FAZER,
        "PENDENTE": StatusServico.PARA_FAZER,
        "FEITO": StatusServico.FEITO,
        "TORRADO": StatusServico.FEITO,
        "PRONTO": StatusServico.FEITO,
        "PAGO": StatusServico.PAGO,
        "FATURADO": StatusServico.PAGO,
    }
    return mapa.get(txt, StatusServico.PARA_FAZER)


def _ler_linhas_csv(conteudo_csv: str) -> List[Dict[str, str]]:
    texto = (conteudo_csv or "").lstrip("\ufeff").strip()
    if not texto:
        raise ValueError("O arquivo CSV está vazio.")

    amostra = texto[:2048]
    delim = ";"
    try:
        dialect = csv.Sniffer().sniff(amostra, delimiters=";,\t")
        delim = dialect.delimiter
    except csv.Error:
        if amostra.count(",") > amostra.count(";"):
            delim = ","

    reader = csv.DictReader(io.StringIO(texto), delimiter=delim)
    if not reader.fieldnames:
        raise ValueError("Cabeçalho do CSV não encontrado.")

    linhas: List[Dict[str, str]] = []
    for row in reader:
        normalizada = {
            str(k or "").strip().lower(): (v.strip() if isinstance(v, str) else "")
            for k, v in row.items()
            if k is not None
        }
        if any(normalizada.values()):
            linhas.append(normalizada)
    return linhas


def _pegar_campo(row: Dict[str, str], *chaves: str) -> str:
    for c in chaves:
        if c in row and row[c] != "":
            return row[c]
    return ""


class CsvSyncUseCase:
    """Exporta e importa CSV de Clientes, Tabela de Preços e Ordens de Serviço."""

    def __init__(
        self,
        cliente_repo: ClienteRepository,
        servico_repo: TipoServicoRepository,
        ordem_repo: OrdemServicoRepository,
    ) -> None:
        self.cliente_repo = cliente_repo
        self.servico_repo = servico_repo
        self.ordem_repo = ordem_repo

    # ==================== EXPORTADORES ====================

    def exportar_clientes_csv(self) -> str:
        clientes = self.cliente_repo.listar_todos(apenas_ativos=False)
        out = io.StringIO()
        out.write("\ufeff")
        writer = csv.writer(out, delimiter=";", lineterminator="\n")
        writer.writerow(["nome", "tipo", "telefone", "email", "observacoes", "ativo"])
        for c in clientes:
            writer.writerow([
                c.nome,
                c.tipo.value,
                c.telefone or "",
                c.email or "",
                c.observacoes or "",
                "1" if c.ativo else "0",
            ])
        return out.getvalue()

    def exportar_servicos_csv(self) -> str:
        servicos = self.servico_repo.listar_todos(apenas_ativos=False)
        out = io.StringIO()
        out.write("\ufeff")
        writer = csv.writer(out, delimiter=";", lineterminator="\n")
        writer.writerow(["nome", "preco_kg_verde", "descricao", "ativo"])
        for s in servicos:
            writer.writerow([
                s.nome,
                f"{s.preco_kg_verde:.2f}",
                s.descricao or "",
                "1" if s.ativo else "0",
            ])
        return out.getvalue()

    def exportar_ordens_csv(self, mes: Optional[int] = None, ano: Optional[int] = None) -> str:
        ordens = self.ordem_repo.listar_com_detalhes(mes=mes, ano=ano)
        out = io.StringIO()
        out.write("\ufeff")
        writer = csv.writer(out, delimiter=";", lineterminator="\n")
        writer.writerow([
            "data_entrada",
            "cliente_nome",
            "servico_nome",
            "peso_kg_verde",
            "preco_unitario_congelado",
            "desconto",
            "status",
            "peso_torrado_kg",
            "observacoes",
        ])
        for o in ordens:
            writer.writerow([
                o["data_entrada"],
                o["cliente_nome"],
                o["servico_nome"],
                o["peso_kg_verde"],
                o["preco_unitario_congelado"],
                o["desconto"],
                o["status"],
                o.get("peso_torrado_kg") or "",
                o.get("observacoes") or "",
            ])
        return out.getvalue()

    # ==================== IMPORTADORES ====================

    def importar_clientes_csv(self, conteudo_csv: str) -> Dict[str, Any]:
        linhas = _ler_linhas_csv(conteudo_csv)
        criados = 0
        atualizados = 0
        erros: List[str] = []

        for idx, row in enumerate(linhas, start=2):
            try:
                nome = _pegar_campo(row, "nome", "cliente", "nome_cliente", "razao_social")
                if len(nome) < 2:
                    raise ValueError("Nome do cliente obrigatório (mín. 2 caracteres).")

                tipo = _parse_tipo_cliente(_pegar_campo(row, "tipo", "modalidade"))
                telefone = _pegar_campo(row, "telefone", "whatsapp", "fone", "celular") or None
                email = _pegar_campo(row, "email", "e-mail") or None
                obs = _pegar_campo(row, "observacoes", "obs", "observacao") or None
                ativo = _parse_bool(_pegar_campo(row, "ativo"), padrao=True)

                existente = self.cliente_repo.buscar_por_nome(nome)
                if existente:
                    existente.tipo = tipo
                    if telefone is not None:
                        existente.telefone = telefone
                    if email is not None:
                        existente.email = email
                    if obs is not None:
                        existente.observacoes = obs
                    existente.ativo = ativo
                    self.cliente_repo.salvar(existente)
                    atualizados += 1
                else:
                    self.cliente_repo.salvar(
                        Cliente(nome=nome, tipo=tipo, telefone=telefone, email=email, observacoes=obs, ativo=ativo)
                    )
                    criados += 1
            except Exception as exc:
                erros.append(f"Linha {idx}: {exc}")

        return {
            "total_linhas": len(linhas),
            "criados": criados,
            "atualizados": atualizados,
            "erros": erros,
        }

    def importar_servicos_csv(self, conteudo_csv: str) -> Dict[str, Any]:
        linhas = _ler_linhas_csv(conteudo_csv)
        criados = 0
        atualizados = 0
        erros: List[str] = []

        for idx, row in enumerate(linhas, start=2):
            try:
                nome = _pegar_campo(row, "nome", "servico", "tipo_servico")
                if len(nome) < 2:
                    raise ValueError("Nome do serviço obrigatório.")

                preco = _parse_decimal(_pegar_campo(row, "preco_kg_verde", "preco", "valor", "preco_kg"))
                if preco < Decimal("0.00"):
                    raise ValueError("Preço por kg não pode ser negativo.")
                desc = _pegar_campo(row, "descricao", "detalhes", "obs") or None
                ativo = _parse_bool(_pegar_campo(row, "ativo"), padrao=True)

                existente = self.servico_repo.buscar_por_nome(nome)
                if existente:
                    existente.preco_kg_verde = preco.quantize(Decimal("0.01"))
                    if desc is not None:
                        existente.descricao = desc
                    existente.ativo = ativo
                    self.servico_repo.salvar(existente)
                    atualizados += 1
                else:
                    self.servico_repo.salvar(
                        TipoServico(
                            nome=nome,
                            preco_kg_verde=preco.quantize(Decimal("0.01")),
                            descricao=desc,
                            ativo=ativo,
                        )
                    )
                    criados += 1
            except Exception as exc:
                erros.append(f"Linha {idx}: {exc}")

        return {
            "total_linhas": len(linhas),
            "criados": criados,
            "atualizados": atualizados,
            "erros": erros,
        }

    def importar_ordens_csv(self, conteudo_csv: str) -> Dict[str, Any]:
        linhas = _ler_linhas_csv(conteudo_csv)
        criados = 0
        clientes_criados = 0
        servicos_criados = 0
        erros: List[str] = []

        for idx, row in enumerate(linhas, start=2):
            try:
                data_ent = _parse_data(_pegar_campo(row, "data_entrada", "data"))
                cli_nome = _pegar_campo(row, "cliente_nome", "cliente", "nome_cliente")
                srv_nome = _pegar_campo(row, "servico_nome", "servico", "tipo_servico")
                if not cli_nome or not srv_nome:
                    raise ValueError("Campos 'cliente_nome' e 'servico_nome' são obrigatórios.")

                peso_verde = _parse_decimal(_pegar_campo(row, "peso_kg_verde", "peso", "kg", "quantidade"))
                preco_raw = _pegar_campo(row, "preco_unitario_congelado", "preco_unitario", "preco", "valor_kg")
                desconto = _parse_decimal(_pegar_campo(row, "desconto"), padrao=Decimal("0.00")).quantize(Decimal("0.01"))
                status = _parse_status_servico(_pegar_campo(row, "status"))
                pt_raw = _pegar_campo(row, "peso_torrado_kg", "peso_torrado", "pos_torra")
                peso_torrado = _parse_decimal(pt_raw) if pt_raw else None
                obs = _pegar_campo(row, "observacoes", "obs") or None

                cliente = self.cliente_repo.buscar_por_nome(cli_nome)
                if not cliente:
                    cliente = self.cliente_repo.salvar(Cliente(nome=cli_nome, tipo=TipoCliente.AVULSO))
                    clientes_criados += 1
                elif not cliente.ativo:
                    cliente.ativo = True
                    cliente = self.cliente_repo.salvar(cliente)

                servico = self.servico_repo.buscar_por_nome(srv_nome)
                if not servico:
                    preco_srv = _parse_decimal(preco_raw, padrao=Decimal("0.00")).quantize(Decimal("0.01"))
                    servico = self.servico_repo.salvar(TipoServico(nome=srv_nome, preco_kg_verde=preco_srv))
                    servicos_criados += 1

                preco_congelado = (
                    _parse_decimal(preco_raw).quantize(Decimal("0.01"))
                    if preco_raw
                    else servico.preco_kg_verde
                )

                ordem = OrdemServico(
                    cliente_id=cliente.id,
                    tipo_servico_id=servico.id,
                    peso_kg_verde=peso_verde,
                    preco_unitario_congelado=preco_congelado,
                    data_entrada=data_ent,
                    desconto=desconto,
                    status=status,
                    observacoes=obs,
                    peso_torrado_kg=peso_torrado,
                )
                self.ordem_repo.salvar(ordem)
                criados += 1
            except Exception as exc:
                erros.append(f"Linha {idx}: {exc}")

        return {
            "total_linhas": len(linhas),
            "criados": criados,
            "clientes_criados": clientes_criados,
            "servicos_criados": servicos_criados,
            "erros": erros,
        }
