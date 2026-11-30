"""Ponto de entrada da aplicação desktop nativa Legrug."""
import base64
import threading
import webbrowser
from pathlib import Path
from src.config import DATABASE_PATH, OUTPUT_PDF_DIR
from src.presentation.server import iniciar_servidor


class _DesktopJsApi:
    """Ponte nativa pywebview para diálogo 'Salvar como...' no Windows."""

    def __init__(self) -> None:
        self._window = None

    def set_window(self, window) -> None:
        self._window = window

    def salvar_arquivo_texto(self, nome_sugerido: str, conteudo: str) -> dict:
        import webview
        if self._window is None:
            return {"sucesso": False, "erro": "Janela desktop indisponível."}
        try:
            dialog_type = webview.FileDialog.SAVE if hasattr(webview, "FileDialog") else webview.SAVE_DIALOG
            resultado = self._window.create_file_dialog(
                dialog_type,
                directory=str(OUTPUT_PDF_DIR),
                save_filename=nome_sugerido,
                file_types=("Arquivos CSV (*.csv)", "Todos os arquivos (*.*)"),
            )
            if not resultado:
                return {"sucesso": False, "cancelado": True}
            caminho = Path(resultado[0] if isinstance(resultado, (list, tuple)) else resultado)
            caminho.write_text(conteudo, encoding="utf-8")
            return {"sucesso": True, "caminho": str(caminho)}
        except Exception as exc:
            return {"sucesso": False, "erro": str(exc)}


def _subir_servidor_disponivel(porta_padrao: int = 0):
    """Aloca uma porta local livre exclusiva para esta instância do Legrug."""
    server = iniciar_servidor(porta_padrao)
    return server, server.server_address[1]


def main() -> None:
    # Backup automático diário silencioso (Fase 1 — Legrug v2.0)
    try:
        from src.infrastructure.database.backup_service import BackupService
        BackupService().executar_backup_automatico_diario(manter_ultimos=30)
    except Exception:
        pass

    # Em modo desktop nativo, porta 0 garante porta exclusiva livre sem colisão com outros apps
    server, porta = _subir_servidor_disponivel(0)
    url = f"http://127.0.0.1:{porta}"

    try:
        import webview

        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()

        js_api = _DesktopJsApi()
        janela = webview.create_window(
            "Legrug — Gestão de Torrefação",
            url,
            width=1240,
            height=780,
            min_size=(960, 620),
            js_api=js_api,
        )
        js_api.set_window(janela)
        webview.start()
    except ImportError:
        print("=====================================================")
        print("             Legrug — Gestão de Torrefação           ")
        print("=====================================================")
        print(f"Banco de dados SQLite: {DATABASE_PATH}")
        print(f"Servidor operacional em: {url}")
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    finally:
        try:
            server.shutdown()
            server.server_close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
