"""Manual local demo server. Only 127.0.0.1 is used. No persistence or integrations."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit

from shop import Problem, Shop


FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
MEDIA = {
    ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8", ".json": "application/json",
    ".svg": "image/svg+xml", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".png": "image/png", ".webp": "image/webp", ".avif": "image/avif",
    ".gif": "image/gif", ".ico": "image/x-icon", ".woff2": "font/woff2",
    ".woff": "font/woff", ".ttf": "font/ttf", ".otf": "font/otf",
    ".mp4": "video/mp4", ".webm": "video/webm",
}


def unique_object(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Repeated field")
    return dict(pairs)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # The demo keeps no request log.

    def _send(self, status, data, mime="text/plain; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; connect-src 'self'; "
                         "style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; "
                         "img-src 'self' data: blob:; media-src 'self' blob:; font-src 'self' data:; "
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
        path = urlsplit(self.path).path
        if path.startswith("/api/"):
            return self._json(self.server.shop.request("GET", path))
        root = self.server.frontend
        if path in ("/", "/index.html"):
            file, mime = root / "index.html", "text/html; charset=utf-8"
        elif path.startswith("/assets/"):
            parts = unquote(path[len("/assets/"):]).split("/")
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
            return self._send(404, b"Frontend file unavailable. The demo API is at /api/state.")
        self._send(200, data, mime)

    do_HEAD = do_GET

    def do_POST(self):
        if not self._local():
            return
        try:
            if self.headers.get_content_type() != "application/json":
                raise Problem("invalid_input", "Send an application/json object.", 415)
            length = int(self.headers.get("Content-Length", "0"))
            # A full-length description may contain JSON-escaped Unicode pairs.
            limit = 4096 if urlsplit(self.path).path == "/api/admin/copy" else 2048
            if not 1 <= length <= limit:
                raise Problem("invalid_input", "Expected a small JSON object.", 400)
            data = json.loads(self.rfile.read(length).decode("utf-8"), object_pairs_hook=unique_object)
            if not isinstance(data, dict):
                raise ValueError("Expected an object")
        except (ValueError, RecursionError):
            return self._json(self.server.shop.error(Problem("invalid_input", "Invalid JSON object.", 400)))
        except Problem as exc:
            return self._json(self.server.shop.error(exc))
        self._json(self.server.shop.request("POST", urlsplit(self.path).path, data))


class DemoServer(ThreadingHTTPServer):
    daemon_threads = False

    def __init__(self, port=8765, frontend=FRONTEND):
        super().__init__(("127.0.0.1", port), Handler)
        self.frontend = Path(frontend).resolve()
        self.shop = Shop()

    def server_close(self):
        super().server_close()
        if hasattr(self, "shop"):
            self.shop.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with DemoServer(args.port) as httpd:
        print(f"Demo only. Open http://127.0.0.1:{httpd.server_port}/  Stop with Ctrl+C.", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
