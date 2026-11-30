"""Módulo de configuração do Legrug (compatível com Python e executável legrug.exe)."""
import os
import sys
from pathlib import Path

# Versão semântica atual (SemVer) e repositório público para Auto-Updater
APP_VERSION = "1.2.3"
GITHUB_REPO = "GhostGurgel/Legrug"

# Detecta se está rodando como executável empacotado (PyInstaller) ou via Python
IS_FROZEN = getattr(sys, "frozen", False)

# Diretório de recursos embutidos (templates HTML, CSS, JS, logo)
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))

# Diretório gravável ao lado do executável (ou raiz do projeto)
BASE_DIR = Path(sys.executable).resolve().parent if IS_FROZEN else Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
BACKUP_DIR = BASE_DIR / "backups"
OUTPUT_PDF_DIR = BASE_DIR / "documentos_emitidos"

TEMPLATES_DIR = RESOURCE_DIR / "src" / "presentation" / "templates"
STATIC_DIR = RESOURCE_DIR / "src" / "presentation" / "static"

# Permite que o usuário customize templates de nota em uma pasta 'print_templates/' ao lado do .exe
_external_print_dir = BASE_DIR / "print_templates"
PRINT_TEMPLATES_DIR = (
    _external_print_dir
    if _external_print_dir.exists()
    else RESOURCE_DIR / "src" / "presentation" / "print_templates"
)

# Caminho do banco de dados local SQLite
DATABASE_PATH = os.getenv("LEGRUG_DB_PATH", os.getenv("TORREFADOR_DB_PATH", str(DATA_DIR / "torrefador.db")))

# Garantir existência de pastas operacionais
DATA_DIR.mkdir(parents=True, exist_ok=True)
BACKUP_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PDF_DIR.mkdir(parents=True, exist_ok=True)
