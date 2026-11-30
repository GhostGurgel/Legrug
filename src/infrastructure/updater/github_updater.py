"""Serviço de Auto-Updater via GitHub Releases (zero dependências externas, offline-safe)."""
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from src.config import APP_VERSION, BASE_DIR, GITHUB_REPO, IS_FROZEN
from src.infrastructure.database.backup_service import BackupService


def parse_version(tag: str) -> Tuple[int, ...]:
    """Converte tags SemVer ('v1.1.0', '1.2.3') em tupla comparável (1, 1, 0)."""
    limpa = re.sub(r"^[^\d]*", "", (tag or "").strip())
    partes = re.findall(r"\d+", limpa)
    if not partes:
        return (0, 0, 0)
    return tuple(int(p) for p in partes[:3])


class GitHubUpdaterService:
    """Consulta GitHub Releases públicos e aplica atualização segura do legrug.exe."""

    def __init__(
        self,
        repo: str = GITHUB_REPO,
        versao_atual: str = APP_VERSION,
        base_dir: Path = BASE_DIR,
        is_frozen: bool = IS_FROZEN,
    ) -> None:
        self.repo = repo
        self.versao_atual = versao_atual
        self.base_dir = base_dir
        self.is_frozen = is_frozen

    def verificar_atualizacao(self, timeout: float = 4.0) -> Dict[str, Any]:
        """Consulta a última Release pública no GitHub sem travar em modo offline."""
        url = f"https://api.github.com/repos/{self.repo}/releases/latest"
        req = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": f"Legrug-Updater/{self.versao_atual}",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                release = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {
                    "disponivel": False,
                    "versao_atual": self.versao_atual,
                    "modo_executavel": self.is_frozen,
                    "offline": False,
                    "mensagem": "Nenhuma release publicada no GitHub ainda.",
                }
            return {
                "disponivel": False,
                "versao_atual": self.versao_atual,
                "modo_executavel": self.is_frozen,
                "offline": True,
                "mensagem": f"Não foi possível consultar o GitHub (HTTP {e.code}).",
            }
        except Exception:
            return {
                "disponivel": False,
                "versao_atual": self.versao_atual,
                "modo_executavel": self.is_frozen,
                "offline": True,
                "mensagem": "Sem conexão com a internet no momento (modo offline ativo).",
            }

        tag = str(release.get("tag_name") or "").strip()
        titulo = str(release.get("name") or "").strip()
        # Extrai SemVer da tag (ex.: v1.2.2); se a tag não tiver números, faz fallback para o título
        versao_fonte = tag if parse_version(tag) != (0, 0, 0) else titulo
        ver_tuple = parse_version(versao_fonte)
        versao_remota = ".".join(str(x) for x in ver_tuple) if ver_tuple != (0, 0, 0) else "0.0.0"
        disponivel = ver_tuple > parse_version(self.versao_atual)

        # Seleciona o asset legrug.exe (ou primeiro .exe encontrado)
        download_url: Optional[str] = None
        tamanho_mb: Optional[float] = None
        assets = release.get("assets") or []
        for asset in assets:
            nome = str(asset.get("name") or "").lower()
            if nome == "legrug.exe" or (nome.endswith(".exe") and download_url is None):
                download_url = asset.get("browser_download_url")
                size_bytes = int(asset.get("size") or 0)
                tamanho_mb = round(size_bytes / (1024 * 1024), 2) if size_bytes else None
                if nome == "legrug.exe":
                    break

        if disponivel and not download_url:
            mensagem = (
                f"Nova versão v{versao_remota} encontrada no GitHub, "
                "mas o arquivo legrug.exe ainda não foi anexado na Release."
            )
        elif disponivel and download_url:
            mensagem = f"Nova versão v{versao_remota} disponível!"
        else:
            mensagem = f"Você já está na versão mais recente (v{self.versao_atual})."

        return {
            "disponivel": disponivel and bool(download_url),
            "versao_atual": self.versao_atual,
            "versao_nova": versao_remota,
            "tag": tag,
            "titulo": titulo or f"Legrug {tag}",
            "notas": (release.get("body") or "").strip(),
            "download_url": download_url,
            "tamanho_mb": tamanho_mb,
            "release_url": release.get("html_url") or f"https://github.com/{self.repo}/releases",
            "modo_executavel": self.is_frozen,
            "offline": False,
            "mensagem": mensagem,
        }

    def aplicar_atualizacao(
        self, download_url: str, backup_service: BackupService
    ) -> Dict[str, Any]:
        """Faz backup preventivo, baixa o novo legrug.exe e agenda troca + reinício."""
        if not self.is_frozen:
            raise ValueError(
                "A troca automática do executável funciona apenas ao rodar pelo legrug.exe. "
                "Em modo Python, utilize 'git pull'."
            )

        url = (download_url or "").strip()
        if not (
            url.startswith("https://github.com/")
            or url.startswith("https://objects.githubusercontent.com/")
            or url.startswith("https://release-assets.githubusercontent.com/")
        ):
            raise ValueError("URL de download não autorizada (somente GitHub oficial).")

        # 1. Backup preventivo obrigatório antes de atualizar
        bkp = backup_service.criar_backup(prefixo="pre_update_seguranca")

        # 2. Download do novo executável
        destino_novo = self.base_dir / "legrug_update.exe"
        req = urllib.request.Request(
            url, headers={"User-Agent": f"Legrug-Updater/{self.versao_atual}"}
        )
        with urllib.request.urlopen(req, timeout=60.0) as resp:
            conteudo = resp.read()

        if len(conteudo) < 1_000_000:
            raise ValueError("Arquivo baixado inválido ou incompleto (< 1 MB). Atualização cancelada.")

        destino_novo.write_bytes(conteudo)

        # 3. Script .bat seguro para aguardar encerramento, substituir legrug.exe e reabrir
        exe_atual = Path(sys.executable).resolve()
        bat_path = self.base_dir / "_atualizar_legrug.bat"
        bat_script = (
            "@echo off\r\n"
            "timeout /t 2 /nobreak > nul\r\n"
            ":retry\r\n"
            f'move /Y "{destino_novo}" "{exe_atual}" > nul 2>&1\r\n'
            "if errorlevel 1 (\r\n"
            "    timeout /t 1 /nobreak > nul\r\n"
            "    goto retry\r\n"
            ")\r\n"
            f'start "" "{exe_atual}"\r\n'
            'del "%~f0"\r\n'
        )
        bat_path.write_text(bat_script, encoding="utf-8")

        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.Popen(
            ["cmd.exe", "/c", str(bat_path)],
            cwd=str(self.base_dir),
            creationflags=creationflags,
            close_fds=True,
        )

        # 4. Encerramento suave em 1.2s para permitir o retorno HTTP JSON à interface
        def _encerrar() -> None:
            time.sleep(1.2)
            os._exit(0)

        threading.Thread(target=_encerrar, daemon=True).start()

        return {
            "atualizando": True,
            "backup_preventivo": bkp["arquivo"],
            "mensagem": (
                f"Backup preventivo salvo ({bkp['arquivo']}). "
                "O Legrug será reiniciado automaticamente na nova versão!"
            ),
        }
