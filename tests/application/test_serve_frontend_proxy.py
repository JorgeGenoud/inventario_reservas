from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import urllib.request

from install.serve_frontend import _build_backend_opener


def test_loopback_backend_opener_bypasses_system_proxy(monkeypatch) -> None:
    monkeypatch.setenv("http_proxy", "http://127.0.0.1:1")
    monkeypatch.setenv("no_proxy", "")

    class BackendHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"backend-ok")

        def log_message(self, format: str, *args: object) -> None:
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), BackendHandler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            opener = _build_backend_opener(
                f"http://127.0.0.1:{server.server_port}"
            )
            with opener.open(
                f"http://127.0.0.1:{server.server_port}/health", timeout=2
            ) as response:
                body = response.read()
        finally:
            server.shutdown()
            thread.join()

    assert body == b"backend-ok"
