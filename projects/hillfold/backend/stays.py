"""In-memory reservation demo. All amounts are illustrative whole INR."""
from dataclasses import dataclass
from datetime import date, timedelta
from hashlib import sha256
import json
import re
import sqlite3
from threading import Lock


TODAY = date(2026, 12, 16)
LAST_DEPARTURE = date(2027, 12, 31)
MAX_NIGHTS = 30
# One room per request. Nightly rate, fictional tax per night, one booking fee, rooms.
HOTELS = {"pine": (4200, 380, 240, 1), "cedar": (4700, 420, 260, 2)}
DATE_KEYS = {"arrival", "departure"}
TARGET = {"confirm": "confirmed", "reject": "rejected", "cancel": "cancelled"}


class Problem(Exception):
    def __init__(self, code, message, status=409):
        self.code, self.message, self.status = code, message, status
        super().__init__(message)


def invalid():
    return Problem("invalid_input", "Check the fields for this demo action.", 400)


def digest(*values):
    return sha256(json.dumps(values, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


@dataclass(frozen=True)
class Stay:
    arrival: date
    departure: date

    @classmethod
    def parse(cls, values):
        try:
            a, d = values["arrival"], values["departure"]
            start, end = date.fromisoformat(a), date.fromisoformat(d)
            if (start.isoformat() != a or end.isoformat() != d or start < TODAY or
                    end > LAST_DEPARTURE or not 1 <= (end - start).days <= MAX_NIGHTS):
                raise ValueError
            return cls(start, end)
        except (ValueError, KeyError, TypeError):
            raise Problem("invalid_dates", "Choose 1 to 30 nights between Dec 16, 2026 and Dec 31, 2027.", 400) from None

    @property
    def nights(self):
        return (self.departure - self.arrival).days

    @property
    def bounds(self):
        return self.arrival.isoformat(), self.departure.isoformat()

    def dates(self):
        return {"arrival": self.bounds[0], "departure": self.bounds[1], "nights": self.nights}

    def occupied_nights(self):
        for day in range(self.nights):
            yield (self.arrival + timedelta(days=day)).isoformat()


DEFAULT = Stay(date(2027, 1, 18), date(2027, 1, 20))


@dataclass(frozen=True)
class Price:
    rate: int
    tax_per_night: int
    fee: int

    @classmethod
    def read(cls, row):
        return cls(row["rate"], row["tax_per_night"], row["fee"])

    def for_stay(self, stay):
        subtotal = self.rate * stay.nights
        tax = self.tax_per_night * stay.nights
        return dict(rate=self.rate, taxPerNight=self.tax_per_night, fee=self.fee,
                    subtotal=subtotal, tax=tax, total=subtotal + tax + self.fee)


class Reservations:
    """An action and the snapshot returned with it share the same transaction."""

    def __init__(self):
        self.lock = Lock()
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE hotels (
                id TEXT PRIMARY KEY, rate INTEGER NOT NULL CHECK(rate>0),
                tax_per_night INTEGER NOT NULL, fee INTEGER NOT NULL,
                capacity INTEGER NOT NULL CHECK(capacity>0), revision INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT NOT NULL UNIQUE,
                fingerprint TEXT NOT NULL, hotel TEXT NOT NULL REFERENCES hotels(id),
                arrival TEXT NOT NULL, departure TEXT NOT NULL CHECK(departure>arrival),
                rate INTEGER NOT NULL, tax_per_night INTEGER NOT NULL, fee INTEGER NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('pending','confirmed','rejected','cancelled'))
            );
            CREATE TABLE occupancy (
                hotel TEXT NOT NULL REFERENCES hotels(id), room INTEGER NOT NULL,
                night TEXT NOT NULL, request INTEGER NOT NULL REFERENCES requests(id) ON DELETE CASCADE,
                PRIMARY KEY(hotel,room,night)
            ) WITHOUT ROWID;
            CREATE INDEX by_request ON occupancy(request);
        """)
        with self.db:
            self.db.executemany("INSERT INTO hotels(id,rate,tax_per_night,fee,capacity) VALUES(?,?,?,?,?)",
                                [(key, *row) for key, row in HOTELS.items()])

    def close(self):
        with self.lock:
            self.db.close()

    def _hotel(self, key):
        if type(key) is not str or key not in HOTELS:
            raise Problem("unknown_hotel", "Choose a hotel from the demo catalogue.", 400)
        return self.db.execute("SELECT * FROM hotels WHERE id=?", (key,)).fetchone()

    def _offer(self, hotel, stay):
        # The same room must be available every night. Checkout day is excluded.
        key = hotel["id"]
        occupied = {r[0] for r in self.db.execute(
            "SELECT DISTINCT room FROM occupancy WHERE hotel=? AND night>=? AND night<?",
            (key, *stay.bounds))}
        free = [num for num in range(1, hotel["capacity"] + 1) if num not in occupied]
        price = Price.read(hotel).for_stay(stay)
        quote = digest(key, *stay.bounds, hotel["revision"], *price.values())
        return dict(hotelId=key, **price, capacity=hotel["capacity"], available=len(free), quoteId=quote), free

    @staticmethod
    def _receipt(row):
        stay = Stay.parse(row)
        return dict(id=f"R-{row['id']:04d}", hotelId=row["hotel"], **stay.dates(),
                    **Price.read(row).for_stay(stay), status=row["status"])

    def _state(self, stay):
        offers = [self._offer(self._hotel(key), stay)[0] for key in HOTELS]
        requests = [self._receipt(row) for row in self.db.execute("SELECT * FROM requests ORDER BY id DESC")]
        return dict(today=TODAY.isoformat(), **stay.dates(), currency="INR", offers=offers, requests=requests)

    def _error(self, problem, stay):
        return problem.status, dict(ok=False, error=dict(code=problem.code, message=problem.message),
                                    state=self._state(stay))

    def error(self, problem):
        with self.lock:
            return self._error(problem, DEFAULT)

    def handle(self, method, path, body):
        stay = DEFAULT
        with self.lock:
            try:
                if type(body) is not dict:
                    raise invalid()
                if DATE_KEYS.intersection(body) or path == "/api/requests":
                    stay = Stay.parse(body)
                values = {k: v for k, v in body.items() if k not in DATE_KEYS}
                with self.db:
                    self.db.execute("BEGIN IMMEDIATE")
                    request_id, replayed = None, False
                    if method == "GET" and path == "/api/state":
                        if values:
                            raise invalid()
                    elif method == "POST" and path == "/api/requests":
                        request_id, replayed = self._reserve(stay, values)
                    elif method == "POST" and path == "/api/admin/rate":
                        self._rate(values)
                    elif method == "POST" and path == "/api/admin/decision":
                        request_id, replayed = self._decide(values)
                    elif method == "POST" and path == "/api/reset":
                        if values:
                            raise invalid()
                        self.db.execute("DELETE FROM requests")
                        for key, (rate, _, _, _) in HOTELS.items():
                            self.db.execute("UPDATE hotels SET rate=?,revision=revision+1 WHERE id=?", (rate, key))
                    else:
                        raise Problem("not_found", "Unknown demo route.", 404)
                    result = dict(ok=True, state=self._state(stay))
                    if request_id is not None:
                        code = f"R-{request_id:04d}"
                        result.update(request=next(r for r in result["state"]["requests"] if r["id"] == code),
                                      replayed=replayed)
                return 200, result
            except Problem as exc:
                return self._error(exc, stay)
            except sqlite3.IntegrityError:
                return self._error(Problem("storage_error", "Nothing was saved. Check availability again.", 500), stay)

    def _rate(self, data):
        if set(data) != {"hotelId", "rate"}:
            raise invalid()
        key, rate = self._hotel(data["hotelId"])["id"], data["rate"]
        if type(rate) is not int or not 1 <= rate <= 9999999:
            raise Problem("invalid_input", "Enter a whole nightly rate between 1 and 9999999 INR.", 400)
        self.db.execute("UPDATE hotels SET rate=?,revision=revision+1 WHERE id=? AND rate<>?", (rate, key, rate))

    def _reserve(self, stay, data):
        if set(data) - {"consent"} != {"hotelId", "quoteId", "expectedTotal", "requestId"}:
            raise invalid()
        if data.get("consent") is not True:
            raise Problem("consent_required", "Confirm the total before requesting a room.")
        if (type(data["requestId"]) is not str or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", data["requestId"])
                or type(data["quoteId"]) is not str or type(data["expectedTotal"]) is not int):
            raise invalid()
        hotel = self._hotel(data["hotelId"])
        token = digest(data["requestId"])
        fingerprint = digest(hotel["id"], *stay.bounds, data["quoteId"], data["expectedTotal"])
        old = self.db.execute("SELECT id,fingerprint FROM requests WHERE token=?", (token,)).fetchone()
        if old:
            if old["fingerprint"] != fingerprint:
                raise Problem("request_conflict", "This request ID was used for a different stay or price.")
            return old["id"], True

        offer, free = self._offer(hotel, stay)
        if data["quoteId"] != offer["quoteId"] or data["expectedTotal"] != offer["total"]:
            raise Problem("price_changed", "The quote changed. Review the new total and confirm again.")
        if not free:
            raise Problem("sold_out", "No room is available for every night of this stay.")
        rid = self.db.execute("""
            INSERT INTO requests(token,fingerprint,hotel,arrival,departure,rate,tax_per_night,fee,status)
            VALUES(?,?,?,?,?,?,?,?,'pending')
        """, (token, fingerprint, hotel["id"], *stay.bounds, offer["rate"], offer["taxPerNight"],
              offer["fee"])).lastrowid
        self.db.executemany("INSERT INTO occupancy VALUES(?,?,?,?)",
                            [(hotel["id"], free[0], night, rid) for night in stay.occupied_nights()])
        return rid, False

    def _decide(self, data):
        if (set(data) != {"id", "action"} or type(data["id"]) is not str
                or not re.fullmatch(r"R-[0-9]{4,12}", data["id"])
                or type(data["action"]) is not str or data["action"] not in TARGET):
            raise invalid()
        rid, target = int(data["id"][2:]), TARGET[data["action"]]
        row = self.db.execute("SELECT status FROM requests WHERE id=?", (rid,)).fetchone()
        if not row:
            raise Problem("request_not_found", "Unknown request code.", 404)
        status = row["status"]
        if status == target:
            return rid, True
        if status != "pending" and not (status == "confirmed" and target == "cancelled"):
            raise Problem("request_closed", "This request cannot move to the requested status.")
        if target in {"cancelled", "rejected"}:
            self.db.execute("DELETE FROM occupancy WHERE request=?", (rid,))
        self.db.execute("UPDATE requests SET status=? WHERE id=?", (target, rid))
        return rid, False
