"""Ponto de entrada da aplicação desktop Legrug."""
import sys
import threading
import webbrowser
from src.config import DATABASE_PATH
from src.presentation.server import iniciar_servidor

def main() -> None:
    porta = 8080
    print("=====================================================")
    print("             Legrug — Gestão de Torrefação           ")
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
        webview.create_window("Legrug — Gestão de Torrefação", f"http://127.0.0.1:{porta}", width=1160, height=740)
        webview.start()
    except (ImportError, Exception):
        # Fallback elegante: abre o navegador padrão na porta local
        print("Abrindo Legrug no navegador local padrão...")
        webbrowser.open(f"http://127.0.0.1:{porta}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nEncerrando Legrug...")
        finally:
            server.server_close()

if __name__ == "__main__":
    main()
