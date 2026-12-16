"""Replay all eight synthetic files plus one intentional retry, offline."""
from contextlib import closing
from pathlib import Path
import json
import sys

from feed import apply, database

ROOT = Path(__file__).resolve().parent


def snapshot(db):
    heads = db.execute("SELECT * FROM head ORDER BY partner").fetchall()
    prices = db.execute("SELECT * FROM price ORDER BY partner, market, sku").fetchall()
    return heads, prices


def display(prices):
    return {market: f"{currency} {minor // 100}.{minor % 100:02d}"
            for _, market, _, currency, minor in prices}


def replay():
    files = sorted((ROOT / "samples").glob("*.json"))
    attempts = [*files[:2], files[1], *files[2:]]
    log = []
    with closing(database()) as db:
        for path in attempts:
            before = snapshot(db)
            writes = db.total_changes
            status, changed = apply(db, json.loads(path.read_text(encoding="utf-8")))
            after = snapshot(db)
            if status != "applied" and (before != after or db.total_changes != writes):
                raise RuntimeError(f"Unexpected write for {path.name}")
            log.append(dict(file=path.name, result=status, price_writes=changed,
                            sqlite_writes=db.total_changes - writes,
                            revision=after[0][0][1], prices=display(after[1])))
    summary = dict(source_files=len(files), attempts=len(log),
                   applied=sum(d["result"] == "applied" for d in log),
                   replays=sum(d["result"] == "replay" for d in log),
                   rejected=sum(d["result"] not in ("applied", "replay") for d in log),
                   price_writes=sum(d["price_writes"] for d in log),
                   sqlite_writes=sum(d["sqlite_writes"] for d in log),
                   zero_write_attempts=sum(d["sqlite_writes"] == 0 for d in log))
    return dict(scope="Synthetic DEMO partner, SKU LAMP-17, in-memory SQLite",
                summary=summary, final_prices=log[-1]["prices"], attempts=log)


if __name__ == "__main__":
    result = json.dumps(replay(), indent=2) + "\n"
    if sys.argv[1:] == ["--save"]:
        (ROOT / "report.json").write_text(result, encoding="utf-8")
    print(result, end="")
