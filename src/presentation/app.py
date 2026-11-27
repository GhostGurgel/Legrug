"""Ponto de entrada da aplicação desktop nativa Legrug."""
import threading
import webbrowser
from src.config import DATABASE_PATH
from src.presentation.server import iniciar_servidor


def _subir_servidor_disponivel(porta_padrao: int = 8080):
    """Tenta subir na porta padrão; se ocupada, aloca porta livre automaticamente."""
    try:
        server = iniciar_servidor(porta_padrao)
        return server, porta_padrao
    except OSError:
        server = iniciar_servidor(0)
        return server, server.server_address[1]


def main() -> None:
    server, porta = _subir_servidor_disponivel(8080)
    url = f"http://127.0.0.1:{porta}"

    try:
        import webview

        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()

        webview.create_window(
            "Legrug — Gestão de Torrefação",
            url,
            width=1240,
            height=780,
            min_size=(960, 620),
        )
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
