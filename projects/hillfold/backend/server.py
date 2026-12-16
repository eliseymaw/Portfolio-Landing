"""Manual loopback-only demo. No accounts, remote calls or payment handling."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from socketserver import TCPServer
from urllib.parse import parse_qsl, unquote, urlsplit

from stays import Problem, Reservations

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
MEDIA = {
    ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8", ".json": "application/json",
    ".svg": "image/svg+xml", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".png": "image/png", ".webp": "image/webp", ".avif": "image/avif",
    ".gif": "image/gif", ".ico": "image/x-icon", ".woff2": "font/woff2",
    ".woff": "font/woff", ".ttf": "font/ttf", ".otf": "font/otf",
}


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Repeated field")
    return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, status, data, mime="text/plain; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; connect-src 'self'; "
                         "style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; "
                         "img-src 'self' data: blob:; font-src 'self' data:; "
                         "object-src 'none'; frame-ancestors 'none'; form-action 'self'")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _json(self, response):
        status, body = response
        self._send(status, json.dumps(body, separators=(",", ":")).encode(),
                   "application/json; charset=utf-8")

    def _local(self):
        port = self.server.server_port
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        if host not in (f"127.0.0.1:{port}", f"localhost:{port}") or (
                origin is not None and origin != f"http://{host}"):
            self._send(403, b"Use the local demo address.")
            return False
        return True

    def do_GET(self):
        if not self._local():
            return
        url = urlsplit(self.path)
        if url.path.startswith("/api/"):
            try:
                query = unique(parse_qsl(url.query, keep_blank_values=True, strict_parsing=True, max_num_fields=4))
            except ValueError:
                return self._json(self.server.app.error(Problem("invalid_dates", "Use one date range.", 400)))
            return self._json(self.server.app.handle("GET", url.path, query))
        root = self.server.frontend
        if url.path in ("/", "/index.html"):
            file, mime = root / "index.html", "text/html; charset=utf-8"
        elif url.path.startswith("/assets/"):
            parts = unquote(url.path[len("/assets/"):]).split("/")
            if any(part in ("", ".", "..") or any(c in part for c in ("\\", ":", "\x00")) for part in parts):
                return self._send(404, b"Unknown asset.")
            file = root.joinpath("assets", *parts).resolve()
            mime = MEDIA.get(file.suffix.lower())
            if not mime or not file.is_relative_to(root / "assets"):
                return self._send(404, b"Unknown asset.")
        else:
            return self._send(404, b"Use / or /api/state.")
        try:
            if not file.resolve().is_relative_to(root):
                return self._send(404, b"Unknown file.")
            data = file.read_bytes()
        except OSError:
            return self._send(404, b"Frontend file unavailable. See /api/state.")
        self._send(200, data, mime)

    do_HEAD = do_GET

    def do_POST(self):
        if not self._local():
            return
        url = urlsplit(self.path)
        try:
            if self.headers.get_content_type() != "application/json":
                raise Problem("invalid_input", "Send an application/json object.", 415)
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 2048 or url.query:
                raise Problem("invalid_input", "Use the JSON body for all fields.", 400)
            data = json.loads(self.rfile.read(length).decode("utf-8"), object_pairs_hook=unique)
        except (ValueError, RecursionError):
            return self._json(self.server.app.error(Problem("invalid_input", "Invalid JSON object.", 400)))
        except Problem as exc:
            return self._json(self.server.app.error(exc))
        self._json(self.server.app.handle("POST", url.path, data))


class DemoServer(ThreadingHTTPServer):
    daemon_threads = False

    def server_bind(self):
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address

    def __init__(self, port=8770, frontend=FRONTEND):
        super().__init__(("127.0.0.1", port), Handler)
        self.frontend = Path(frontend).resolve()
        self.app = Reservations()

    def server_close(self):
        super().server_close()
        if hasattr(self, "app"):
            self.app.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8770)
    args = parser.parse_args()
    with DemoServer(args.port) as httpd:
        print(f"Demo only. Open http://127.0.0.1:{httpd.server_port}/  Stop with Ctrl+C.", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
