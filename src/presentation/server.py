"""Servidor HTTP e API REST local para a interface Desktop do TorrefadorADM."""
import json
import mimetypes
import os
import urllib.parse
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict

from src.application.dtos.cliente_dto import AtualizarClienteDTO, CriarClienteDTO
from src.application.dtos.ordem_servico_dto import CriarOrdemServicoDTO
from src.application.dtos.tipo_servico_dto import (
    AtualizarTipoServicoDTO,
    CriarTipoServicoDTO,
)
from src.application.use_cases.cliente_use_cases import GerenciarClientesUseCase
from src.application.use_cases.ordem_servico_use_cases import (
    GerenciarOrdensServicoUseCase,
)
from src.application.use_cases.tipo_servico_use_cases import GerenciarTabelaPrecosUseCase
from src.config import STATIC_DIR, TEMPLATES_DIR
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

# Inicialização da camada de persistência e casos de uso
db_manager = DatabaseManager()
cliente_repo = SqliteClienteRepository(db_manager)
tipo_servico_repo = SqliteTipoServicoRepository(db_manager)
ordem_repo = SqliteOrdemServicoRepository(db_manager)

cliente_use_case = GerenciarClientesUseCase(cliente_repo)
servico_use_case = GerenciarTabelaPrecosUseCase(tipo_servico_repo)
ordem_use_case = GerenciarOrdensServicoUseCase(ordem_repo, cliente_repo, tipo_servico_repo)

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

    def _servir_arquivo(self, file_path: Path) -> None:
        if not file_path.exists() or not file_path.is_file():
            self.send_error(404, "Arquivo não encontrado")
            return

        content_type, _ = mimetypes.guess_type(str(file_path))
        if not content_type:
            content_type = "application/octet-stream"

        with open(file_path, "rb") as f:
            conteudo = f.read()

        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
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
                dto_o = CriarOrdemServicoDTO(
                    cliente_id=int(body["cliente_id"]),
                    tipo_servico_id=int(body["tipo_servico_id"]),
                    peso_kg_verde=Decimal(peso_str),
                    data_entrada=body.get("data_entrada", ""),
                    desconto=Decimal(desc_str),
                    observacoes=body.get("observacoes"),
                )
                criado_o = ordem_use_case.criar(dto_o)
                self._responder_json({"sucesso": True, "dados": criado_o.__dict__}, status=201)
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

            elif "/status" in path:
                # Exemplo: /api/ordens/10/status
                partes = path.strip("/").split("/")
                ordem_id = int(partes[2])
                novo_status = body.get("status", "")
                atualizada_o = ordem_use_case.alternar_status(ordem_id, novo_status)
                if atualizada_o:
                    self._responder_json({"sucesso": True, "dados": atualizada_o.__dict__})
                else:
                    self._responder_json({"sucesso": False, "erro": "Ordem não encontrada"}, status=404)
                return

            self.send_error(404, "Rota PUT não encontrada")
        except Exception as e:
            self._responder_json({"sucesso": False, "erro": str(e)}, status=400)

    def do_DELETE(self) -> None:
        path = urllib.parse.urlparse(self.path).path
        try:
            if path.startswith("/api/ordens/"):
                ordem_id = int(path.split("/")[-1])
                removido = ordem_use_case.excluir(ordem_id)
                self._responder_json({"sucesso": removido})
                return
            self.send_error(404, "Rota DELETE não encontrada")
        except Exception as e:
            self._responder_json({"sucesso": False, "erro": str(e)}, status=400)

def iniciar_servidor(porta: int = 8080) -> HTTPServer:
    """Inicia o servidor HTTP local."""
    server = HTTPServer(("127.0.0.1", porta), TorrefadorRequestHandler)
    return server
