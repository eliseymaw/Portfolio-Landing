import json
import sqlite3
import unittest

from feed import apply, database
from replay import ROOT, replay, snapshot


def sample(number):
    file = next((ROOT / "samples").glob(f"{number:02d}-*.json"))
    return json.loads(file.read_text(encoding="utf-8"))


class FeedTest(unittest.TestCase):
    def setUp(self):
        self.db = database()
        self.addCleanup(self.db.close)
        self.assertEqual(apply(self.db, sample(1)), ("applied", 3))

    def unchanged(self, data, reason):
        before, writes = snapshot(self.db), self.db.total_changes
        self.assertEqual(apply(self.db, data), (reason, 0))
        self.assertEqual(snapshot(self.db), before)
        self.assertEqual(self.db.total_changes, writes)

    def test_one_sku_three_markets_exact_minor_units(self):
        self.assertEqual(snapshot(self.db)[1], [
            ("DEMO", "BE", "LAMP-17", "EUR", 5200),
            ("DEMO", "CH", "LAMP-17", "CHF", 5400),
            ("DEMO", "FR", "LAMP-17", "EUR", 4990)])

    def test_partner_isolation(self):
        self.assertEqual(apply(self.db, dict(sample(1), partner="OTHER", revision=1)), ("applied", 3))
        self.assertEqual(apply(self.db, sample(2)), ("applied", 1))
        rows = self.db.execute("SELECT partner,minor FROM price WHERE market='FR' ORDER BY partner")
        self.assertEqual(rows.fetchall(), [("DEMO", 4490), ("OTHER", 4990)])

    def test_reordered_retry_is_identical(self):
        data = sample(1)
        data["offers"].reverse()
        self.unchanged(data, "replay")

    def test_stale_price_cannot_undo_promotion(self):
        apply(self.db, sample(2))
        self.unchanged(sample(3), "stale_revision")

    def test_empty_patch_cannot_clear_catalog(self):
        self.unchanged(sample(4), "empty_or_missing_offers")

    def test_duplicate_prices_in_one_file(self):
        self.unchanged(sample(5), "duplicate_market_sku")

    def test_mixed_currency_batch_rejects_all_rows_then_allows_correction(self):
        apply(self.db, sample(2))
        self.unchanged(sample(6), "market_currency_mismatch")
        self.assertEqual(apply(self.db, sample(8)), ("applied", 1))
        self.assertEqual([row[-1] for row in snapshot(self.db)[1]], [5200, 5100, 4490])

    def test_revision_collision_does_not_replace_original(self):
        apply(self.db, sample(2))
        self.unchanged(sample(7), "revision_conflict")
        self.unchanged(sample(2), "replay")

    def test_invalid_prices_preserve_state(self):
        for amount in (True, None, 49.90, "-1.00", "1.5", "1.005", "0.00", "1e2", "1,20"):
            with self.subTest(amount=amount):
                data = sample(2)
                data["offers"][0]["price"] = amount
                self.unchanged(data, "invalid_price")

    def test_bad_revision_or_schema_is_rejected(self):
        for revision in (None, True, 0, "101", 2**63):
            self.unchanged(dict(sample(2), revision=revision), "invalid_revision")
        self.unchanged({}, "invalid_envelope")
        self.unchanged(dict(sample(2), offers=[None]), "invalid_offer")

    def test_new_revision_can_advance_without_rewriting_same_price(self):
        before = snapshot(self.db)[1]
        self.assertEqual(apply(self.db, dict(sample(1), revision=101)), ("applied", 0))
        heads, prices = snapshot(self.db)
        self.assertEqual(prices, before)
        self.assertEqual(heads[0][1], 101)

    def test_storage_error_after_price_write_rolls_back_both_tables(self):
        before = snapshot(self.db)
        self.db.execute("""CREATE TEMP TRIGGER simulate_error BEFORE UPDATE ON head
                         BEGIN SELECT RAISE(ABORT, 'simulated failure'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "simulated failure"):
            apply(self.db, sample(2))
        self.assertEqual(snapshot(self.db), before)
        self.db.execute("DROP TRIGGER simulate_error")
        self.assertEqual(apply(self.db, sample(2)), ("applied", 1))

    def test_report_reproduces_recorded_trace(self):
        result = replay()
        self.assertEqual(result, json.loads((ROOT / "report.json").read_text(encoding="utf-8")))
        self.assertEqual(result["summary"], dict(source_files=8, attempts=9, applied=3, replays=1,
                                                rejected=5, price_writes=5, sqlite_writes=8,
                                                zero_write_attempts=6))
        self.assertEqual(result["final_prices"], {"BE": "EUR 52.00", "CH": "CHF 51.00", "FR": "EUR 44.90"})


if __name__ == "__main__":
    unittest.main()
