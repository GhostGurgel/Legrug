"""Serviço de Backup Atômico (VACUUM INTO) e Restauração Segura para SQLite."""
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from src.config import BACKUP_DIR, DATABASE_PATH


class BackupService:
    """Gerencia snapshots atômicos e restauração segura do banco torrefador.db."""

    def __init__(self, db_path: str = DATABASE_PATH, backup_dir: Path = BACKUP_DIR) -> None:
        self.db_path = Path(db_path)
        self.backup_dir = backup_dir
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    def criar_backup(self, prefixo: str = "backup_torrefador") -> Dict[str, Any]:
        """Gera snapshot consistente via VACUUM INTO (seguro mesmo com WAL mode ativo)."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        nome_arquivo = f"{prefixo}_{timestamp}.db"
        destino = self.backup_dir / nome_arquivo

        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        try:
            # VACUUM INTO cria cópia consistente e compactada em 1 operação atômica
            destino_escaped = str(destino).replace("'", "''")
            conn.execute(f"VACUUM INTO '{destino_escaped}';")
        finally:
            conn.close()

        tamanho_kb = round(destino.stat().st_size / 1024, 2)
        return {
            "arquivo": nome_arquivo,
            "caminho": str(destino),
            "tamanho_kb": tamanho_kb,
            "criado_em": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        }

    def executar_backup_automatico_diario(self, manter_ultimos: int = 30) -> Dict[str, Any]:
        """Cria 1 snapshot automático diário na inicialização e aplica retenção dos antigos."""
        if not self.db_path.exists():
            return {"executado": False, "motivo": "Banco ainda não criado"}

        hoje = datetime.now().strftime("%Y%m%d")
        nome_diario = f"auto_backup_{hoje}.db"
        destino = self.backup_dir / nome_diario

        if destino.exists():
            return {"executado": False, "arquivo": nome_diario, "motivo": "Backup automático de hoje já existe"}

        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        try:
            destino_escaped = str(destino).replace("'", "''")
            conn.execute(f"VACUUM INTO '{destino_escaped}';")
        finally:
            conn.close()

        # Retenção: mantém apenas os últimos N backups automáticos (nunca apaga manuais)
        autos = sorted(self.backup_dir.glob("auto_backup_*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
        for antigo in autos[manter_ultimos:]:
            try:
                antigo.unlink()
            except Exception:
                pass

        return {
            "executado": True,
            "arquivo": nome_diario,
            "tamanho_kb": round(destino.stat().st_size / 1024, 2),
        }

    def listar_backups(self) -> List[Dict[str, Any]]:
        """Lista todos os arquivos .db presentes na pasta backups/ ordenados do mais recente."""
        arquivos = sorted(
            self.backup_dir.glob("*.db"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        resultado = []
        for arq in arquivos:
            st = arq.stat()
            resultado.append({
                "arquivo": arq.name,
                "caminho": str(arq),
                "tamanho_kb": round(st.st_size / 1024, 2),
                "criado_em": datetime.fromtimestamp(st.st_mtime).strftime("%d/%m/%Y %H:%M:%S"),
            })
        return resultado

    def obter_caminho_backup(self, nome_arquivo: str) -> Path:
        """Retorna caminho validado contra path traversal."""
        nome_seguro = Path(nome_arquivo).name
        caminho = self.backup_dir / nome_seguro
        if not caminho.exists() or caminho.suffix.lower() != ".db":
            raise FileNotFoundError(f"Arquivo de backup não encontrado: {nome_seguro}")
        return caminho

    def restaurar_backup(self, nome_arquivo: str) -> Dict[str, Any]:
        """Restaura um backup após validar integridade e criar cópia de segurança prévia."""
        origem = self.obter_caminho_backup(nome_arquivo)

        # 1. Validar se o arquivo é um banco SQLite íntegro com tabela clientes
        conn_check = sqlite3.connect(str(origem))
        try:
            integridade = conn_check.execute("PRAGMA integrity_check;").fetchone()[0]
            if integridade != "ok":
                raise ValueError(f"Arquivo de backup corrompido: {integridade}")
            tabelas = {r[0] for r in conn_check.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            if "clientes" not in tabelas or "ordens_servico" not in tabelas:
                raise ValueError("Arquivo selecionado não é um banco válido do TorrefadorADM.")
        finally:
            conn_check.close()

        # 2. Criar cópia preventiva automática antes de sobrescrever o banco atual
        preventivo = self.criar_backup(prefixo="pre_restore_seguranca")

        # 3. Remover arquivos WAL/SHM residuais e restaurar o snapshot
        for sufixo in ("-wal", "-shm"):
            wal_file = Path(f"{self.db_path}{sufixo}")
            if wal_file.exists():
                wal_file.unlink()

        shutil.copy2(origem, self.db_path)
        return {
            "restaurado_de": origem.name,
            "backup_preventivo": preventivo["arquivo"],
            "mensagem": f"Banco restaurado de {origem.name}. Cópia preventiva salva em {preventivo['arquivo']}.",
        }
