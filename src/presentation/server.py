"""Servidor HTTP e API REST local para a interface Desktop do TorrefadorADM."""
import base64
import json
import mimetypes
import subprocess
import urllib.parse
from datetime import date, datetime
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional

from src.application.dtos.cliente_dto import AtualizarClienteDTO, CriarClienteDTO
from src.application.dtos.fatura_dto import GerarFaturaDTO
from src.application.dtos.ordem_servico_dto import (
    AtualizarOrdemServicoDTO,
    CriarOrdemServicoDTO,
)
from src.application.dtos.tipo_servico_dto import (
    AtualizarTipoServicoDTO,
    CriarTipoServicoDTO,
)
from src.application.use_cases.cliente_use_cases import GerenciarClientesUseCase
from src.application.use_cases.csv_sync_use_cases import CsvSyncUseCase
from src.application.use_cases.fatura_use_cases import GerenciarFaturamentoUseCase
from src.application.use_cases.ordem_servico_use_cases import (
    GerenciarOrdensServicoUseCase,
)
from src.application.use_cases.relatorio_use_cases import GerarRelatoriosUseCase
from src.application.use_cases.rendimento_use_cases import GerenciarRendimentoUseCase
from src.application.use_cases.tipo_servico_use_cases import GerenciarTabelaPrecosUseCase
from src.config import (
    APP_VERSION,
    DATA_DIR,
    GITHUB_REPO,
    IS_FROZEN,
    OUTPUT_PDF_DIR,
    PRINT_TEMPLATES_DIR,
    STATIC_DIR,
    TEMPLATES_DIR,
)
from src.infrastructure.database.backup_service import BackupService
from src.infrastructure.database.connection import DatabaseManager
from src.infrastructure.pdf.nota_renderer import NotaCobrancaRenderer
from src.infrastructure.repositories.sqlite_cliente_repository import (
    SqliteClienteRepository,
)
from src.infrastructure.repositories.sqlite_fatura_repository import (
    SqliteFaturaRepository,
)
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
from src.infrastructure.updater.github_updater import GitHubUpdaterService

# Inicialização da camada de persistência e casos de uso
db_manager = DatabaseManager()
cliente_repo = SqliteClienteRepository(db_manager)
tipo_servico_repo = SqliteTipoServicoRepository(db_manager)
ordem_repo = SqliteOrdemServicoRepository(db_manager)
fatura_repo = SqliteFaturaRepository(db_manager)
relatorio_repo = SqliteRelatorioRepository(db_manager)
rendimento_repo = SqliteRendimentoRepository(db_manager)

cliente_use_case = GerenciarClientesUseCase(cliente_repo)
servico_use_case = GerenciarTabelaPrecosUseCase(tipo_servico_repo)
ordem_use_case = GerenciarOrdensServicoUseCase(ordem_repo, cliente_repo, tipo_servico_repo)
fatura_use_case = GerenciarFaturamentoUseCase(fatura_repo, ordem_repo, cliente_repo)
relatorio_use_case = GerarRelatoriosUseCase(relatorio_repo)
rendimento_use_case = GerenciarRendimentoUseCase(rendimento_repo)
csv_sync_use_case = CsvSyncUseCase(cliente_repo, tipo_servico_repo, ordem_repo)
backup_service = BackupService()
nota_renderer = NotaCobrancaRenderer(PRINT_TEMPLATES_DIR)
updater_service = GitHubUpdaterService()


class TorrefadorRequestHandler(BaseHTTPRequestHandler):
    """Manipulador de requisições HTTP locais."""

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _responder_json(self, dados: Dict[str, Any], status: int = 200) -> None:
        payload = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(payload)

    def _responder_html(self, html: str, status: int = 200) -> None:
        payload = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _responder_download(self, conteudo: bytes, nome_arquivo: str, content_type: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Disposition", f'attachment; filename="{nome_arquivo}"')
        self.send_header("Content-Length", str(len(conteudo)))
        self.end_headers()
        self.wfile.write(conteudo)

    def _obter_caminho_logo(self) -> Path:
        for ext in ("png", "jpg", "jpeg", "webp"):
            candidato = DATA_DIR / f"logo_empresa.{ext}"
            if candidato.exists() and candidato.is_file():
                return candidato
        return STATIC_DIR / "img" / "logo.jpg"

    def _obter_caminho_assinatura(self) -> Optional[Path]:
        for ext in ("png", "jpg", "jpeg", "webp"):
            candidato = DATA_DIR / f"assinatura_empresa.{ext}"
            if candidato.exists() and candidato.is_file():
                return candidato
        return None

    def _listar_anos_disponiveis(self) -> list[int]:
        anos = {date.today().year}
        with db_manager.session() as conn:
            rows = conn.execute(
                "SELECT DISTINCT CAST(substr(data_entrada, 1, 4) AS INTEGER) AS ano "
                "FROM ordens_servico WHERE estornado = 0 AND length(data_entrada) >= 4"
            ).fetchall()
            for r in rows:
                if r["ano"] and 2020 <= int(r["ano"]) <= 2100:
                    anos.add(int(r["ano"]))
        cfg = fatura_use_case.obter_config_empresa()
        salvos = cfg.get("anos_ativos", "")
        for parte in salvos.split(","):
            parte = parte.strip()
            if parte.isdigit():
                val = int(parte)
                if 2020 <= val <= 2100:
                    anos.add(val)
        return sorted(anos)

    def _servir_arquivo(self, file_path: Path, no_cache: bool = False) -> None:
        if not file_path.exists() or not file_path.is_file():
            self.send_error(404, "Arquivo não encontrado")
            return

        content_type, _ = mimetypes.guess_type(str(file_path))
        if not content_type:
            content_type = "application/octet-stream"

        with open(file_path, "rb") as f:
            conteudo = f.read()

        self.send_response(200)
        if content_type.startswith("text/") or content_type in ("application/javascript", "application/json"):
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        else:
            self.send_header("Content-Type", content_type)
        if no_cache:
            self.send_header("Cache-Control", "no-store, max-age=0")
        self.send_header("Content-Length", str(len(conteudo)))
        self.end_headers()
        self.wfile.write(conteudo)

    def _ler_json_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        body_bytes = self.rfile.read(length)
        return json.loads(body_bytes.decode("utf-8"))

    def do_GET(self) -> None:
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        query = urllib.parse.parse_qs(parsed_url.query)

        # Rotas de páginas e assets estáticos
        if path == "/" or path == "/index.html":
            self._servir_arquivo(TEMPLATES_DIR / "index.html")
            return
        elif path.startswith("/static/"):
            rel_path = path[len("/static/"):]
            self._servir_arquivo(STATIC_DIR / rel_path)
            return
        elif path.startswith("/print_templates/"):
            rel_path = path[len("/print_templates/"):]
            self._servir_arquivo(PRINT_TEMPLATES_DIR / rel_path)
            return
        elif path.startswith("/nota/"):
            try:
                fatura_id = int(path.split("/")[-1])
                dados_nota = fatura_use_case.obter_dados_para_nota(fatura_id)
                if not dados_nota:
                    self.send_error(404, "Nota de cobrança não encontrada")
                    return
                html = nota_renderer.renderizar_html(dados_nota)
                self._responder_html(html)
            except Exception as e:
                self.send_error(400, f"Erro ao renderizar nota: {e}")
            return

        # Rotas da API REST
        if path == "/api/clientes":
            clientes = cliente_use_case.listar()
            self._responder_json({"sucesso": True, "dados": [c.__dict__ for c in clientes]})
            return
        elif path == "/api/servicos":
            servicos = servico_use_case.listar()
            self._responder_json({"sucesso": True, "dados": [s.__dict__ for s in servicos]})
            return
        elif path == "/api/ordens":
            mes = int(query["mes"][0]) if "mes" in query and query["mes"][0] else None
            ano = int(query["ano"][0]) if "ano" in query and query["ano"][0] else None
            cliente_id = int(query["cliente_id"][0]) if "cliente_id" in query and query["cliente_id"][0] else None
            status = query["status"][0] if "status" in query and query["status"][0] else None

            ordens = ordem_use_case.listar(mes=mes, ano=ano, cliente_id=cliente_id, status=status)
            self._responder_json({"sucesso": True, "dados": [o.__dict__ for o in ordens]})
            return
        elif path == "/api/faturamento/pendentes":
            cliente_id = int(query["cliente_id"][0]) if "cliente_id" in query and query["cliente_id"][0] else None
            mes = int(query["mes"][0]) if "mes" in query and query["mes"][0] else None
            ano = int(query["ano"][0]) if "ano" in query and query["ano"][0] else None
            incluir_fazer = query.get("incluir_para_fazer", ["1"])[0] != "0"

            pendentes = fatura_use_case.listar_pendentes_para_faturamento(
                cliente_id=cliente_id, mes=mes, ano=ano, incluir_para_fazer=incluir_fazer
            )
            self._responder_json({"sucesso": True, "dados": pendentes})
            return
        elif path == "/api/faturas":
            cliente_id = int(query["cliente_id"][0]) if "cliente_id" in query and query["cliente_id"][0] else None
            faturas = fatura_use_case.listar_faturas(cliente_id=cliente_id)
            self._responder_json({"sucesso": True, "dados": faturas})
            return
        elif path == "/api/config/empresa":
            cfg = fatura_use_case.obter_config_empresa()
            self._responder_json({"sucesso": True, "dados": cfg})
            return
        elif path == "/api/config/logo":
            logo_path = self._obter_caminho_logo()
            self._servir_arquivo(logo_path, no_cache=True)
            return
        elif path == "/api/config/assinatura":
            ass_path = self._obter_caminho_assinatura()
            if not ass_path:
                self.send_error(404, "Assinatura não configurada")
                return
            self._servir_arquivo(ass_path, no_cache=True)
            return
        elif path == "/api/relatorios/mensal":
            ano = int(query.get("ano", [str(date.today().year)])[0])
            dados = relatorio_use_case.painel_faturamento_mensal(ano=ano)
            self._responder_json({"sucesso": True, "dados": dados})
            return
        elif path == "/api/relatorios/clientes":
            ano = int(query["ano"][0]) if "ano" in query and query["ano"][0] else None
            mes = int(query["mes"][0]) if "mes" in query and query["mes"][0] else None
            cliente_id = int(query["cliente_id"][0]) if "cliente_id" in query and query["cliente_id"][0] else None
            dados = relatorio_use_case.relatorio_por_cliente(ano=ano, mes=mes, cliente_id=cliente_id)
            self._responder_json({"sucesso": True, "dados": dados})
            return
        elif path == "/api/relatorios/clientes/csv":
            ano = int(query["ano"][0]) if "ano" in query and query["ano"][0] else None
            mes = int(query["mes"][0]) if "mes" in query and query["mes"][0] else None
            cliente_id = int(query["cliente_id"][0]) if "cliente_id" in query and query["cliente_id"][0] else None
            csv_str = relatorio_use_case.exportar_clientes_csv(ano=ano, mes=mes, cliente_id=cliente_id)
            nome = f"relatorio_torrefacao_{ano or 'geral'}.csv"
            self._responder_download(csv_str.encode("utf-8"), nome, "text/csv; charset=utf-8")
            return
        elif path == "/api/csv/exportar/clientes":
            csv_str = csv_sync_use_case.exportar_clientes_csv()
            self._responder_download(csv_str.encode("utf-8"), "clientes_legrug.csv", "text/csv; charset=utf-8")
            return
        elif path == "/api/csv/exportar/servicos":
            csv_str = csv_sync_use_case.exportar_servicos_csv()
            self._responder_download(csv_str.encode("utf-8"), "tabela_precos_legrug.csv", "text/csv; charset=utf-8")
            return
        elif path == "/api/csv/exportar/ordens":
            mes = int(query["mes"][0]) if "mes" in query and query["mes"][0] else None
            ano = int(query["ano"][0]) if "ano" in query and query["ano"][0] else None
            csv_str = csv_sync_use_case.exportar_ordens_csv(mes=mes, ano=ano)
            self._responder_download(csv_str.encode("utf-8"), "ordens_servico_legrug.csv", "text/csv; charset=utf-8")
            return
        elif path == "/api/rendimentos":
            cliente_id = int(query["cliente_id"][0]) if "cliente_id" in query and query["cliente_id"][0] else None
            dados = rendimento_use_case.listar(cliente_id=cliente_id)
            self._responder_json({"sucesso": True, "dados": dados})
            return
        elif path == "/api/backups":
            backups = backup_service.listar_backups()
            self._responder_json({"sucesso": True, "dados": backups})
            return
        elif path == "/api/auditoria":
            eventos = db_manager.listar_auditoria(limite=100)
            self._responder_json({"sucesso": True, "dados": eventos})
            return
        elif path == "/api/sistema/versao":
            self._responder_json({
                "sucesso": True,
                "dados": {
                    "versao_atual": APP_VERSION,
                    "modo_executavel": IS_FROZEN,
                    "repo": GITHUB_REPO,
                },
            })
            return
        elif path == "/api/sistema/atualizacao":
            info = updater_service.verificar_atualizacao()
            self._responder_json({"sucesso": True, "dados": info})
            return
        elif path == "/api/sistema/anos":
            anos = self._listar_anos_disponiveis()
            self._responder_json({
                "sucesso": True,
                "dados": {"anos": anos, "ano_atual": date.today().year},
            })
            return
        elif path.startswith("/api/backups/download/"):
            try:
                arquivo = urllib.parse.unquote(path[len("/api/backups/download/"):])
                caminho = backup_service.obter_caminho_backup(arquivo)
                self._responder_download(caminho.read_bytes(), caminho.name, "application/octet-stream")
            except Exception as e:
                self.send_error(404, str(e))
            return

        self.send_error(404, "Rota não encontrada")

    def do_POST(self) -> None:
        path = urllib.parse.urlparse(self.path).path
        body = self._ler_json_body()

        try:
            if path == "/api/clientes":
                dto = CriarClienteDTO(
                    nome=body.get("nome", ""),
                    tipo=body.get("tipo", "AVULSO"),
                    telefone=body.get("telefone"),
                    email=body.get("email"),
                    observacoes=body.get("observacoes"),
                )
                criado = cliente_use_case.criar(dto)
                self._responder_json({"sucesso": True, "dados": criado.__dict__}, status=201)
                return

            elif path == "/api/servicos":
                dto_s = CriarTipoServicoDTO(
                    nome=body.get("nome", ""),
                    preco_kg_verde=Decimal(str(body.get("preco_kg_verde", "0")).replace(",", ".")),
                    descricao=body.get("descricao"),
                )
                criado_s = servico_use_case.criar(dto_s)
                self._responder_json({"sucesso": True, "dados": criado_s.__dict__}, status=201)
                return

            elif path == "/api/ordens":
                peso_str = str(body.get("peso_kg_verde", "0")).replace(",", ".")
                desc_str = str(body.get("desconto", "0")).replace(",", ".")
                pct_raw = body.get("desconto_percentual")
                pct_val = (
                    Decimal(str(pct_raw).strip().replace(",", "."))
                    if pct_raw is not None and str(pct_raw).strip() != ""
                    else None
                )
                pt_raw = body.get("peso_torrado_kg")
                pt_val = (
                    Decimal(str(pt_raw).strip().replace(",", "."))
                    if pt_raw is not None and str(pt_raw).strip() != ""
                    else None
                )
                dto_o = CriarOrdemServicoDTO(
                    cliente_id=int(body["cliente_id"]),
                    tipo_servico_id=int(body["tipo_servico_id"]),
                    peso_kg_verde=Decimal(peso_str),
                    data_entrada=body.get("data_entrada", ""),
                    desconto=Decimal(desc_str),
                    observacoes=body.get("observacoes"),
                    peso_torrado_kg=pt_val,
                    desconto_percentual=pct_val,
                )
                criado_o = ordem_use_case.criar(dto_o)
                self._responder_json({"sucesso": True, "dados": criado_o.__dict__}, status=201)
                return

            elif path == "/api/ordens/estornar-lote":
                ids = [int(x) for x in body.get("ordem_ids", [])]
                motivo = str(body.get("motivo") or "Estorno em lote").strip()
                qtd = ordem_use_case.excluir_em_lote(ids, motivo=motivo)
                self._responder_json({"sucesso": True, "dados": {"estornadas": qtd}})
                return

            elif path == "/api/faturas":
                desc_extra = Decimal(str(body.get("desconto_extra", "0")).replace(",", "."))
                dto_f = GerarFaturaDTO(
                    cliente_id=int(body["cliente_id"]),
                    ordem_ids=[int(x) for x in body.get("ordem_ids", [])],
                    desconto_extra=desc_extra,
                    referencia_mes=int(body["referencia_mes"]) if body.get("referencia_mes") else None,
                    referencia_ano=int(body["referencia_ano"]) if body.get("referencia_ano") else None,
                    observacoes=body.get("observacoes"),
                    marcar_pago=bool(body.get("marcar_pago", False)),
                )
                fatura = fatura_use_case.gerar_fatura(dto_f)
                self._responder_json({"sucesso": True, "dados": fatura.__dict__}, status=201)
                return

            elif path == "/api/rendimentos":
                pv = Decimal(str(body.get("peso_verde_kg", "0")).replace(",", "."))
                pt = Decimal(str(body.get("peso_torrado_kg", "0")).replace(",", "."))
                cid = int(body["cliente_id"]) if body.get("cliente_id") else None
                criado_r = rendimento_use_case.registrar(
                    data_torra=body.get("data_torra", ""),
                    peso_verde_kg=pv,
                    peso_torrado_kg=pt,
                    cliente_id=cid,
                    lote_descricao=body.get("lote_descricao"),
                    observacoes=body.get("observacoes"),
                )
                self._responder_json({"sucesso": True, "dados": criado_r}, status=201)
                return

            elif path == "/api/backups":
                criado_b = backup_service.criar_backup()
                self._responder_json({"sucesso": True, "dados": criado_b}, status=201)
                return

            elif path == "/api/backups/restaurar":
                arquivo = body.get("arquivo", "")
                res = backup_service.restaurar_backup(arquivo)
                self._responder_json({"sucesso": True, "dados": res})
                return

            elif path == "/api/config/logo":
                for ext in ("png", "jpg", "jpeg", "webp"):
                    antigo = DATA_DIR / f"logo_empresa.{ext}"
                    if antigo.exists():
                        antigo.unlink()

                if body.get("restaurar_padrao"):
                    self._responder_json({"sucesso": True, "dados": {"padrao": True}})
                    return

                data_url = str(body.get("imagem_base64", "")).strip()
                if not data_url.startswith("data:image/") or ";base64," not in data_url:
                    raise ValueError("Formato de imagem inválido. Envie PNG, JPG ou WEBP.")
                cabecalho, b64_dados = data_url.split(";base64,", 1)
                mime = cabecalho[len("data:"):].lower()
                ext_map = {
                    "image/png": "png",
                    "image/jpeg": "jpg",
                    "image/jpg": "jpg",
                    "image/webp": "webp",
                }
                if mime not in ext_map:
                    raise ValueError("Tipo de imagem não suportado. Use PNG, JPG ou WEBP.")
                raw_bytes = base64.b64decode(b64_dados)
                if len(raw_bytes) > 2 * 1024 * 1024:
                    raise ValueError("A imagem da logo deve ter no máximo 2 MB.")
                destino = DATA_DIR / f"logo_empresa.{ext_map[mime]}"
                destino.write_bytes(raw_bytes)
                self._responder_json({"sucesso": True, "dados": {"arquivo": destino.name}})
                return

            elif path == "/api/config/assinatura":
                for ext in ("png", "jpg", "jpeg", "webp"):
                    antigo = DATA_DIR / f"assinatura_empresa.{ext}"
                    if antigo.exists():
                        antigo.unlink()

                if body.get("remover"):
                    self._responder_json({"sucesso": True, "dados": {"removida": True}})
                    return

                data_url = str(body.get("imagem_base64", "")).strip()
                if not data_url.startswith("data:image/") or ";base64," not in data_url:
                    raise ValueError("Formato de imagem inválido. Envie PNG, JPG ou WEBP.")
                cabecalho, b64_dados = data_url.split(";base64,", 1)
                mime = cabecalho[len("data:"):].lower()
                ext_map = {
                    "image/png": "png",
                    "image/jpeg": "jpg",
                    "image/jpg": "jpg",
                    "image/webp": "webp",
                }
                if mime not in ext_map:
                    raise ValueError("Tipo de imagem não suportado. Use PNG, JPG ou WEBP.")
                raw_bytes = base64.b64decode(b64_dados)
                if len(raw_bytes) > 2 * 1024 * 1024:
                    raise ValueError("A imagem da assinatura deve ter no máximo 2 MB.")
                destino = DATA_DIR / f"assinatura_empresa.{ext_map[mime]}"
                destino.write_bytes(raw_bytes)
                self._responder_json({"sucesso": True, "dados": {"arquivo": destino.name}})
                return

            elif path == "/api/sistema/atualizar":
                download_url = str(body.get("download_url", "")).strip()
                res_upd = updater_service.aplicar_atualizacao(download_url, backup_service)
                self._responder_json({"sucesso": True, "dados": res_upd})
                return

            elif path == "/api/sistema/anos":
                anos_atuais = self._listar_anos_disponiveis()
                ano_req = body.get("ano")
                novo_ano = int(ano_req) if ano_req is not None and str(ano_req).strip() != "" else (max(anos_atuais) + 1)
                if novo_ano < 2020 or novo_ano > 2100:
                    raise ValueError("Informe um ano válido entre 2020 e 2100.")
                todos = sorted(set(anos_atuais) | {novo_ano})
                fatura_use_case.salvar_config_empresa({"anos_ativos": ",".join(str(a) for a in todos)})
                self._responder_json({
                    "sucesso": True,
                    "dados": {"ano_criado": novo_ano, "anos": todos},
                }, status=201)
                return

            elif path in ("/api/csv/salvar-local/clientes", "/api/csv/salvar-local/servicos", "/api/csv/salvar-local/ordens"):
                setor = path.split("/")[-1]
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                if setor == "clientes":
                    csv_str = csv_sync_use_case.exportar_clientes_csv()
                    nome_arq = f"clientes_legrug_{ts}.csv"
                elif setor == "servicos":
                    csv_str = csv_sync_use_case.exportar_servicos_csv()
                    nome_arq = f"tabela_precos_legrug_{ts}.csv"
                else:
                    csv_str = csv_sync_use_case.exportar_ordens_csv()
                    nome_arq = f"ordens_servico_legrug_{ts}.csv"

                downloads_dir = Path.home() / "Downloads"
                pasta_destino = downloads_dir if downloads_dir.exists() else OUTPUT_PDF_DIR
                caminho_final = pasta_destino / nome_arq
                caminho_final.write_text(csv_str, encoding="utf-8")
                try:
                    subprocess.Popen(["explorer", "/select,", str(caminho_final)])
                except Exception:
                    pass
                self._responder_json({"sucesso": True, "dados": {"arquivo": nome_arq, "caminho": str(caminho_final)}})
                return

            elif path in ("/api/csv/importar/clientes", "/api/csv/importar/servicos", "/api/csv/importar/ordens"):
                conteudo_csv = str(body.get("conteudo_csv", ""))
                if not conteudo_csv.strip():
                    raise ValueError("Conteúdo CSV vazio.")
                # Backup preventivo automático antes de qualquer importação em lote
                bkp_prev = backup_service.criar_backup(prefixo="pre_import_csv")
                if path.endswith("/clientes"):
                    res_imp = csv_sync_use_case.importar_clientes_csv(conteudo_csv)
                elif path.endswith("/servicos"):
                    res_imp = csv_sync_use_case.importar_servicos_csv(conteudo_csv)
                else:
                    res_imp = csv_sync_use_case.importar_ordens_csv(conteudo_csv)
                res_imp["backup_preventivo"] = bkp_prev["arquivo"]
                self._responder_json({"sucesso": True, "dados": res_imp})
                return

            self.send_error(404, "Rota POST não encontrada")
        except Exception as e:
            self._responder_json({"sucesso": False, "erro": str(e)}, status=400)

    def do_PUT(self) -> None:
        path = urllib.parse.urlparse(self.path).path
        body = self._ler_json_body()

        try:
            if path.startswith("/api/clientes/"):
                cliente_id = int(path.split("/")[-1])
                dto = AtualizarClienteDTO(
                    id=cliente_id,
                    nome=body.get("nome", ""),
                    tipo=body.get("tipo", "AVULSO"),
                    telefone=body.get("telefone"),
                    email=body.get("email"),
                    observacoes=body.get("observacoes"),
                    ativo=body.get("ativo", True),
                )
                atualizado = cliente_use_case.atualizar(dto)
                self._responder_json({"sucesso": True, "dados": atualizado.__dict__})
                return

            elif path.startswith("/api/servicos/"):
                servico_id = int(path.split("/")[-1])
                dto_s = AtualizarTipoServicoDTO(
                    id=servico_id,
                    nome=body.get("nome", ""),
                    preco_kg_verde=Decimal(str(body.get("preco_kg_verde", "0")).replace(",", ".")),
                    descricao=body.get("descricao"),
                    ativo=body.get("ativo", True),
                )
                atualizado_s = servico_use_case.atualizar(dto_s)
                self._responder_json({"sucesso": True, "dados": atualizado_s.__dict__})
                return

            elif path.startswith("/api/ordens/") and path.endswith("/status"):
                partes = path.strip("/").split("/")
                ordem_id = int(partes[2])
                novo_status = body.get("status", "")
                atualizada_o = ordem_use_case.alternar_status(ordem_id, novo_status)
                if atualizada_o:
                    self._responder_json({"sucesso": True, "dados": atualizada_o.__dict__})
                else:
                    self._responder_json({"sucesso": False, "erro": "Ordem não encontrada"}, status=404)
                return

            elif path.startswith("/api/ordens/") and path.endswith("/rendimento"):
                partes = path.strip("/").split("/")
                ordem_id = int(partes[2])
                pt_raw = body.get("peso_torrado_kg")
                pt_val = (
                    Decimal(str(pt_raw).strip().replace(",", "."))
                    if pt_raw is not None and str(pt_raw).strip() != ""
                    else None
                )
                atualizada_r = ordem_use_case.atualizar_rendimento(ordem_id, pt_val)
                if atualizada_r:
                    self._responder_json({"sucesso": True, "dados": atualizada_r.__dict__})
                else:
                    self._responder_json({"sucesso": False, "erro": "Ordem não encontrada"}, status=404)
                return

            elif path.startswith("/api/ordens/"):
                ordem_id = int(path.strip("/").split("/")[-1])
                peso_str = str(body.get("peso_kg_verde", "0")).replace(",", ".")
                desc_str = str(body.get("desconto", "0")).replace(",", ".")
                pct_raw = body.get("desconto_percentual")
                pct_val = (
                    Decimal(str(pct_raw).strip().replace(",", "."))
                    if pct_raw is not None and str(pct_raw).strip() != ""
                    else None
                )
                dto_upd = AtualizarOrdemServicoDTO(
                    id=ordem_id,
                    cliente_id=int(body["cliente_id"]),
                    tipo_servico_id=int(body["tipo_servico_id"]),
                    peso_kg_verde=Decimal(peso_str),
                    data_entrada=body.get("data_entrada", ""),
                    desconto=Decimal(desc_str),
                    observacoes=body.get("observacoes"),
                    desconto_percentual=pct_val,
                )
                atualizada_o = ordem_use_case.atualizar(dto_upd)
                if atualizada_o:
                    self._responder_json({"sucesso": True, "dados": atualizada_o.__dict__})
                else:
                    self._responder_json({"sucesso": False, "erro": "Ordem não encontrada"}, status=404)
                return

            elif path.startswith("/api/faturas/") and path.endswith("/pagar"):
                partes = path.strip("/").split("/")
                fatura_id = int(partes[2])
                paga = fatura_use_case.confirmar_pagamento_em_lote(fatura_id)
                if paga:
                    self._responder_json({"sucesso": True, "dados": paga})
                else:
                    self._responder_json({"sucesso": False, "erro": "Fatura não encontrada"}, status=404)
                return

            elif path.startswith("/api/faturas/") and path.endswith("/reverter-pagamento"):
                partes = path.strip("/").split("/")
                fatura_id = int(partes[2])
                motivo = str(body.get("motivo") or "Reversão de pagamento para Em Aberto").strip()
                revertida = fatura_use_case.reverter_pagamento_em_lote(fatura_id, motivo=motivo)
                if revertida:
                    self._responder_json({"sucesso": True, "dados": revertida})
                else:
                    self._responder_json({"sucesso": False, "erro": "Fatura não encontrada"}, status=404)
                return

            elif path == "/api/config/empresa":
                cfg = fatura_use_case.salvar_config_empresa(body)
                self._responder_json({"sucesso": True, "dados": cfg})
                return

            self.send_error(404, "Rota PUT não encontrada")
        except Exception as e:
            self._responder_json({"sucesso": False, "erro": str(e)}, status=400)

    def do_DELETE(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        motivo = query.get("motivo", [""])[0].strip()

        try:
            if path.startswith("/api/ordens/"):
                ordem_id = int(path.split("/")[-1])
                removido = ordem_use_case.excluir(ordem_id, motivo=motivo or "Estorno operacional")
                self._responder_json({"sucesso": removido})
                return
            elif path.startswith("/api/servicos/"):
                servico_id = int(path.split("/")[-1])
                removido = servico_use_case.excluir(servico_id, motivo=motivo or "Desativação na tabela de preços")
                self._responder_json({"sucesso": removido})
                return
            elif path.startswith("/api/clientes/"):
                cliente_id = int(path.split("/")[-1])
                removido = cliente_use_case.excluir(cliente_id, motivo=motivo or "Desativação de cliente")
                self._responder_json({"sucesso": removido})
                return
            elif path.startswith("/api/rendimentos/"):
                reg_id = int(path.split("/")[-1])
                removido = rendimento_use_case.excluir(reg_id, motivo=motivo or "Estorno de registro de rendimento")
                self._responder_json({"sucesso": removido})
                return
            elif path.startswith("/api/faturas/"):
                fatura_id = int(path.split("/")[-1])
                removido = fatura_use_case.excluir_fatura(fatura_id, motivo=motivo or "Estorno de nota de cobrança")
                self._responder_json({"sucesso": removido})
                return
            self.send_error(404, "Rota DELETE não encontrada")
        except Exception as e:
            self._responder_json({"sucesso": False, "erro": str(e)}, status=400)


class LegrugHTTPServer(ThreadingHTTPServer):
    """Servidor HTTP multi-thread com porta exclusiva (evita colisão SO_REUSEADDR no Windows)."""
    allow_reuse_address = False
    daemon_threads = True


def iniciar_servidor(porta: int = 8080) -> LegrugHTTPServer:
    """Inicia o servidor HTTP local exclusivo."""
    return LegrugHTTPServer(("127.0.0.1", porta), TorrefadorRequestHandler)
