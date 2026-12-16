"""Reproducible in-memory matching benchmark. Prints JSON and writes no files."""
import gc
import json
import platform
import time

from engine import Catalog, json_rows, reconcile


def benchmark():
    products = [
        dict(sku=f"SW-{k:06}", name=f"Светильник накладной LED модель {k:06} 14 Вт",
             unit="шт", stock=50, price="1240,55")
        for k in range(50_000)
    ]
    order, expected = [], []
    for i in range(1_000):
        item = products[(17 * i) % len(products)]
        row = dict(sku=item["sku"], name=item["name"], unit=item["unit"], qty=5)
        case = i % 10
        if case == 0:
            row["sku"] = ""
        elif case == 1:
            row["qty"] = 52
        elif case == 2:
            row["unit"] = "уп"
        elif case == 3:
            row["sku"] = "OLD" + row["sku"]
        order.append(row)
        expected.append(None if case in (1, 2, 3) else item["sku"])

    index_s, results_s = [], []
    for _ in range(3):
        start = time.perf_counter()
        catalog = Catalog(json_rows(products, "catalog"))
        indexed = time.perf_counter()
        result = reconcile(catalog, json_rows(order, "order"))
        done = time.perf_counter()
        index_s.append(round(indexed - start, 4))
        results_s.append(round(done - indexed, 4))
        if (result["ready"], result["pending"], result["total"]) != (700, 300, 700 * 5 * 124055):
            raise AssertionError("Unexpected line counts or amount")
        if [row["selected"] for row in result["lines"]] != expected:
            raise AssertionError("Unexpected product assignment")
        del catalog
        gc.collect()
    return dict(python=platform.python_version(), os=platform.system(), catalog=len(products),
                rows=len(order), index_s=index_s, results_s=results_s, ready=result["ready"],
                pending=result["pending"], total_kopeks=result["total"], errors=0,
                scope="Синтетические данные в памяти. 600 строк по коду, 100 по названию, "
                      "100 сверх остатка, 100 с другими единицами, 100 с устаревшим кодом.")


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2, ensure_ascii=False))
