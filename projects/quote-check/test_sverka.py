import csv
import unittest
from itertools import permutations
from email.message import EmailMessage
from io import BytesIO
from pathlib import Path
from unittest import TestCase

from engine import Catalog, cents, json_rows, read_catalog, reconcile, table

fixtures = Path(__file__).parent / "fixtures"


class Matching(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat = read_catalog(fixtures / "catalog.csv")
        cls.input = list(table((fixtures / "order.csv").read_bytes(), ".csv", "order"))

    def check_request(self, *rows):
        return reconcile(self.cat, list(json_rows(list(rows), "order")))

    def test_control(self):
        r = reconcile(self.cat, self.input)
        self.assertEqual((r["ready"], r["pending"], r["total"]), (4, 4, 8400000))
        self.assertEqual(sum(row["total"] or 0 for row in r["lines"]), r["total"])
        self.assertEqual(
            [x["selected"] for x in r["lines"]],
            ["LP-6040", "FR-600", None, "DR-150", None, None, "SL-072", None],
        )
        self.assertTrue(all(i["total"] is None for i in r["lines"] if i["issues"]))

    def test_options(self):
        r = reconcile(self.cat, self.input)["lines"][2]
        self.assertEqual(r["issues"], ["ambiguous"])
        self.assertEqual({p["sku"] for p in r["options"]}, {"TN-24-30", "TN-24-40"})
        self.assertEqual(cents(self.cat.by_code["TN-24-40"]["price"], r["qty"]), 957000)

    def test_missing(self):
        r = self.check_request(
            {"sku": "X000", "name": "Рамка накладная 600×600", "unit": "шт", "qty": "2"}
        )
        self.assertIn("unknown_sku", r["lines"][0]["issues"])
        self.assertEqual(r["total"], 0)

    def test_different_name_with_right_code(self):
        r = self.check_request(
            {
                "sku": "LP-6040",
                "name": "Панель LED 600×600 40 Вт 3000 К",
                "qty": 4,
                "unit": "шт",
            }
        )
        self.assertEqual(r["lines"][0]["issues"], ["conflict"])
        self.assertEqual(r["total"], 0)

    def test_discrete_units(self):
        r = self.check_request({"sku": "LP-6040", "qty": "0,5", "unit": "шт"})
        self.assertIn("qty", r["lines"][0]["issues"])
        self.assertEqual(r["total"], 0)

    def test_electrical_units_not_interchangeable(self):
        for small, big in [
            ("10 мОм", "10 МОм"), ("10mΩ", "10MΩ"), ("2 мВт", "2 МВт"),
            ("10mV", "10MV"), ("5 мА", "5 МА"), ("1mPa", "1MPa"),
            ("5 мГц", "5 МГц"), ("1.5 mW", "1.5 MW"), ("12 pW", "12 PW"),
            ("100 Mb/s", "100 MB/s"), ("8 Гб/с", "8 ГБ/с"),
        ]:
            row = {"sku": "R10", "unit": "шт", "price": "250.00", "stock": 5}
            catalog = Catalog(json_rows([dict(row, name="Модуль " + small)], "catalog"))
            for sku in ("R10", ""):
                with self.subTest(small=small, big=big, sku=sku):
                    request = {"sku": sku, "name": "Модуль " + big, "unit": "шт", "qty": 2}
                    answer = reconcile(catalog, json_rows([request], "order"))
                    self.assertEqual((answer["ready"],answer["pending"],answer["total"]), (0,1,0))
                    if sku:
                        self.assertIn("conflict", answer["lines"][0]["issues"])
                    request["name"] = "МОДУЛЬ " + small
                    good = reconcile(catalog, json_rows([request], "order"))
                    self.assertEqual((good["ready"],good["total"]), (1,50000))

    def test_catalog_distinguishes_electrical_units_by_name(self):
        row = {"unit": "шт", "price": "250.00", "stock": 5}
        catalog = Catalog(json_rows([
            dict(row, sku="A", name="Резистор 10 мОм"),
            dict(row, sku="B", name="Резистор 10 МОм"),
        ], "catalog"))
        queries = [
            {"name": "РЕЗИСТОР 10 мОм", "unit": "шт", "qty": 2},
            {"name": "Резистор 10 МОм", "unit": "шт", "qty": 2},
        ]
        result = reconcile(catalog, json_rows(queries, "order"))
        self.assertEqual([r["selected"] for r in result["lines"]], ["A","B"])

    def test_wrong_unit_is_not_stock(self):
        r = self.check_request({"sku": "KL-005", "qty": "50", "unit": "шт"})
        self.assertEqual(r["lines"][0]["issues"], ["unit"])
        self.assertEqual(r["total"], 0)

    def test_aggregate_stock(self):
        r = self.check_request(
            *[{"sku": "PR-200", "qty": n, "unit": "шт"} for n in (7, 6)]
        )
        self.assertTrue(all(x["issues"] == ["combined"] for x in r["lines"]))
        self.assertEqual(r["total"], 0)

    def test_duplicates_quantity_format(self):
        r = self.check_request(
            {"sku": "PR-200", "qty": "2", "unit": "шт"},
            {
                "sku": "pr-200",
                "qty": "2,00",
                "unit": "штуки",
                "name": "Профиль врезной 2 м",
            },
        )
        self.assertTrue(all("duplicate" in x["issues"] for x in r["lines"]))
        self.assertEqual(r["total"], 0)

    def test_duplicates_across_keys(self):
        r = self.check_request(
            {"sku": "FR-600", "qty": "4", "unit": "шт"},
            {"name": "Рамка накладная 600х600", "qty": 4, "unit": "шт"},
        )
        self.assertTrue(all("duplicate" in x["issues"] for x in r["lines"]))
        self.assertEqual(r["total"], 0)

    def test_duplicates_with_three_or_more_lines(self):
        sku = {"sku": "FR-600", "qty": "4", "unit": "шт"}
        title = {"name": "Рамка накладная 600х600", "qty": "4,00", "unit": "штуки"}
        for pattern in ("sst", "tts", "stst", "sstts"):
            for keys in sorted(set(permutations(pattern))):
                with self.subTest(keys=keys):
                    r = self.check_request(*(sku if k == "s" else title for k in keys))
                    self.assertEqual((r["ready"], r["pending"], r["total"]), (0, len(keys), 0))
                    self.assertTrue(all(x["issues"].count("duplicate") == 1 for x in r["lines"]))
                    self.assertTrue(all(x["total"] is None for x in r["lines"]))

    def test_quantity_and_units_distinguish_repetitions(self):
        sku = {"sku": "FR-600", "qty": 4, "unit": "шт"}
        item = {"name": "Рамка накладная 600х600", "qty": 4, "unit": "шт"}
        r = self.check_request(sku, sku, item, dict(item, qty=5), dict(item, unit="уп"))
        self.assertEqual((r["ready"], r["pending"], r["total"]), (1, 4, 245000))
        self.assertEqual(r["lines"][3]["issues"], [])
        self.assertEqual(r["lines"][4]["issues"], ["unit"])

    def test_multiple_candidates_are_not_evidence_of_a_duplicate(self):
        r = self.check_request(
            {"sku": "TN-24-40", "qty": "30", "unit": "м"},
            {"name": "Лента COB 24 В 10 Вт/м", "qty": 30, "unit": "м"},
        )
        self.assertEqual((r["ready"], r["pending"], r["total"]), (1, 1, 957000))
        self.assertEqual(r["lines"][0]["issues"], [])
        self.assertIn("ambiguous", r["lines"][1]["issues"])

    def test_mapping_boundary(self):
        r = self.check_request(
            {"name": "Рамка накладная 600 x 600", "qty": 55, "unit": "ШТ."}
        )
        self.assertEqual(r["lines"][0]["selected"], "FR-600")
        self.assertEqual(r["total"], 2695000)

    def test_numeric_convention_in_a_quantity_field(self):
        for value, normalized in (("1,000", "1"), ("1.000", "1"), ("1 000", "1000"), ("1000", "1000")):
            with self.subTest(value=value):
                result = self.check_request({"sku": "FR-600", "qty": value, "unit": "шт"})
                self.assertEqual(result["lines"][0]["qty"], normalized)
                self.assertEqual(result["total"], 49000 if normalized == "1" else 0)

    def test_quantity_differs_after_repeated_lines_are_excluded(self):
        a = {"sku": "FR-600", "qty": 25, "unit": "шт"}
        b = {"name": "Рамка накладная 600х600", "qty": "25,00", "unit": "шт"}
        # A separate, non-duplicate row must get the same treatment regardless
        # of how the two unconfirmed lines were originally identified.
        for pair in ((a, a), (a, b), (b, a), (b, b)):
            with self.subTest(pair=pair):
                r = self.check_request(*pair, dict(a, qty=15))
                self.assertEqual([x["issues"] for x in r["lines"]], [["duplicate"], ["duplicate"], []])
                self.assertEqual((r["ready"], r["total"]), (1, 735000))

    def test_rounding(self):
        self.assertEqual(cents(105, "0.5"), 53)
        r = self.check_request({"sku": "TN-24-30", "qty": "0,001", "unit": "м"})
        self.assertEqual(r["total"], 32)

    def test_bad_number(self):
        for v in (
            "1-3",
            "1.0001",
            "0",
            "-1",
            "1 5",
            "10м",
            "NaN",
            "INF",
            "2e3",
            "1,200.20",
            "",
            None,
            10**18,
        ):
            r = self.check_request({"sku": "TN-24-30", "qty": v, "unit": "м"})
            self.assertIn("qty", r["lines"][0]["issues"], v)
            self.assertEqual(r["total"], 0)

    def test_cyrillic_sku_manual(self):
        r = self.check_request(
            {"sku": "LР-6040", "qty": 1, "unit": "шт"}
        )  # second character Cyrillic
        self.assertIn("unknown_sku", r["lines"][0]["issues"])

    def test_partial_text_not_auto(self):
        r = self.check_request(
            {"name": "Светильник накладной 12 Вт 4500 К", "unit": "шт", "qty": "1"}
        )
        self.assertEqual(r["total"], 0)
        self.assertTrue(r["lines"][0]["options"])

    def test_duplicate_catalog(self):
        p = {
            "sku": "01",
            "name": "Доска",
            "unit": "шт",
            "stock": "10",
            "price": "55,95",
        }
        with self.assertRaises(ValueError):
            Catalog(json_rows([p, p], "catalog"))

    def test_catalog_numbers(self):
        p = {
            "sku": "0007",
            "name": "Провод",
            "unit": "м",
            "stock": "10",
            "price": "1 089,01",
        }
        c = Catalog(json_rows([p], "catalog"))
        self.assertEqual(c.by_code["0007"]["price"], 108901)
        for k, v in [
            ("sku", 7),
            ("price", "1.454"),
            ("stock", "-20"),
            ("unit", ""),
            ("name", ""),
        ]:
            with self.assertRaises(ValueError):
                Catalog(json_rows([dict(p, **{k: v})], "catalog"))

    def test_idempotence_and_price_change(self):
        first = reconcile(self.cat, self.input)
        self.assertEqual(reconcile(self.cat, self.input), first)
        changed = (fixtures / "catalog.csv").read_bytes().replace(b"2340", b"2341")
        second = reconcile(Catalog(table(changed, ".csv", "catalog")), self.input)
        self.assertNotEqual(first["price_id"], second["price_id"])
        self.assertNotEqual(first["request_id"], second["request_id"])
        self.assertEqual(second["total"] - first["total"], 2400)

    def test_catalog_ambiguous_names(self):
        p = {"sku": "004", "name": "Провод", "unit": "м", "stock": "10", "price": "20"}
        cat = Catalog(json_rows([p, dict(p, sku="009", price="21")], "catalog"))
        out = reconcile(
            cat, json_rows([{"name": "Провод", "unit": "м", "qty": "3"}], "order")
        )
        self.assertEqual(out["total"], 0)
        self.assertIn("ambiguous", out["lines"][0]["issues"])

    def test_empty_or_wrong(self):
        for content in [
            b"",
            b"qty;sku\n3;LP-6040",
            b"sku;qty;unit\n",
            b"sku;qty;quantity;unit\n1;2;3;m",
            b"sku;qty;unit\n1;5;xx;16",
        ]:
            with self.assertRaises(ValueError):
                list(table(content, ".csv", "order"))

    def test_windows_tsv_and_csv(self):
        z = "Код\tЕд. изм.\tКол-во\nDR-150\tшт.\t1\n"
        for enc in ["cp1251", "utf-8-sig", "utf-8"]:
            for sep in ("\t", ";", ","):
                self.assertEqual(
                    reconcile(
                        self.cat,
                        table(z.replace("\t", sep).encode(enc), ".csv", "order"),
                    )["total"],
                    178000,
                )

    def test_incoming_eml(self):
        msg = EmailMessage()
        msg["Subject"] = "Заявка на освещение"
        msg.set_content("Данные только во вложении")
        msg.add_attachment(
            (fixtures / "order.csv").read_bytes(),
            maintype="text",
            subtype="csv",
            filename="Заказ.csv",
        )
        x = reconcile(self.cat, table(msg.as_bytes(), ".eml", "order"))
        self.assertEqual(x, reconcile(self.cat, self.input))
        msg.add_attachment(
            b"1;2;3", maintype="text", subtype="csv", filename="order2.csv"
        )
        with self.assertRaises(ValueError):
            list(table(msg.as_bytes(), ".eml", "order"))

    def test_xlsx(self):
        from openpyxl import Workbook

        def file(data):
            b = BytesIO()
            w = Workbook()
            for r in data:
                w.active.append(r)
            w.save(b)
            w.close()
            return b.getvalue()

        data = list(
            csv.reader(
                (fixtures / "order.csv").read_text(encoding="utf-8").splitlines(),
                delimiter=";",
            )
        )
        self.assertEqual(list(table(file(data), ".xlsx", "order")), self.input)
        for invalid in [123, "=SUM(1,1)"]:
            data[1][0] = invalid
            with self.assertRaises(ValueError):
                list(table(file(data), ".xlsx", "order"))

    def test_empty_identifiers(self):
        r = self.check_request({"unit": "шт", "qty": 1})
        self.assertEqual(r["lines"][0]["issues"], ["missing"])

    def test_browser_precision_guard(self):
        cat = Catalog(
            json_rows(
                [
                    {
                        "sku": "1",
                        "name": "Панель",
                        "unit": "шт",
                        "stock": 9000000,
                        "price": 1000000000,
                    }
                ],
                "catalog",
            )
        )
        with self.assertRaises(ValueError):
            reconcile(
                cat, json_rows([{"sku": "1", "unit": "шт", "qty": 8000000}], "order")
            )

    def test_mixed_unit_choice(self):
        cat = Catalog(
            json_rows(
                [
                    {
                        "sku": "1",
                        "name": "Клемма",
                        "unit": "шт",
                        "stock": 150,
                        "price": 80,
                    },
                    {
                        "sku": "2",
                        "name": "Клемма",
                        "unit": "уп",
                        "stock": 10,
                        "price": 800,
                    },
                ],
                "catalog",
            )
        )
        r = reconcile(
            cat, json_rows([{"name": "Клемма", "unit": "уп", "qty": 11}], "order")
        )
        self.assertIn("stock", r["lines"][0]["issues"])
        self.assertEqual(r["total"], 0)


if __name__ == "__main__":
    unittest.main()
