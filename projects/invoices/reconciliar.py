"""Local deterministic candidate review, using outgoing EUR payments in positive units."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

base = Path(__file__).resolve().parent


def key(value):
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def parse_eur(value):
    value = value.strip()
    if not re.fullmatch(r"[0-9]{1,10}(?:[.,][0-9]{1,2})?", value):
        raise ValueError(
            "Esperado um valor positivo em euros, sem separador de milhares."
        )
    cents = int(Decimal(value.replace(",", ".")) * 100)
    if cents <= 0:
        raise ValueError("Valor nulo ou negativo.")
    return cents


def euro(cents):
    return f"{cents // 100},{cents % 100:02d} €"


def read(path, kind):
    result = []
    ids = set()
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, delimiter=";", strict=True)
        for row in rows:
            if None in row or not all(
                isinstance(row.get(f), str)
                for f in (kind, "dia", "fornecedor", "valor", "ref_fatura")
            ):
                raise ValueError("Colunas em falta ou a mais.")
            ref = row["ref_fatura"].strip()
            who = row["fornecedor"].strip()
            pk = row[kind].strip()
            if key(pk) in ids or not pk or not who or (kind == "id" and not ref):
                raise ValueError(
                    "Identificador em falta ou repetido, ou dados incompletos."
                )
            ids.add(key(pk))
            result.append(
                {
                    "id": pk,
                    "date": date.fromisoformat(row["dia"]).isoformat(),
                    "payee": who,
                    "ref": ref,
                    "cents": parse_eur(row["valor"]),
                }
            )
    if not result:
        raise ValueError("Sem linhas para analisar.")
    return result


def features(m, f):
    ref = bool(m["ref"]) and key(m["ref"]) == key(f["ref"])
    name = key(m["payee"]) == key(f["payee"])
    value = m["cents"] == f["cents"]
    lag = (date.fromisoformat(m["date"]) - date.fromisoformat(f["date"])).days
    window = 0 <= lag <= 45
    score = 40 * ref + 30 * value + 20 * name + 10 * window
    return {
        "invoice_id": f["id"],
        "ref": f["ref"],
        "score": score,
        "ref_equal": ref,
        "payee_equal": name,
        "amount_equal": value,
        "delta_cents": m["cents"] - f["cents"],
        "days": lag,
        "in_window": window,
    }


def compare(movements, invoices):
    # A reference may be reused by different suppliers. Never merge by reference alone.
    if any(
        len({key(r["id"]) for r in rows}) != len(rows) for rows in (movements, invoices)
    ):
        raise ValueError("Identificador repetido.")
    byref = defaultdict(set)
    bypair = defaultdict(set)
    invoice_keys = Counter()
    for i, f in enumerate(invoices):
        pair = key(f["payee"]), f["cents"]
        bypair[pair].add(i)
        byref[key(f["ref"])].add(i)
        invoice_keys[key(f["payee"]), key(f["ref"])] += 1
    out = []
    claim = Counter()
    for m in movements:
        ids = bypair.get((key(m["payee"]), m["cents"]), set())
        if m["ref"]:
            ids = ids | byref.get(key(m["ref"]), set())
        choices = sorted(
            (features(m, invoices[i]) for i in ids),
            key=lambda c: (-c["score"], c["invoice_id"]),
        )
        if choices:
            for c in choices:
                if c["payee_equal"] and (c["ref_equal"] or not m["ref"]):
                    claim[c["invoice_id"]] += 1
        out.append({"movement": m, "candidates": choices})
    for row in out:
        m = row["movement"]
        options = row["candidates"]
        draft = None
        flags = []
        chosen = None
        if not options:
            state = "missing"
            flags = ["no_candidate"]
            when = date.fromisoformat(m["date"]).strftime("%d/%m/%Y")
            draft = f"Bom dia! Pode enviar-nos, por favor, a fatura do pagamento de {euro(m['cents'])} a {m['payee']} em {when}? Obrigado."
        else:
            c = options[0]
            best = [x for x in options if x["score"] == c["score"]]
            if len(best) > 1:
                flags.append("tie")
            if not m["ref"]:
                flags.append("reference_absent")
            elif not c["ref_equal"]:
                flags.append("reference_differs")
            if not c["payee_equal"]:
                flags.append("payee_differs")
            if not c["amount_equal"]:
                flags.append("amount_differs")
            if not c["in_window"]:
                flags.append("date_review")
            if invoice_keys[key(m["payee"]), key(m["ref"])] > 1:
                flags.append("repeated_invoice")
            if claim[c["invoice_id"]] > 1:
                flags.append("competing_movements")
            state = "review" if flags else "proposed"
            if state == "proposed":
                chosen = c["invoice_id"]
        row.update(
            state=state, proposal=chosen, flags=flags, draft=draft, approved=False
        )
    return out


def store_draft(db, rows):
    """Save an idempotent audit snapshot. No bank, ledger or mail connections."""
    serialized = json.dumps(
        rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    with db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS reports(batch TEXT PRIMARY KEY, payload TEXT NOT NULL)"
        )
        db.execute(
            "INSERT OR IGNORE INTO reports(batch,payload) VALUES(?,?)",
            (digest, serialized),
        )
    return digest


def run(mov=None, inv=None):
    return compare(
        read(mov or base / "fixtures/movimentos.csv", "movimento"),
        read(inv or base / "fixtures/faturas.csv", "id"),
    )


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--movimentos", type=Path)
    args.add_argument("--faturas", type=Path)
    args.add_argument("--db", type=Path, help="Optional local SQLite audit database")
    opt = args.parse_args()
    if bool(opt.movimentos) != bool(opt.faturas):
        args.error("Indique os dois ficheiros CSV.")
    result = run(opt.movimentos, opt.faturas)
    if opt.db:
        db = sqlite3.connect(opt.db)
        try:
            store_draft(db, result)
        finally:
            db.close()
    print(json.dumps(result, ensure_ascii=False, indent=2))
