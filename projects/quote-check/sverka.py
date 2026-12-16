"""Local command line, standalone HTML review and loopback JSON interface."""

from __future__ import annotations

import argparse
import base64
import binascii
import csv
import json
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from engine import MAX_BYTES, Catalog, json_rows, process, reconcile, table

BASE = Path(__file__).resolve().parent
LIMIT = 2 * MAX_BYTES * 4 // 3 + 4096


def render(report, demo=False, local=False):
    """Produce a self-contained HTML file. Never interpolate untrusted strings as HTML."""
    raw = json.dumps(
        dict(report, demo=demo, local=local), ensure_ascii=False, separators=(",", ":")
    )
    raw = raw.replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")
    return (
        (BASE / "review.html").read_text(encoding="utf-8").replace("__DATA_JSON__", raw)
    )


def compare_files(catalog, order):
    if any(p.stat().st_size > MAX_BYTES for p in (catalog, order)):
        raise ValueError("Размер файла превышает 12 МБ")
    return process(catalog, order)


def demo_data():
    return process(BASE / "fixtures/catalog.csv", BASE / "fixtures/order.csv")


def from_payload(obj):
    if not isinstance(obj, dict):
        raise TypeError("Нужен JSON-объект")
    if set(obj) != {"catalog", "order"}:
        raise ValueError("Нужны поля catalog и order")

    def rows(kind):
        val = obj[kind]
        if isinstance(val, list):
            return json_rows(val, kind)
        if isinstance(val, dict) and set(val) == {"filename", "base64"}:
            if not isinstance(val["filename"], str) or not isinstance(
                val["base64"], str
            ):
                raise ValueError("Имя или содержимое файла не распознано")
            buf = base64.b64decode(val["base64"], validate=True)
            return table(buf, Path(val["filename"]).suffix, kind)
        raise ValueError("Ожидается список строк или файл с именем и данными base64")

    return reconcile(Catalog(rows("catalog")), rows("order"))


def compact(reply):
    return {
        "request_id": reply["request_id"],
        "price_id": reply["price_id"],
        "status": "draft",
        "currency": "RUB",
        "total_kopeks": reply["total"],
        "ready": reply["ready"],
        "pending": reply["pending"],
        "items": [
            {
                "line": r["line"],
                "sku": r["selected"],
                "qty": r["qty"],
                "unit": r["unit"],
                "price_kopeks": r["options"][0]["price"] if r["selected"] else None,
                "total_kopeks": r["total"],
                "source_line": r["options"][0]["source"] if r["selected"] else None,
                "issues": r["issues"],
                "reasons": r["reasons"],
                "candidate_codes": [p["sku"] for p in r["options"]]
                if not r["selected"]
                else [],
            }
            for r in reply["lines"]
        ],
    }


class Local(BaseHTTPRequestHandler):
    server_version = "Sverka"
    sys_version = ""

    def log_message(self, fmt, *args):
        pass

    def allowed(self):
        port = self.server.server_port
        hosts = (f"127.0.0.1:{port}", f"localhost:{port}")
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (
            not origin or origin in tuple("http://" + h for h in hosts)
        )

    def payload(self, content, typ="application/json", status=200):
        if not isinstance(content, bytes):
            content = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", typ + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(content)

    def answer(self, obj, status=200):
        self.payload(
            json.dumps(obj, ensure_ascii=False, separators=(",", ":")), status=status
        )

    def do_GET(self):
        if not self.allowed():
            return self.answer({"error": "Локальный доступ"}, 403)
        if self.path == "/":
            return self.payload(render(demo_data(), demo=True, local=True), "text/html")
        if self.path == "/health":
            return self.answer({"status": "ok", "schema": 1})
        if self.path == "/favicon.ico":
            return self.payload(b"", "image/x-icon", 204)
        if self.path in ("/catalog.csv", "/order.csv"):
            return self.payload(
                b"\xef\xbb\xbf" + (BASE / "fixtures" / self.path[1:]).read_bytes(),
                "text/csv",
            )
        return self.answer({"error": "Маршрут не найден"}, 404)

    def do_POST(self):
        if not self.allowed():
            return self.answer({"error": "Локальный доступ"}, 403)
        if self.path not in ("/v1/quote", "/v1/review"):
            return self.answer({"error": "Маршрут не найден"}, 404)
        if self.headers.get_content_type() != "application/json":
            return self.answer({"error": "Нужен Content-Type application/json"}, 415)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= LIMIT:
                return self.answer({"error": "Недопустимый размер запроса"}, 413)
            data = json.loads(
                self.rfile.read(n).decode("utf-8-sig"), parse_float=Decimal
            )
            quote = from_payload(data)
            if self.path == "/v1/review":
                return self.answer(dict(quote, local=True, demo=False))
            return self.answer(compact(quote))
        except (json.JSONDecodeError, UnicodeError, RecursionError, binascii.Error):
            return self.answer({"error": "Проверьте кодировку и формат запроса"}, 400)
        except (BadZipFile, csv.Error, ParseError, KeyError, EOFError):
            return self.answer(
                {
                    "error": "Не удалось прочитать таблицу. Проверьте формат исходного файла"
                },
                422,
            )
        except (ValueError, TypeError) as e:
            return self.answer({"error": str(e)[:200]}, 422)
        except (
            OSError,
            ImportError,
            AttributeError,
            IndexError,
            ArithmeticError,
            RuntimeError,
        ):
            return self.answer(
                {"error": "Проверьте структуру данных и версию модулей чтения файлов"},
                422,
            )


def main():
    parser = argparse.ArgumentParser(description="Сверка прайса с заявкой")
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--order", type=Path)
    parser.add_argument("--port", type=int, default=8790)
    parser.add_argument("--serve", action="store_true")
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--html", type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.serve:
        if not 0 <= args.port <= 65535:
            parser.error("Проверьте порт")
        with ThreadingHTTPServer(("127.0.0.1", args.port), Local) as httpd:
            url = f"http://127.0.0.1:{httpd.server_port}/"
            print(
                f"Откройте {url} в браузере. Для остановки нажмите Ctrl+C.", flush=True
            )
            if args.open:
                import webbrowser

                webbrowser.open(url)
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                pass
        return
    if bool(args.catalog) != bool(args.order):
        parser.error("Укажите и прайс, и заявку")
    demo = not args.order
    try:
        paths = [p.resolve() for p in (args.html, args.json) if p]
        inputs = [p.resolve() for p in (args.catalog, args.order) if p]
        if len(set(paths)) != len(paths) or set(paths) & set(inputs):
            raise ValueError("Для результата укажите отдельный файл")
        if not args.force and any(p.exists() for p in paths):
            raise ValueError("Файл результата уже есть. Укажите другое имя или --force")
        rsp = demo_data() if demo else compare_files(args.catalog, args.order)
        result = compact(rsp)
        if args.html:
            args.html.write_text(render(rsp, demo=demo), encoding="utf-8")
        if args.json:
            args.json.write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        if not paths:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(
                "В расчёте",
                rsp["ready"],
                "На проверке",
                rsp["pending"],
                "Сумма",
                rsp["total"] / 100,
                "руб.",
            )
    except (ValueError, OSError, BadZipFile, csv.Error, KeyError, ParseError) as e:
        raise SystemExit("Не удалось выполнить сверку. " + str(e))


if __name__ == "__main__":
    main()
