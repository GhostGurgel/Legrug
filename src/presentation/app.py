"""Ponto de entrada da aplicação desktop TorrefadorADM."""
import sys
import threading
import webbrowser
from src.config import DATABASE_PATH
from src.presentation.server import iniciar_servidor

def main() -> None:
    porta = 8080
    print("=====================================================")
    print("           TorrefadorADM — Gestão de Torrefação      ")
    print("=====================================================")
    print(f"Banco de dados SQLite: {DATABASE_PATH}")
    print(f"Servidor operacional em: http://127.0.0.1:{porta}")

    server = iniciar_servidor(porta)

    try:
        import webview
        # Se pywebview estiver disponível, abre como janela de aplicativo desktop nativa
        def rodar_servidor():
            server.serve_forever()

        t = threading.Thread(target=rodar_servidor, daemon=True)
        t.start()
        print("Iniciando janela Desktop...")
        webview.create_window("TorrefadorADM", f"http://127.0.0.1:{porta}", width=1100, height=720)
        webview.start()
    except (ImportError, Exception):
        # Fallback elegante: abre o navegador padrão na porta local
        print("Abrindo aplicação no navegador local padrão...")
        webbrowser.open(f"http://127.0.0.1:{porta}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nEncerrando TorrefadorADM...")
        finally:
            server.server_close()

if __name__ == "__main__":
    main()
