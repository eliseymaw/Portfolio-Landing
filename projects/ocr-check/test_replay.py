"""Regression tests for the included capture. Run with python -m unittest -v."""

import unittest

from replay import checked, experiment, load_inputs, lookup


class OCRRegressionTests(unittest.TestCase):
    def test_isolated_collision(self):
        catalog = {"LP-O214": "Amber lamp", "LP-0214": "Blue lamp"}
        self.assertEqual(lookup(catalog, "LP-0214"), "LP-0214")
        self.assertIsNone(checked(catalog, "LP-0214", "Amber lamp"))
        self.assertEqual(checked(catalog, "LP-0214", "Blue lamp"), "LP-0214")

    def test_observed_collisions_are_discovered(self):
        data = experiment()
        self.assertEqual(data["collision_rows"], [1, 3])
        mismatches = [(r["expected"], r["code_only"]) for r in data["rows"]
                      if r["code_only"] and r["expected"] != r["code_only"]]
        self.assertEqual(mismatches, [("LP-O214", "LP-0214"), ("DR-I075", "DR-1075")])

    def test_full_capture(self):
        data = experiment()
        self.assertEqual(data["observations"], 16)
        self.assertEqual(data["code_only"], {"correct": 12, "wrong": 2, "review": 2})
        self.assertEqual(data["with_name"], {"correct": 12, "wrong": 0, "review": 4})

    def test_unknown_code_is_never_repaired(self):
        catalog, _ = load_inputs()
        self.assertIsNone(checked(catalog, "FT _ 7463", "Track mount"))
        self.assertIsNone(checked(catalog, "", "Track mount"))

    def test_missing_label_needs_review(self):
        catalog, _ = load_inputs()
        self.assertIsNone(checked(catalog, "DR-1075", ""))
        self.assertIsNone(checked(catalog, "DR-1075", "  "))
        self.assertIsNone(checked(catalog, "DR-1075", None))
        self.assertIsNone(checked(catalog, None, "Indoor driver"))

    def test_two_consistently_wrong_fields_cannot_be_caught(self):
        catalog, _ = load_inputs()
        self.assertEqual(checked(catalog, "DR-1075", "Indoor driver"), "DR-1075")
        self.assertNotEqual(checked(catalog, "DR-1075", "Indoor driver"), "DR-I075")


if __name__ == "__main__":
    unittest.main()
