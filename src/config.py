"""Módulo de configuração do TorrefadorADM."""
import os
from pathlib import Path

# Diretórios base
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
TEMPLATES_DIR = BASE_DIR / "src" / "presentation" / "templates"
PRINT_TEMPLATES_DIR = BASE_DIR / "src" / "presentation" / "print_templates"
STATIC_DIR = BASE_DIR / "src" / "presentation" / "static"
OUTPUT_PDF_DIR = BASE_DIR / "documentos_emitidos"

# Caminho do banco de dados local SQLite
DATABASE_PATH = os.getenv("TORREFADOR_DB_PATH", str(DATA_DIR / "torrefador.db"))

# Garantir existência de pastas operacionais
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PDF_DIR.mkdir(parents=True, exist_ok=True)
