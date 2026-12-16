"""Reproduce the two quote checks with the included synthetic price list."""
from itertools import product
from pathlib import Path
import unittest

from engine import json_rows, read_catalog, reconcile


class QuoteReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = read_catalog(Path(__file__).parent / "fixtures" / "catalog.csv")

    def quote(self, *rows):
        return reconcile(self.catalog, json_rows(list(rows), "order"))

    def test_duplicates_by_code_by_title_or_both(self):
        """A third copy must not re-enter the quote under another identifier."""
        cases = 0
        control = {"sku": "DR-150", "qty": 1, "unit": "шт"}
        for size in range(2, 7):
            for fields in product(("code", "title", "both"), repeat=size):
                requested = [
                    {
                        "sku": "FR-600" if kind != "title" else "",
                        "name": "Рамка накладная 600х600" if kind != "code" else "",
                        "qty": (4, "4,0", "4.00")[i % 3],
                        "unit": ("шт", "ШТ.", "штук")[i % 3],
                    }
                    for i, kind in enumerate(fields)
                ]
                with self.subTest(fields=fields):
                    result = self.quote(*requested, control)
                    self.assertEqual((result["ready"], result["total"]), (1, 178000))
                    self.assertEqual(result["pending"], size)
                    for line in result["lines"][:-1]:
                        self.assertIn("duplicate", line["issues"])
                        self.assertIsNone(line["total"])
                    self.assertNotIn("duplicate", result["lines"][-1]["issues"])
                cases += 1
        self.assertEqual(cases, 1089)

    def test_different_amounts_are_not_duplicates(self):
        for qty in (1, 5, 21):
            with self.subTest(qty=qty):
                result = self.quote(
                    {"sku": "FR-600", "qty": 4, "unit": "шт"},
                    {"name": "Рамка накладная 600×600", "qty": qty, "unit": "шт"},
                )
                self.assertEqual(result["total"], (4 + qty) * 49000)
                self.assertEqual(result["pending"], 0)

    def test_pack_size_needs_confirmation(self):
        unconfirmed = self.quote({"sku": "KL-005", "qty": 50, "unit": "шт"})
        self.assertEqual(unconfirmed["total"], 0)
        self.assertIn("unit", unconfirmed["lines"][0]["issues"])

        # Only the buyer or supplier can confirm a pack size of ten.
        confirmed = self.quote({"sku": "KL-005", "qty": 5, "unit": "уп"})
        self.assertEqual((confirmed["ready"], confirmed["total"]), (1, 425000))

        too_many = self.quote({"sku": "KL-005", "qty": 50, "unit": "уп"})
        self.assertIn("stock", too_many["lines"][0]["issues"])
        self.assertEqual(too_many["total"], 0)


if __name__ == "__main__":
    unittest.main()
