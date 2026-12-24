"""Run __APP_NAME__ as a desktop window: python desktop.py"""

import socket
import threading

import webview
from werkzeug.serving import make_server

from app import create_app


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def main() -> None:
    app = create_app()
    server = make_server("127.0.0.1", _free_port(), app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    webview.create_window(app.config["APP_NAME"], url, width=1280, height=800, min_size=(1024, 700))
    try:
        webview.start()
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
