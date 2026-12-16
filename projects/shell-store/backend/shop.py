"""One fictional product and one shared, in-memory demo cart. No payment provider."""
from datetime import datetime, timezone
from hashlib import sha256
import re
import sqlite3
from threading import Lock


COLORS = ("Jet", "Flame", "Cobalt")
SIZES = ("XS", "S", "M", "L", "XL")
STOCK = ((2, 5, 3, 4, 2), (0, 3, 4, 2, 1), (2, 4, 5, 3, 1))
DEFAULT_NAME = "Shell 07"
DEFAULT_SUMMARY = "A roomy outer layer with a high collar, a foldaway hood and two angled zip pockets."
MAX_STOCK = 9999
MAX_PRICE = 99999999
ORDER_ROUTE = re.compile(r"/api/orders/D-([0-9]{4,12})/(pay|cancel)")


class Problem(Exception):
    def __init__(self, code, message, status=409):
        self.code, self.message, self.status = code, message, status
        super().__init__(message)


def fields(body, *names):
    if type(body) is not dict or set(body) != set(names):
        raise Problem("invalid_input", "Use only the fields required for this demo action.", 400)


def integer(value, low=0, high=MAX_STOCK):
    if type(value) is not int or not low <= value <= high:
        raise Problem("invalid_input", f"Expected a whole number between {low} and {high}.", 400)
    return value


def cents(body):
    return integer(body["priceCents"], 1, MAX_PRICE)


def copy_field(body, key, limit):
    value = body[key].strip() if isinstance(body[key], str) else ""
    if not 1 <= len(value) <= limit or re.search(r"[\x00\ud800-\udfff]", value):
        raise Problem("invalid_input", f"Enter 1 to {limit} characters for {key}.", 400)
    return value


def variant(body):
    color, size = body["color"], body["size"]
    if color not in COLORS or size not in SIZES:
        raise Problem("unknown_variant", "Choose an available color and size.", 400)
    return color, size


class Shop:
    """A lock and a transaction keep each action and its response snapshot together."""

    def __init__(self):
        self.lock = Lock()
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE product(price INTEGER NOT NULL CHECK(price>0), version INTEGER NOT NULL,
                                 name TEXT NOT NULL, summary TEXT NOT NULL);
            CREATE TABLE inventory(
                color TEXT, size TEXT, stock INTEGER NOT NULL CHECK(stock>=0),
                PRIMARY KEY(color,size));
            CREATE TABLE cart(
                color TEXT, size TEXT, qty INTEGER NOT NULL CHECK(qty>0),
                priceCents INTEGER NOT NULL CHECK(priceCents>0),
                PRIMARY KEY(color,size), FOREIGN KEY(color,size) REFERENCES inventory);
            CREATE TABLE orders(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                requestHash TEXT NOT NULL UNIQUE, version INTEGER NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('pending','paid','cancelled')),
                totalCents INTEGER NOT NULL, createdAt TEXT NOT NULL);
            CREATE TABLE lines(
                oid INTEGER REFERENCES orders(id), color TEXT, size TEXT,
                qty INTEGER NOT NULL CHECK(qty>0), priceCents INTEGER NOT NULL,
                PRIMARY KEY(oid,color,size), FOREIGN KEY(color,size) REFERENCES inventory);
        """)
        with self.db:
            self.db.execute("INSERT INTO product VALUES(14900, -1, ?, ?)", (DEFAULT_NAME, DEFAULT_SUMMARY))
            self._reset()

    def close(self):
        with self.lock:
            self.db.close()

    def _reset(self):
        for table in ("cart", "lines", "orders", "inventory"):
            self.db.execute("DELETE FROM " + table)
        # Keep versions and order numbers advancing so old demo tabs cannot reuse them.
        self.db.execute("UPDATE product SET price=14900,version=version+1,name=?,summary=?",
                        (DEFAULT_NAME, DEFAULT_SUMMARY))
        self.db.executemany("INSERT INTO inventory VALUES(?,?,?)",
                            [(color, size, STOCK[i][j]) for i, color in enumerate(COLORS)
                             for j, size in enumerate(SIZES)])

    def _price(self):
        return self.db.execute("SELECT price FROM product").fetchone()[0]

    def _version(self):
        return self.db.execute("SELECT version FROM product").fetchone()[0]

    def _bump(self):
        self.db.execute("UPDATE product SET version=version+1")

    def _cart(self):
        price = self._price()
        rows = [dict(r) for r in self.db.execute("""
            SELECT c.color,c.size,c.qty,c.priceCents,i.stock
            FROM cart c JOIN inventory i USING(color,size) ORDER BY c.rowid
        """)]
        return dict(version=self._version(), items=rows, count=sum(r["qty"] for r in rows),
                    totalCents=sum(r["qty"] * r["priceCents"] for r in rows),
                    stale=any(r["priceCents"] != price for r in rows),
                    shortage=any(r["qty"] > r["stock"] for r in rows))

    def _state(self):
        price, name, summary = self.db.execute("SELECT price,name,summary FROM product").fetchone()
        product = dict(id="shell-07", name=name, summary=summary, description="Windbreaker",
                       priceCents=price, currency="EUR", colors=list(COLORS), sizes=list(SIZES),
                       variants=[dict(r) for r in self.db.execute("SELECT * FROM inventory ORDER BY rowid")])
        lines = {}
        for r in self.db.execute("SELECT * FROM lines ORDER BY rowid"):
            item = dict(r)
            lines.setdefault(item.pop("oid"), []).append(item)
        orders = [dict(id=f"D-{r['id']:04d}", status=r["status"], items=lines[r["id"]],
                       totalCents=r["totalCents"], createdAt=r["createdAt"])
                  for r in self.db.execute("SELECT * FROM orders ORDER BY id DESC")]
        return dict(product=product, cart=self._cart(), orders=orders)

    def error(self, problem):
        with self.lock:
            return self._error(problem)

    def _error(self, problem):
        return problem.status, dict(ok=False, error=dict(code=problem.code, message=problem.message),
                                    state=self._state())

    def request(self, method, path, body=None):
        with self.lock:
            try:
                with self.db:
                    self.db.execute("BEGIN IMMEDIATE")
                    order_id, replayed = None, False
                    if method == "POST":
                        order_id, replayed = self._post(path, body)
                    elif method != "GET" or path != "/api/state":
                        raise Problem("not_found", "Unknown demo route.", 404)
                    state = self._state()
                    response = dict(ok=True, state=state)
                    if order_id is not None:
                        key = f"D-{order_id:04d}"
                        response.update(order=next(o for o in state["orders"] if o["id"] == key),
                                        replayed=replayed)
                return 200, response
            except Problem as exc:
                return self._error(exc)

    def _post(self, path, body):
        if path == "/api/cart":
            self._set_line(body)
        elif path == "/api/cart/refresh":
            fields(body, "priceCents")
            self._check_price(cents(body))
            if self.db.execute("UPDATE cart SET priceCents=? WHERE priceCents<>?",
                               (self._price(), self._price())).rowcount:
                self._bump()
        elif path == "/api/checkout":
            return self._checkout(body)
        elif match := ORDER_ROUTE.fullmatch(path):
            fields(body)
            return self._transition(int(match[1]), "paid" if match[2] == "pay" else "cancelled")
        elif path == "/api/admin/product":
            fields(body, "priceCents")
            self.db.execute("UPDATE product SET price=?", (cents(body),))
        elif path == "/api/admin/copy":
            fields(body, "name", "summary")
            self.db.execute("UPDATE product SET name=?,summary=?",
                            (copy_field(body, "name", 24), copy_field(body, "summary", 200)))
        elif path == "/api/admin/stock":
            fields(body, "color", "size", "stock")
            self.db.execute("UPDATE inventory SET stock=? WHERE color=? AND size=?",
                            (integer(body["stock"]), *variant(body)))
        elif path == "/api/reset":
            fields(body)
            self._reset()
        else:
            raise Problem("not_found", "Unknown demo route.", 404)
        return None, False

    def _check_price(self, price):
        if price != self._price():
            raise Problem("price_changed", "The price changed. Review the current price to continue.")

    def _set_line(self, body):
        fields(body, "color", "size", "qty", "priceCents")
        key, qty, quoted = variant(body), integer(body["qty"]), cents(body)
        if qty == 0:
            changed = self.db.execute("DELETE FROM cart WHERE color=? AND size=?", key).rowcount
        else:
            self._check_price(quoted)
            if self._cart()["stale"]:
                raise Problem("price_changed", "Review the updated cart price before editing quantities.")
            stock = self.db.execute("SELECT stock FROM inventory WHERE color=? AND size=?", key).fetchone()[0]
            if qty > stock:
                raise Problem("out_of_stock", "The requested quantity is unavailable.")
            changed = self.db.execute("""
                INSERT INTO cart VALUES(?,?,?,?)
                ON CONFLICT(color,size) DO UPDATE SET qty=excluded.qty WHERE cart.qty<>excluded.qty
            """, (*key, qty, quoted)).rowcount
        if changed:
            self._bump()

    def _checkout(self, body):
        fields(body, "requestId", "cartVersion", "expectedTotalCents")
        request_id = body["requestId"]
        if type(request_id) is not str or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", request_id):
            raise Problem("invalid_input", "Supply a fresh demo request ID.", 400)
        request_hash = sha256(request_id.encode("ascii")).hexdigest()
        version = integer(body["cartVersion"], 0, 2**53 - 1)
        total = integer(body["expectedTotalCents"], 0, 2**53 - 1)
        # Check retries before looking at the current, potentially different cart.
        previous = self.db.execute("SELECT * FROM orders WHERE requestHash=?", (request_hash,)).fetchone()
        if previous:
            if (previous["version"], previous["totalCents"]) != (version, total):
                raise Problem("request_conflict", "This request ID belongs to another checkout.")
            return previous["id"], True

        cart = self._cart()
        if version != cart["version"]:
            raise Problem("cart_changed", "The cart changed. Review it and try again.")
        if not cart["items"]:
            raise Problem("empty_cart", "Add an item before checking out.")
        if cart["stale"] or total != cart["totalCents"]:
            raise Problem("price_changed", "Review and confirm the current total.")
        if cart["shortage"]:
            raise Problem("out_of_stock", "Stock changed. Reduce or remove unavailable items.")

        now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        oid = self.db.execute("""
            INSERT INTO orders(requestHash,version,status,totalCents,createdAt)
            VALUES(?,?,'pending',?,?)
        """, (request_hash, version, total, now)).lastrowid
        for line in cart["items"]:
            key, qty = (line["color"], line["size"]), line["qty"]
            if self.db.execute("""
                UPDATE inventory SET stock=stock-? WHERE color=? AND size=? AND stock>=?
            """, (qty, *key, qty)).rowcount != 1:
                raise Problem("out_of_stock", "Stock changed. Review the cart.")
            self.db.execute("INSERT INTO lines VALUES(?,?,?,?,?)", (oid, *key, qty, line["priceCents"]))
        self.db.execute("DELETE FROM cart")
        self._bump()
        return oid, False

    def _transition(self, oid, target):
        order = self.db.execute("SELECT status FROM orders WHERE id=?", (oid,)).fetchone()
        if not order:
            raise Problem("order_not_found", "Unknown demo order.", 404)
        if order["status"] == target:
            return oid, True
        if order["status"] != "pending":
            raise Problem("order_closed", "Only pending demo orders can change status.")
        if target == "cancelled":
            for line in self.db.execute("SELECT * FROM lines WHERE oid=?", (oid,)):
                self.db.execute("UPDATE inventory SET stock=stock+? WHERE color=? AND size=?",
                                (line["qty"], line["color"], line["size"]))
        self.db.execute("UPDATE orders SET status=? WHERE id=?", (target, oid))
        return oid, False
