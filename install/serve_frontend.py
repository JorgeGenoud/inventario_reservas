#!/usr/bin/env python
"""Servidor estatico SPA + Reverse Proxy /api hacia FastAPI (cero dependencias externas)."""
from __future__ import annotations

import argparse
import ipaddress
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import urllib.error
import urllib.request


def _build_backend_opener(backend_url: str) -> urllib.request.OpenerDirector:
    hostname = urlsplit(backend_url).hostname
    is_loopback = hostname is not None and hostname.casefold() == "localhost"
    if hostname and not is_loopback:
        try:
            is_loopback = ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            pass

    if is_loopback:
        return urllib.request.build_opener(urllib.request.ProxyHandler({}))
    return urllib.request.build_opener()


class SpaProxyHandler(SimpleHTTPRequestHandler):
    backend_url: str = "http://127.0.0.1:8501"
    backend_opener: urllib.request.OpenerDirector = _build_backend_opener(backend_url)
    dist_dir: Path = Path(".")

    def _proxy_api(self) -> None:
        target = f"{self.backend_url.rstrip('/')}{self.path}"
        content_len = int(self.headers.get("Content-Length", "0") or "0")
        body = self.rfile.read(content_len) if content_len > 0 else None

        headers = {}
        for k, v in self.headers.items():
            if k.lower() in ("host", "content-length", "connection"):
                continue
            headers[k] = v

        req = urllib.request.Request(target, data=body, headers=headers, method=self.command)
        try:
            with self.backend_opener.open(req, timeout=300) as resp:
                self.send_response(resp.status)
                for hk, hv in resp.getheaders():
                    if hk.lower() in ("transfer-encoding", "connection"):
                        continue
                    self.send_header(hk, hv)
                self.end_headers()
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
        except urllib.error.HTTPError as err:
            err_body = err.read()
            self.send_response(err.code)
            for hk, hv in err.headers.items():
                if hk.lower() in ("transfer-encoding", "connection", "content-length"):
                    continue
                self.send_header(hk, hv)
            self.send_header("Content-Length", str(len(err_body)))
            self.end_headers()
            self.wfile.write(err_body)
        except Exception as exc:
            msg = f'{{"detail": "Proxy error: {exc}"}}'.encode("utf-8")
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)

    def do_GET(self) -> None:
        if self.path.startswith("/api") or self.path == "/health":
            return self._proxy_api()
        rel = self.path.split("?", 1)[0].lstrip("/")
        candidate = self.dist_dir / rel
        if rel and candidate.exists() and candidate.is_file():
            return super().do_GET()
        self.path = "/index.html"
        return super().do_GET()

    def do_POST(self) -> None:
        return self._proxy_api()

    def do_PATCH(self) -> None:
        return self._proxy_api()

    def do_PUT(self) -> None:
        return self._proxy_api()

    def do_DELETE(self) -> None:
        return self._proxy_api()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dist", required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8502)
    parser.add_argument("--backend", default="http://127.0.0.1:8501")
    args = parser.parse_args()

    dist_path = Path(args.dist).resolve()
    SpaProxyHandler.backend_url = args.backend
    SpaProxyHandler.backend_opener = _build_backend_opener(args.backend)
    SpaProxyHandler.dist_dir = dist_path

    handler = partial(SpaProxyHandler, directory=str(dist_path))
    server = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"Frontend SPA escuchando en http://{args.host}:{args.port} -> API {args.backend}")
    server.serve_forever()


if __name__ == "__main__":
    main()
