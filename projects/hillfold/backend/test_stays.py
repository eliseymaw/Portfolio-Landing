"""Fictional reservations, isolated database and a temporary loopback HTTP server."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
import json
from pathlib import Path
import tempfile
from threading import Thread
import unittest

from server import DemoServer
from stays import Reservations


def dates(a=18, d=20):
    return dict(arrival=f"2027-01-{a:02d}", departure=f"2027-01-{d:02d}")


def offer(state, hotel="pine"):
    return next(row for row in state["offers"] if row["hotelId"] == hotel)


def booking(state, key="try-1", hotel="pine"):
    row = offer(state, hotel)
    return dict(hotelId=hotel, arrival=state["arrival"], departure=state["departure"],
                quoteId=row["quoteId"], expectedTotal=row["total"], consent=True, requestId=key)


class DomainTest(unittest.TestCase):
    def setUp(self):
        self.app = Reservations()
        self.addCleanup(self.app.close)

    def state(self, period=None):
        status, response = self.app.handle("GET", "/api/state", period or {})
        self.assertEqual(status, 200, response)
        return response["state"]

    def post(self, path, body, error=None):
        status, response = self.app.handle("POST", "/api/" + path, body)
        self.assertIn("state", response)
        if error is None:
            self.assertEqual(status, 200, response)
            self.assertTrue(response["ok"])
        else:
            self.assertGreaterEqual(status, 400)
            self.assertFalse(response["ok"])
            self.assertEqual(response["error"]["code"], error)
        return response

    def decide(self, action, code="R-0001", error=None):
        return self.post("admin/decision", dict(id=code, action=action), error)

    def reserve(self, key="try-1", hotel="pine", period=None):
        return self.post("requests", booking(self.state(period), key, hotel))

    def test_initial_breakdown(self):
        s = self.state()
        self.assertEqual((s["today"], s["nights"], s["currency"]), ("2026-12-16", 2, "INR"))
        self.assertEqual(s["requests"], [])
        self.assertEqual([o["hotelId"] for o in s["offers"]], ["pine", "cedar"])
        self.assertEqual([(o["subtotal"], o["tax"], o["fee"], o["total"], o["available"])
                          for o in s["offers"]], [(8400, 760, 240, 9400, 1), (9400, 840, 260, 10500, 2)])

    def test_each_night_has_tax_and_fee_is_charged_once(self):
        for period, nights in [(dates(1, 2), 1), (dates(1, 31), 30),
                               (dict(arrival="2026-12-30", departure="2027-01-03"), 4),
                               (dict(arrival="2026-12-16", departure="2026-12-17"), 1),
                               (dict(arrival="2027-12-30", departure="2027-12-31"), 1)]:
            s = self.state(period)
            self.assertEqual(s["nights"], nights)
            self.assertEqual(offer(s)["total"], nights * (4200 + 380) + 240)
            self.assertEqual(offer(s, "cedar")["total"], nights * (4700 + 420) + 260)

    def test_invalid_ranges_return_default_state(self):
        for data in [dates(18, 18), dates(20, 18), {"arrival": "2027-01-18"},
                     dict(arrival="2026-12-15", departure="2026-12-16"),
                     dict(arrival="2027-12-31", departure="2028-01-01"),
                     dict(arrival="2027-02-29", departure="2027-03-02"),
                     dict(arrival="2027-01-01", departure="2027-02-01"),
                     dict(arrival="20270118", departure="2027-01-20")]:
            status, failed = self.app.handle("GET", "/api/state", data)
            self.assertEqual((status, failed["error"]["code"]), (400, "invalid_dates"))
            self.assertEqual(failed["state"], self.state())

    def test_stale_price_returns_fresh_quote_and_requires_explicit_consent(self):
        old = booking(self.state())
        self.post("admin/rate", dict(hotelId="pine", rate=4500))
        result = self.post("requests", old, "price_changed")
        updated = result["state"]
        self.assertEqual(offer(updated)["total"], 10000)
        self.assertEqual(offer(updated)["available"], 1)
        self.assertEqual(updated["requests"], [])
        self.assertNotEqual(old["quoteId"], offer(updated)["quoteId"])
        fresh = booking(updated)
        self.post("requests", {k: v for k, v in fresh.items() if k != "consent"}, "consent_required")
        for flag in [False, 1, None, "true"]:
            self.post("requests", {**fresh, "consent": flag}, "consent_required")
        self.assertEqual(self.state(), updated)
        created = self.post("requests", fresh)
        self.assertEqual(created["request"]["total"], 10000)
        self.assertFalse(created["replayed"])

    def test_quote_bound_to_hotel_dates_and_total(self):
        body = booking(self.state())
        for data in [dict(hotelId="cedar", expectedTotal=10500), dates(16, 18), dict(expectedTotal=1)]:
            self.post("requests", {**body, **data}, "price_changed")
        self.assertEqual(self.state()["requests"], [])

    def test_price_returning_to_prior_amount_still_requires_new_quote(self):
        old = self.state()
        self.post("admin/rate", {"hotelId": "pine", "rate": 4200})
        self.assertEqual(self.state(), old)
        self.post("admin/rate", {"hotelId": "pine", "rate": 4300})
        self.post("admin/rate", {"hotelId": "pine", "rate": 4200})
        self.post("requests", booking(old), "price_changed")
        self.assertEqual(offer(old, "cedar"), offer(self.state(), "cedar"))

    def test_request_pins_price_before_manager_confirmation(self):
        old = self.reserve()
        self.post("admin/rate", dict(hotelId="pine", rate=4500))
        confirmed = self.decide("confirm")
        self.assertEqual(confirmed["request"], {**old["request"], "status": "confirmed"})
        self.assertEqual(confirmed["request"]["total"], 9400)
        self.assertEqual(offer(confirmed["state"])["total"], 10000)
        self.assertEqual(offer(confirmed["state"])["available"], 0)

    def test_selected_dates_in_admin_response_do_not_change_request_dates(self):
        created = self.reserve()
        action = dict(id=created["request"]["id"], action="confirm", **dates(20, 22))
        after = self.post("admin/decision", action)
        self.assertEqual(after["state"]["arrival"], "2027-01-20")
        self.assertEqual(after["request"]["arrival"], "2027-01-18")
        self.assertEqual(offer(after["state"])["available"], 1)
        self.assertEqual(offer(self.state())["available"], 0)

    def test_failed_admin_edit_does_not_change_rate_or_reservations(self):
        self.reserve()
        old = self.state()
        self.post("admin/rate", dict(hotelId="pine", rate=8000, **dates(20, 18)), "invalid_dates")
        self.post("admin/decision", dict(id="R-0001", action="cancel", **dates(20, 20)), "invalid_dates")
        self.assertEqual(self.state(), old)

    def test_guest_can_arrive_on_checkout_day(self):
        self.reserve()
        for period in (dates(16, 18), dates(20, 21)):
            self.assertEqual(offer(self.state(period))["available"], 1)
        for period in (dates(16, 19), dates(18, 19), dates(19, 20), dates(19, 21), dates(17, 21)):
            self.assertEqual(offer(self.state(period))["available"], 0)
        self.assertEqual(offer(self.state(), "cedar")["available"], 2)

    def test_two_rooms_and_no_partial_release(self):
        self.reserve("A", "cedar")
        self.reserve("B", "cedar")
        self.post("requests", booking(self.state(), "C", "cedar"), "sold_out")
        self.decide("reject", "R-0002")
        self.assertEqual(offer(self.state(), "cedar")["available"], 1)
        self.assertEqual(self.state()["requests"][0]["id"], "R-0002")
        self.reserve("C", "cedar")
        self.assertEqual(offer(self.state(), "cedar")["available"], 0)

    def test_each_room_must_be_continuously_available(self):
        self.reserve("A", "cedar", dates(18, 19))
        self.reserve("B", "cedar", dates(19, 20))
        self.reserve("C", "cedar", dates(19, 20))
        self.decide("cancel", "R-0002")
        for period in (dates(18, 19), dates(19, 20)):
            self.assertEqual(offer(self.state(period), "cedar")["available"], 1)
        self.assertEqual(offer(self.state(), "cedar")["available"], 0)
        self.post("requests", booking(self.state(), "D", "cedar"), "sold_out")

    def test_retry_after_price_change_and_cancellation_does_not_reserve_again(self):
        body = booking(self.state())
        created = self.post("requests", body)
        self.assertEqual(created["request"]["id"], "R-0001")
        self.post("admin/rate", dict(hotelId="pine", rate=4600))
        replay = self.post("requests", body)
        self.assertEqual(replay["request"], created["request"])
        self.assertTrue(replay["replayed"])
        self.decide("cancel")
        replay = self.post("requests", body)
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["request"]["status"], "cancelled")
        self.assertEqual(offer(replay["state"])["available"], 1)
        self.assertEqual(len(replay["state"]["requests"]), 1)

    def test_same_id_cannot_be_used_for_other_dates(self):
        self.reserve()
        self.post("requests", booking(self.state(dates(21, 22))), "request_conflict")
        self.assertEqual(len(self.state()["requests"]), 1)

    def test_confirm_then_cancel_returns_the_room_only_once(self):
        self.reserve()
        self.decide("confirm")
        self.assertTrue(self.decide("confirm")["replayed"])
        self.decide("reject", error="request_closed")
        self.decide("cancel")
        self.assertTrue(self.decide("cancel")["replayed"])
        self.decide("confirm", error="request_closed")
        self.assertEqual(offer(self.state())["available"], 1)

    def test_rejection_is_final_and_releases_room(self):
        self.reserve()
        self.decide("reject")
        self.assertTrue(self.decide("reject")["replayed"])
        self.decide("cancel", error="request_closed")
        self.decide("confirm", error="request_closed")
        self.assertEqual(offer(self.state())["available"], 1)
        self.decide("cancel", code="R-9999", error="request_not_found")

    def test_simultaneous_distinct_keys_compete_for_last_room(self):
        s = self.state()
        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(lambda i: self.app.handle("POST", "/api/requests", booking(s, f"try-{i}")),
                                     range(8)))
        self.assertEqual(sorted(status for status, _ in outcomes), [200] + [409] * 7)
        self.assertTrue(all(result["error"]["code"] == "sold_out" for code, result in outcomes if code == 409))
        self.assertEqual(len(self.state()["requests"]), 1)

    def test_simultaneous_retries_hold_one_room(self):
        body = booking(self.state(), hotel="cedar")
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: self.app.handle("POST", "/api/requests", body), range(8)))
        self.assertEqual([status for status, _ in results], [200] * 8)
        self.assertEqual(sum(r["replayed"] for _, r in results), 7)
        self.assertEqual(offer(self.state(), "cedar")["available"], 1)

    def test_rollback_on_second_occupied_night(self):
        before = self.state()
        self.app.db.execute("""CREATE TEMP TRIGGER simulate_error BEFORE INSERT ON occupancy
            WHEN NEW.night='2027-01-19' BEGIN SELECT RAISE(ABORT, 'simulated failure'); END""")
        self.post("requests", booking(before), "storage_error")
        self.assertEqual(self.state(), before)
        self.assertEqual(self.app.db.execute("SELECT COUNT(*) FROM occupancy").fetchone()[0], 0)
        self.app.db.execute("DROP TRIGGER simulate_error")
        self.assertFalse(self.reserve()["replayed"])

    def test_reset_restores_capacity_and_invalidates_old_quotes(self):
        prior = self.state()
        self.reserve()
        self.post("admin/rate", {"hotelId": "pine", "rate": 5000})
        restored = self.post("reset", {})["state"]
        self.assertEqual(restored["requests"], [])
        self.assertEqual(offer(restored)["total"], 9400)
        self.assertEqual(offer(restored)["available"], 1)
        self.post("requests", booking(prior), "price_changed")
        self.assertEqual(self.reserve()["request"]["id"], "R-0002")

    def test_reject_unknown_fields_and_invalid_values(self):
        s = self.state()
        for rate in [False, 1.2, "1234", 0, -1, 10_000_000]:
            self.post("admin/rate", dict(hotelId="pine", rate=rate), "invalid_input")
        self.post("admin/rate", dict(hotelId="missing", rate=4000), "unknown_hotel")
        for extra in [dict(extra="demo"), dict(expectedTotal=True), dict(requestId=""), dict(quoteId=None)]:
            self.post("requests", {**booking(s), **extra}, "invalid_input")
        self.post("admin/decision", {"id": "test", "action": "approve"}, "invalid_input")
        self.assertEqual(self.state(), s)


class HTTPTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        cls.addClassCleanup(temp.cleanup)
        root = Path(temp.name)
        (root / "assets" / "styles").mkdir(parents=True)
        (root / "index.html").write_bytes(b"<h1>Local demo</h1>")
        (root / "assets" / "styles" / "demo.css").write_bytes(b"h1{color:teal}")
        cls.httpd = DemoServer(0, frontend=root)
        thread = Thread(target=cls.httpd.serve_forever, kwargs=dict(poll_interval=0.02))
        thread.start()
        cls.addClassCleanup(cls.httpd.server_close)
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(cls.httpd.shutdown)

    def call(self, path, body=None, mime="application/json"):
        conn = HTTPConnection("127.0.0.1", self.httpd.server_port, timeout=4)
        try:
            if body is None:
                conn.request("GET", path)
            else:
                data = json.dumps(body) if isinstance(body, dict) else body
                conn.request("POST", path, data, {"Content-Type": mime})
            response = conn.getresponse()
            data = response.read()
            if "application/json" in response.getheader("Content-Type"):
                data = json.loads(data)
            return response.status, data
        finally:
            conn.close()

    def test_static_paths_and_loopback(self):
        self.assertEqual(self.httpd.server_address[0], "127.0.0.1")
        self.assertEqual(self.call("/"), (200, b"<h1>Local demo</h1>"))
        self.assertEqual(self.call("/assets/styles/demo.css?rev=1"), (200, b"h1{color:teal}"))
        self.assertEqual(self.call("/missing.png")[0], 404)

    def test_malformed_inputs(self):
        for query in ("?arrival=bad", "?arrival=2027-01-18&arrival=2027-01-19&departure=2027-01-20"):
            status, result = self.call("/api/state" + query)
            self.assertEqual((status, result["error"]["code"]), (400, "invalid_dates"))
        for raw in ('{"rate":1,"rate":2}', '{', '[]'):
            self.assertEqual(self.call("/api/admin/rate", raw)[0], 400)
        self.assertEqual(self.call("/api/reset", "{}", "text/plain")[0], 415)

    def test_live_request_cycle_at_fresh_rate(self):
        period = dates(23, 26)
        self.call("/api/reset", {})
        code, first = self.call("/api/state?arrival=2027-01-23&departure=2027-01-26")
        self.assertEqual(code, 200)
        frozen = booking(first["state"])
        code, edit = self.call("/api/admin/rate", dict(hotelId="pine", rate=4500, **period))
        self.assertEqual(offer(edit["state"])["total"], 14880)
        code, denied = self.call("/api/requests", frozen)
        self.assertEqual((code, denied["error"]["code"]), (409, "price_changed"))
        renewed = booking(denied["state"])
        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = list(pool.map(lambda _: self.call("/api/requests", renewed), range(4)))
        self.assertEqual([status for status, _ in outcomes], [200] * 4)
        self.assertEqual(sum(row["replayed"] for _, row in outcomes), 3)
        rid = outcomes[0][1]["request"]["id"]
        for action, expected in (("confirm", 0), ("cancel", 1)):
            code, result = self.call("/api/admin/decision", dict(id=rid, action=action, **period))
            self.assertEqual(code, 200)
            self.assertEqual(result["state"]["nights"], 3)
            self.assertEqual(offer(result["state"])["available"], expected)


if __name__ == "__main__":
    unittest.main()
