"""Synthetic price patches. One strictly increasing revision stream per partner."""
from hashlib import sha256
import json
import re
import sqlite3

CURRENCY = {"FR": "EUR", "BE": "EUR", "CH": "CHF"}
ID = re.compile(r"[A-Z0-9][A-Z0-9_-]{0,39}")
PRICE = re.compile(r"(?:0|[1-9][0-9]{0,8})\.[0-9]{2}")


def database(path=":memory:"):
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS head(
            partner TEXT PRIMARY KEY, revision INTEGER NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS price(
            partner TEXT, market TEXT, sku TEXT, currency TEXT NOT NULL,
            minor INTEGER NOT NULL CHECK(minor > 0),
            PRIMARY KEY(partner, market, sku)) WITHOUT ROWID;
    """)
    return db


def normalize(data):
    if not isinstance(data, dict) or set(data) != {"partner", "revision", "offers"}:
        raise ValueError("invalid_envelope")
    partner, rev, offers = data["partner"], data["revision"], data["offers"]
    if not isinstance(partner, str) or not ID.fullmatch(partner):
        raise ValueError("invalid_partner")
    if type(rev) is not int or not 1 <= rev < 2**63:
        raise ValueError("invalid_revision")
    if not isinstance(offers, list) or not offers:
        raise ValueError("empty_or_missing_offers")

    rows = {}
    for offer in offers:
        if not isinstance(offer, dict) or set(offer) != {"market", "sku", "currency", "price"}:
            raise ValueError("invalid_offer")
        market, sku = offer["market"], offer["sku"]
        amount, currency = offer["price"], offer["currency"]
        if not isinstance(market, str) or market not in CURRENCY or CURRENCY[market] != currency:
            raise ValueError("market_currency_mismatch")
        if not isinstance(sku, str) or not ID.fullmatch(sku):
            raise ValueError("invalid_sku")
        if not isinstance(amount, str) or not PRICE.fullmatch(amount) or amount == "0.00":
            raise ValueError("invalid_price")
        if (market, sku) in rows:
            raise ValueError("duplicate_market_sku")
        rows[market, sku] = (partner, market, sku, currency, int(amount.replace(".", "")))
    return partner, rev, sorted(rows.values())


def apply(db, data):
    """Return a decision and the number of inserted or changed price rows."""
    try:
        partner, rev, rows = normalize(data)
    except ValueError as exc:
        return str(exc), 0
    digest = sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()
    with db:
        db.execute("BEGIN IMMEDIATE")
        head = db.execute("SELECT revision, digest FROM head WHERE partner=?", (partner,)).fetchone()
        if head and rev < head[0]:
            return "stale_revision", 0
        if head and rev == head[0]:
            return ("replay" if digest == head[1] else "revision_conflict"), 0

        changed = db.executemany("""
            INSERT INTO price VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(partner, market, sku) DO UPDATE SET
                currency=excluded.currency, minor=excluded.minor
            WHERE currency <> excluded.currency OR minor <> excluded.minor
        """, rows).rowcount
        db.execute("""
            INSERT INTO head VALUES (?, ?, ?)
            ON CONFLICT(partner) DO UPDATE SET revision=excluded.revision, digest=excluded.digest
        """, (partner, rev, digest))
    return "applied", changed
