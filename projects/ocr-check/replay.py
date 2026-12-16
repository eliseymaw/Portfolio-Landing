"""Replay captured Windows OCR on 16 independent, synthetic one-item orders.

No external libraries or network access required. The recognizer ran on one
fixed-layout image. Rows are separate test inputs so duplicate detection never
hides an identification error. All items are sold individually and in stock.
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROW_HEIGHT, HEADER, WIDTH, SPLIT = 48, 62, 592, 245


def load_inputs():
    with (ROOT / "items.csv").open("r", encoding="utf-8", newline="") as src:
        catalog = {row["sku"]: row["name"] for row in csv.DictReader(src)}
    raw = json.loads((ROOT / "words.json").read_text(encoding="utf-8"))
    return catalog, raw


def extract(words, count):
    """Treat the image template as known. Do not repair OCR characters."""
    cells = [[[], []] for _ in range(count)]
    for word in words:
        x = word["x"] + word["width"] / 2
        y = word["y"] + word["height"] / 2
        row = int((y - HEADER) // ROW_HEIGHT)
        if 0 <= row < count:
            cells[row][int(x >= SPLIT)].append((x, word["text"]))
    for pair in cells:
        yield tuple(" ".join(text for _, text in sorted(cell)) for cell in pair)


def lookup(catalog, raw_code):
    code = (raw_code or "").strip().upper()
    return code if code in catalog else None


def checked(catalog, raw_code, raw_name):
    code = lookup(catalog, raw_code)
    if not code or not (raw_name or "").strip():
        return None
    return code if catalog[code].casefold() == raw_name.strip().casefold() else None


def score(rows, key):
    held = sum(r[key] is None for r in rows)
    correct = sum(r[key] == r["expected"] for r in rows)
    return dict(correct=correct, wrong=len(rows) - held - correct, review=held)


def experiment():
    catalog, raw = load_inputs()
    rows = []
    for i, (observed, name) in enumerate(extract(raw["words"], len(catalog))):
        # Both algorithms receive the full catalog, never the expected position.
        rows.append(dict(row=i + 1, raw_code=observed, raw_name=name,
                         code_only=lookup(catalog, observed),
                         with_name=checked(catalog, observed, name)))
    # Ground truth is used only for scoring and selecting counterexamples.
    for record, sku in zip(rows, catalog, strict=True):
        record["expected"] = sku
    collisions = [r for r in rows if r["code_only"] not in (None, r["expected"])]
    return dict(
        observations=len(rows), code_only=score(rows, "code_only"),
        with_name=score(rows, "with_name"),
        collision_rows=[r["row"] for r in collisions], rows=rows,
    )


if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2, ensure_ascii=False))
