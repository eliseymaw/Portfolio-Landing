import sqlite3
from unittest import TestCase

from reconciliar import base, compare, parse_eur, read, run, store_draft


class Check(TestCase):
    def setUp(self):
        self.m = read(base / "fixtures/movimentos.csv", "movimento")
        self.f = read(base / "fixtures/faturas.csv", "id")

    def test_examples(self):
        res = run()
        self.assertEqual(
            [x["state"] for x in res],
            [
                "proposed",
                "review",
                "missing",
                "review",
                "review",
                "review",
                "review",
                "proposed",
            ],
        )
        self.assertEqual([s["proposal"] for s in res if s["proposal"]], ["F01", "F07"])
        self.assertFalse(any(x["approved"] for x in res))
        self.assertEqual(sum(bool(x["draft"]) for x in res), 1)
        self.assertIn("43,20 €", res[2]["draft"])
        self.assertIn("06/11/2026", res[2]["draft"])

    def test_two_perfect_scores_on_one_invoice(self):
        res = run()
        for i in [3, 4]:
            self.assertEqual(res[i]["candidates"][0]["score"], 100)
            self.assertIsNone(res[i]["proposal"])
            self.assertIn("competing_movements", res[i]["flags"])

    def test_permutation(self):
        a = run()
        b = compare(self.m[::-1], self.f[::-1])
        self.assertEqual(a, b[::-1])

    def test_cent(self):
        m = self.m[0].copy()
        m["cents"] += 1
        only = compare([m], self.f)[0]
        self.assertEqual(only["candidates"][0]["delta_cents"], 1)
        self.assertEqual(only["flags"], ["amount_differs"])
        self.assertIsNone(only["proposal"])

    def test_date_window(self):
        for day in ["2026-10-31", "2026-12-17"]:
            m = dict(self.m[0], date=day)
            self.assertIn("date_review", compare([m], self.f)[0]["flags"])
        good = dict(self.m[0], date="2026-12-16")
        self.assertEqual(compare([good], self.f)[0]["proposal"], "F01")

    def test_ref(self):
        m = dict(self.m[0], ref="WRONG")
        self.assertEqual(compare([m], self.f)[0]["flags"], ["reference_differs"])
        self.assertIsNone(compare([dict(m, ref="")], self.f)[0]["proposal"])

    def test_tied(self):
        res = run()[1]
        self.assertEqual([x["score"] for x in res["candidates"]], [60, 60])
        self.assertIn("tie", res["flags"])
        self.assertIsNone(res["proposal"])

    def test_repeat(self):
        with self.assertRaises(ValueError):
            compare(self.m + [self.m[0]], self.f)
        with self.assertRaises(ValueError):
            compare(self.m, self.f + [self.f[0]])
        f = dict(self.f[0], id="extra")
        a = compare(self.m, self.f + [f])[0]
        self.assertIn("repeated_invoice", a["flags"])
        self.assertIsNone(a["proposal"])

    def test_same_id_diff_vendor(self):
        a = run()[6]
        self.assertEqual(a["flags"], ["payee_differs"])
        self.assertIsNone(a["proposal"])
        copy = dict(self.f[0], id="extr", payee="Other")
        self.assertEqual(compare(self.m, self.f + [copy])[0]["proposal"], "F01")

    def test_db(self):
        con = sqlite3.connect(":memory:")
        try:
            self.assertEqual(store_draft(con, run()), store_draft(con, run()))
            self.assertEqual(
                con.execute("SELECT COUNT(*) FROM reports").fetchone()[0], 1
            )
        finally:
            con.close()

    def test_decimal(self):
        self.assertEqual(parse_eur("84.50"), 8450)
        self.assertEqual(parse_eur("0,05"), 5)
        for s in ["1 000,00", "12,300", "0", "-20,50", "5e3", "1.200,50", ""]:
            with self.assertRaises(ValueError):
                parse_eur(s)
