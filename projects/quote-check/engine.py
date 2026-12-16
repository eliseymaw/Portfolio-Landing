"""Deterministic, local quote preparation. No network or external models."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from email import policy
from email.parser import BytesParser
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

MAX_BYTES = 12 * 1024 * 1024
MAX_ROWS = 100_000
MAX_ORDER = 2_000
MAX_CELLS = 1_000_000
FIELDS = {
    "sku": ("артикул", "код", "код товара", "sku", "артикул товара"),
    "name": ("наименование", "товар", "номенклатура", "название", "name", "позиция"),
    "unit": (
        "ед",
        "ед изм",
        "единица",
        "единица измерения",
        "единица изм",
        "unit",
        "ед измерения",
    ),
    "qty": ("количество", "кол-во", "кол во", "qty", "quantity", "кол"),
    "price": (
        "цена",
        "цена руб",
        "цена ₽",
        "цена за единицу",
        "цена за ед",
        "price",
        "цена руб/ед",
    ),
    "stock": (
        "остаток",
        "на складе",
        "остаток на складе",
        "доступно",
        "stock",
        "в наличии",
    ),
}
UNITS = {
    a: v
    for v, aliases in {
        "шт": ("шт", "штук", "штуки", "штука", "pcs", "pc"),
        "уп": ("уп", "упак", "упаковка", "упаковки", "упаковок", "pack"),
        "м": ("м", "пог м", "м пог", "метр", "метров", "метра", "m"),
        "кг": ("кг", "kg", "килограмм"),
        "л": ("л", "литр", "литров", "l"),
        "м²": ("м2", "м²", "кв м"),
        "м³": ("м³", "м3", "куб м"),
        "компл": ("компл", "комплект"),
        "пара": ("пара", "пар", "пары"),
        "рул": ("рул", "рулон", "рулонов"),
        "кор": ("кор", "коробка", "коробок"),
    }.items()
    for a in aliases
}


def clean(x):
    return " ".join(
        unicodedata.normalize("NFC", str(x if x is not None else "")).split()
    )


def field_key(x):
    return clean(
        clean(x)
        .casefold()
        .replace(".", " ")
        .replace(",", " ")
        .replace("(", " ")
        .replace(")", " ")
    )


def unit(x):
    return UNITS.get(field_key(x), "")


def code(x):
    return clean(x).upper().replace("‑", "-").replace("–", "-").replace("−", "-")


# Preserve case in electrical and data-rate symbols, even next to numbers.
# Lowercasing the entire string would equate mW with MW and Mb with MB.
SYMBOL = re.compile(
    r"(?<![^\W\d_])(?:"
    r"[mpqyrzмпирз](?:Ω|ohm|W|Wh|V|VA|A|Ah|Hz|J|F|H|Pa|N|S|C|T|Wb|VAr|m|g|l|K|s|"
    r"Ом|Вт|Втч|В|ВА|А|Ач|Гц|Дж|Ф|Гн|Па|Н|См|Кл|Тл|Вб|вар|м|г|л|К|с)"
    r"|(?:[kmgtpezy]i?|[кмгтпэзи]и?)[bб]"
    r")(?![^\W\d_])",
    re.IGNORECASE,
)


def label(x):
    s = clean(x)
    parts = []
    start = 0
    for symbol in SYMBOL.finditer(s):
        parts.extend((s[start:symbol.start()].casefold(), symbol.group()))
        start = symbol.end()
    parts.append(s[start:].casefold())
    v = "".join(parts).replace("ё", "е")
    return re.sub(r"(?<=\d)\s*[хx×]\s*(?=\d)", "×", v)


def words(x):
    return set(re.findall(r"\d+(?:[.,]\d+)?|[^\W\d_]+", label(x)))


def amount(x, scale=3, zero=False, mx=10**8):
    s = clean(x)
    if not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?: [0-9]{3})+)(?:[.,][0-9]+)?", s):
        raise ValueError("Некорректное число")
    try:
        n = Decimal(s.replace(" ", "").replace(",", "."))
        if (
            n > mx
            or n < 0
            or (not zero and n == 0)
            or n != n.quantize(Decimal(1).scaleb(-scale))
        ):
            raise ValueError("Проверьте точность или диапазон числа")
        return n
    except InvalidOperation as e:
        raise ValueError("Проверьте число") from e


def decstr(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def cents(price, qty):
    return int(
        (Decimal(price) * Decimal(qty)).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    )


def check_total_limits(rows):
    # Leave enough precision for preview totals in a browser and for CSV export.
    maximum = sum(
        max((cents(p["price"], r["qty"]) for p in r["options"]), default=0)
        for r in rows
        if r["qty"]
    )
    if maximum > 99_999_999_999_999:
        raise ValueError(
            "Возможная сумма выходит за пределы пилота. Разделите заявку на части"
        )


def row_iter(data, ext):
    if len(data) > MAX_BYTES:
        raise ValueError("Размер файла превышает 12 МБ")
    if ext == ".eml":
        mail = BytesParser(policy=policy.default).parsebytes(data)
        files = [
            (Path(a.get_filename() or "").suffix.lower(), a)
            for a in mail.iter_attachments()
        ]
        files = [(e, a) for e, a in files if e in (".csv", ".tsv", ".xlsx")]
        if len(files) != 1:
            raise ValueError("Ожидается ровно одно табличное вложение")
        e, part = files[0]
        yield from row_iter(part.get_payload(decode=True) or b"", e)
        return
    if ext in (".csv", ".tsv"):
        try:
            src = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            src = data.decode("cp1251")
        first = next((x for x in src.splitlines() if x.strip()), "")
        sep = max([";", "\t", ","], key=first.count)
        yield from csv.reader(StringIO(src, newline=""), delimiter=sep, strict=True)
    elif ext == ".xlsx":
        import openpyxl

        with ZipFile(BytesIO(data)) as book:
            if (
                len(book.infolist()) > 800
                or sum(i.file_size for i in book.infolist()) > 80 * 1024 * 1024
            ):
                raise ValueError("Слишком большая книга")
            if any(
                "vbaproject" in i.lower() or "externallinks/" in i.lower()
                for i in book.namelist()
            ):
                raise ValueError("Сохраните таблицу без макросов и внешних связей")
        wb = openpyxl.load_workbook(
            BytesIO(data), read_only=True, data_only=False, keep_links=False
        )
        try:
            sheets = [s for s in wb.worksheets if s.sheet_state == "visible"]
            if len(sheets) != 1:
                raise ValueError("Оставьте в книге один видимый лист со значениями")
            sh = sheets[0]
            if (
                (sh.max_column or 0) > 100
                or (sh.max_row or 0) > MAX_ROWS + 1
                or (sh.max_row or 1) * (sh.max_column or 1) > MAX_CELLS
            ):
                raise ValueError("Уберите лишние строки или столбцы")
            for cells in sh.iter_rows():
                if any(c.data_type in ("f", "e") for c in cells):
                    raise ValueError(
                        "В книге есть формула или ошибка. Нужна выгрузка со значениями"
                    )
                yield [c.value for c in cells]
        finally:
            wb.close()
    else:
        raise ValueError("Нужны CSV, TSV, XLSX или EML с одной таблицей")


def table(data, ext, kind):
    columns = None
    header = {a: k for k, aliases in FIELDS.items() for a in aliases}
    seen = 0
    for i, raw in enumerate(row_iter(data, ext.lower()), 1):
        if len(raw) > 100 or any(len(str(x)) > 1200 for x in raw):
            raise ValueError(f"Строка {i} слишком длинная")
        if not any(clean(x) for x in raw):
            continue
        if columns is None:
            columns = {}
            for j, text in enumerate(raw):
                k = header.get(field_key(text))
                if k is None:
                    continue
                if k in columns:
                    raise ValueError("Неоднозначный столбец " + k)
                columns[k] = j
            required = (
                ["unit", "qty"]
                if kind == "order"
                else ["sku", "name", "unit", "stock", "price"]
            )
            if any(k not in columns for k in required) or not (
                {"sku", "name"} & columns.keys()
            ):
                raise ValueError("Проверьте заголовки таблицы. Сверьтесь с шаблоном")
            width = len(raw)
            continue
        if len(raw) > width and any(clean(x) for x in raw[width:]):
            raise ValueError(f"Строка {i} шире заголовка. Проверьте разделители")
        seen += 1
        if seen > (MAX_ORDER if kind == "order" else MAX_ROWS):
            raise ValueError("Слишком много строк")
        if (
            "sku" in columns
            and columns["sku"] < len(raw)
            and isinstance(raw[columns["sku"]], (int, float))
        ):
            raise ValueError(
                f"Строка {i}. Для сохранения ведущих нулей нужен текстовый артикул"
            )
        row = {k: clean(raw[j]) if j < len(raw) else "" for k, j in columns.items()}
        yield dict({"sku": "", "name": ""}, **row, line=i)
    if not seen:
        raise ValueError("В таблице нет данных")


def json_rows(rows, kind):
    if (
        not isinstance(rows, list)
        or not rows
        or len(rows) > (MAX_ORDER if kind == "order" else MAX_ROWS)
    ):
        raise ValueError("Нужен непустой массив строк допустимой длины")
    fields = (
        ["sku", "name", "unit", "qty"]
        if kind == "order"
        else ["sku", "name", "unit", "price", "stock"]
    )
    for i, rec in enumerate(rows, 1):
        if not isinstance(rec, dict):
            raise TypeError("Ожидается объект со значениями полей")
        row = {}
        for key in fields:
            cell = rec.get(key, "")
            if cell is None:
                cell = ""
            if (
                isinstance(cell, bool)
                or not isinstance(cell, (str, int, float, Decimal))
                or len(str(cell)) > 1200
            ):
                raise ValueError("Недопустимый формат поля " + key)
            if key in ["name", "sku", "unit"] and not isinstance(cell, str):
                raise ValueError("Текстовое поле " + key + " ожидает строку")
            row[key] = clean(cell)
        row["line"] = i
        yield row


class Catalog:
    def __init__(self, rows):
        self.by_code = {}
        self.by_name = defaultdict(list)
        self.index = defaultdict(list)
        self.tokens = {}
        self.products = []
        for r in rows:
            key = code(r["sku"])
            u = unit(r["unit"])
            try:
                price = int(amount(r["price"], 2, mx=10**9) * 100)
                avail = amount(r["stock"], zero=True)
                if u in ("шт", "уп", "компл", "пара", "рул", "кор") and avail % 1:
                    raise ValueError("Дробный остаток в штуках")
            except ValueError as exc:
                raise ValueError(f"Прайс, строка {r['line']}. {exc}") from exc
            if not key or key in self.by_code or not u or not clean(r["name"]):
                raise ValueError(
                    f"Прайс, строка {r['line']}. Нужны уникальный артикул, название и понятная единица"
                )
            item = {
                "sku": key,
                "name": clean(r["name"]),
                "unit": u,
                "price": price,
                "stock": decstr(avail),
                "source": r["line"],
            }
            self.by_code[key] = item
            self.by_name[label(item["name"])].append(item)
            self.tokens[key] = words(item["name"])
            for word in self.tokens[key]:
                self.index[word].append(key)
            self.products.append(item)
        if not self.by_code:
            raise ValueError("Пустой прайс")
        self.digest = hashlib.sha256(
            json.dumps(self.products, ensure_ascii=False, sort_keys=True).encode()
        ).hexdigest()

    def suggest(self, name):
        tokens = words(name)
        if not tokens:
            return []
        useful = [
            t for t in tokens if self.index.get(t) and (len(t) > 1 or t.isdigit())
        ]
        pools = sorted(useful, key=lambda t: (len(self.index[t]), t))[:4]
        keys = set()
        for t in pools:
            if len(self.index[t]) <= 2500:
                keys.update(self.index[t])
        scores = []
        for k in keys:
            hits = self.tokens[k] & tokens
            if not any(s.isalpha() and len(s) >= 2 for s in hits):
                continue
            ratio = 2 * len(hits) / (len(self.tokens[k]) + len(tokens))
            if ratio >= 0.58:
                scores.append((-ratio, k))
        return [self.by_code[k] for _, k in sorted(scores)[:4]]

    def propose(self, r):
        key = code(r.get("sku", ""))
        name = label(r.get("name", ""))
        matches = self.by_name.get(name, [])
        exact = self.by_code.get(key)
        if key and not exact:
            return "unknown_sku", matches[:4] or self.suggest(name)
        if exact:
            if name and label(exact["name"]) != name:
                return "conflict", [exact] + [
                    p for p in (matches or self.suggest(name)) if p != exact
                ][:3]
            return "sku", [exact]
        if not name:
            return "missing", []
        if len(matches) == 1:
            return "name", matches
        if matches:
            return "ambiguous", matches[:4]
        options = self.suggest(name)
        return (
            "ambiguous" if len(options) > 1 else "approx" if options else "unknown"
        ), options


ISSUES = {
    "unknown_sku": "Артикула нет в прайсе",
    "conflict": "Артикул и описание расходятся",
    "missing": "Нет артикула и названия",
    "ambiguous": "Несколько вариантов",
    "approx": "Похожее название",
    "unknown": "Нет совпадения",
    "unit": "Разные единицы",
    "qty": "Проверьте количество",
    "stock": "Недостаточно на складе",
    "duplicate": "Повтор строки",
    "unit_unknown": "Единица не распознана",
    "combined": "Суммарно больше остатка",
}
DISCRETE = ("шт", "уп", "компл", "пара", "рул", "кор")


def reconcile(cat, orders):
    result = []
    orders = list(orders)
    if not orders:
        raise ValueError("Пустая заявка")
    if len(orders) > MAX_ORDER:
        raise ValueError("Слишком много строк в заявке")
    if len({r["line"] for r in orders}) != len(orders):
        raise ValueError("Повтор идентификатора строки")

    def identity(o):
        try:
            normalized_quantity = decstr(amount(o["qty"]))
        except ValueError:
            normalized_quantity = clean(o["qty"])
        return (
            ("sku", code(o["sku"])) if code(o["sku"]) else ("name", label(o["name"])),
            unit(o["unit"]),
            normalized_quantity,
        )

    identities = Counter(identity(o) for o in orders)
    def product_key(row):
        # A match remains evidence of a possible duplicate even if another
        # check has excluded its line from the draft. Suggestions never count.
        if row["method"] in ("name", "sku") and row["qty"] and row["unit"]:
            return (row["options"][0]["sku"], row["unit"], row["qty"])
        return None

    for o in orders:
        method, options = cat.propose(o)
        u = unit(o["unit"])
        problems = [] if method in ("sku", "name") else [method]
        try:
            q = amount(o["qty"], mx=10**7)
            if u in DISCRETE and q % 1:
                raise ValueError()
        except ValueError:
            q = None
            problems.append("qty")
        if not u:
            problems.append("unit_unknown")
        if options and u and not any(p["unit"] == u for p in options):
            problems.append("unit")
        comparable = [p for p in options if u and p["unit"] == u]
        if comparable and q and not any(Decimal(p["stock"]) >= q for p in comparable):
            problems.append("stock")
        if identities[identity(o)] > 1:
            problems.append("duplicate")
        row = {
            "line": o["line"],
            "request": {k: o[k] for k in ("sku", "name", "unit", "qty")},
            "qty": decstr(q) if q else None,
            "unit": u,
            "method": method,
            "issues": problems,
            "options": options,
            "selected": None,
            "total": None,
        }
        result.append(row)
    check_total_limits(result)
    seen_items = Counter(k for r in result if (k := product_key(r)) is not None)
    totals = defaultdict(Decimal)
    for r in result:
        if seen_items[product_key(r)] > 1 and "duplicate" not in r["issues"]:
            r["issues"].append("duplicate")
        if not r["issues"]:
            p = r["options"][0]
            totals[p["sku"]] += Decimal(r["qty"])
            r.update(selected=p["sku"], total=cents(p["price"], r["qty"]))
    for r in result:
        k = r["selected"]
        if k and totals[k] > Decimal(cat.by_code[k]["stock"]):
            r["issues"].append("combined")
            r.update(selected=None, total=None)
        r["reasons"] = [ISSUES[x] for x in r["issues"]]
    digest = hashlib.sha256(
        (cat.digest + json.dumps(orders, ensure_ascii=False, sort_keys=True)).encode()
    ).hexdigest()
    return {
        "schema": 1,
        "request_id": digest,
        "price_id": cat.digest,
        "catalog_size": len(cat.products),
        "currency": "RUB",
        "lines": result,
        "ready": sum(r["selected"] is not None for r in result),
        "pending": sum(r["selected"] is None for r in result),
        "total": sum(r["total"] or 0 for r in result),
        "status": "draft",
    }


def read_catalog(path):
    path = Path(path)
    return Catalog(table(path.read_bytes(), path.suffix, "catalog"))


def process(catalog, order):
    path = Path(order)
    return reconcile(
        read_catalog(catalog), table(path.read_bytes(), path.suffix, "order")
    )


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 3:
        raise SystemExit("python engine.py catalog.xlsx order.eml")
    try:
        print(json.dumps(process(*sys.argv[1:]), ensure_ascii=False, indent=2))
    except (ValueError, OSError, BadZipFile, csv.Error) as err:
        raise SystemExit(str(err))
