"""Real in-memory transactions plus HTTP tests against a temporary loopback port."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
import json
from pathlib import Path
import sqlite3
import tempfile
from threading import Thread
import unittest

from server import DemoServer
from shop import Shop


def inventory(state, color="Jet", size="M"):
    return next(v["stock"] for v in state["product"]["variants"] if (v["color"], v["size"]) == (color, size))


def line(qty=1, color="Jet", size="M", price=14900):
    return {"qty": qty, "color": color, "size": size, "priceCents": price}


def checkout(state, key="demo-01"):
    return {"requestId": key, "cartVersion": state["cart"]["version"],
            "expectedTotalCents": state["cart"]["totalCents"]}


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.shop = Shop()
        self.addCleanup(self.shop.close)

    def state(self):
        return self.shop.request("GET", "/api/state")[1]["state"]

    def post(self, path, body=None, error=None):
        status, response = self.shop.request("POST", "/api/" + path, {} if body is None else body)
        if error is None:
            self.assertEqual(status, 200, response)
            self.assertTrue(response["ok"])
        else:
            self.assertGreaterEqual(status, 400)
            self.assertFalse(response["ok"])
            self.assertEqual(response["error"]["code"], error)
            self.assertEqual(response["state"], self.state())
        return response

    def test_seed(self):
        state = self.state()
        product = state["product"]
        self.assertEqual((product["name"], product["priceCents"], product["currency"]), ("Shell 07", 14900, "EUR"))
        self.assertEqual(len({(v["color"], v["size"]) for v in product["variants"]}), 15)
        self.assertEqual(inventory(state), 3)
        self.assertEqual(inventory(state, "Flame", "XS"), 0)
        self.assertEqual(state["orders"], [])

    def test_edit_copy_preserves_price_stock_and_checkout_version(self):
        state = self.post("cart", line(2))["state"]
        terms = checkout(state)
        name, summary = "Куртка 07", "High collar & hood. <Zip> stays literal."
        after = self.post("admin/copy", {"name": f" {name} ", "summary": f"\n{summary} "})["state"]
        self.assertEqual(after, {**state, "product": {**state["product"], "name": name, "summary": summary}})
        self.assertEqual(after, self.state())
        self.assertEqual(self.post("checkout", terms)["order"]["totalCents"], 29800)
        self.assertEqual(self.post("admin/product", {"priceCents": 15000})["state"]["product"]["name"], name)

    def test_invalid_copy_never_saves_half_an_edit(self):
        initial = self.state()
        for key, invalid in (("name", ["", "  ", None, 17, "x" * 25, "\x00", "\ud800"]),
                             ("summary", ["", "\n\t", False, [], "a" * 201])):
            for value in invalid:
                body = {"name": "New", "summary": "New text", key: value}
                self.post("admin/copy", body, "invalid_input")
                self.assertEqual(self.state(), initial)
        self.post("admin/copy", {"name": "Only name"}, "invalid_input")
        self.assertEqual(self.state(), initial)

    def test_reset_restores_original_copy(self):
        original = self.state()["product"]
        self.assertEqual(original["summary"],
                         "A roomy outer layer with a high collar, a foldaway hood and two angled zip pockets.")
        changed = self.post("admin/copy", {"name": "Bright", "summary": "High collar."})["state"]
        self.assertNotEqual(changed["product"], original)
        self.assertEqual(self.post("reset")["state"]["product"], original)

    def test_sold_out_and_unknown_variants(self):
        self.post("cart", line(1, "Flame", "XS"), "out_of_stock")
        self.post("cart", line(4), "out_of_stock")
        self.post("cart", line(1, "Jet", "XXL"), "unknown_variant")
        self.assertEqual(self.state()["cart"]["count"], 0)

    def test_cart_sets_absolute_qty_and_never_reserves(self):
        first = self.post("cart", line(2))["state"]
        self.assertEqual(first, self.post("cart", line(2))["state"])
        mixed = self.post("cart", line(1, "Cobalt", "L"))["state"]
        self.assertEqual(mixed["cart"]["count"], 3)
        self.assertEqual(mixed["cart"]["totalCents"], 44700)
        self.assertEqual(inventory(mixed), 3)
        self.assertEqual(self.post("cart", line(0))["state"]["cart"]["count"], 1)

    def test_stale_price_requires_explicit_review(self):
        original = self.post("cart", line(2))["state"]
        frozen = checkout(original)
        stale = self.post("admin/product", {"priceCents": 15900})["state"]
        self.assertTrue(stale["cart"]["stale"])
        self.assertEqual(stale["cart"]["totalCents"], 29800)
        self.post("checkout", frozen, "price_changed")
        self.post("cart", line(1), "price_changed")
        self.post("cart", line(1, price=15900), "price_changed")
        self.post("cart/refresh", {"priceCents": 14900}, "price_changed")
        self.assertEqual(self.state(), stale)
        fresh = self.post("cart/refresh", {"priceCents": 15900})["state"]
        self.assertFalse(fresh["cart"]["stale"])
        self.assertEqual(fresh["cart"]["totalCents"], 31800)
        self.post("checkout", frozen, "cart_changed")
        created = self.post("checkout", checkout(fresh))
        self.assertEqual(created["order"]["totalCents"], 31800)
        self.assertEqual(inventory(created["state"]), 1)

    def test_stale_line_can_be_removed(self):
        self.post("cart", line(1))
        self.post("admin/product", {"priceCents": 12900})
        self.assertFalse(self.post("cart", line(0))["state"]["cart"]["stale"])

    def test_stock_editor_and_multi_item_shortage(self):
        self.post("cart", line(2))
        self.post("cart", line(2, "Cobalt", "L"))
        new_stock = {"color": "Cobalt", "size": "L", "stock": 1}
        state = self.post("admin/stock", new_stock)["state"]
        self.assertTrue(state["cart"]["shortage"])
        self.assertEqual(inventory(state), 3)
        self.post("checkout", checkout(state), "out_of_stock")
        self.assertEqual(self.state(), state)
        corrected = self.post("cart", line(1, "Cobalt", "L"))["state"]
        accepted = self.post("checkout", checkout(corrected))["state"]
        self.assertEqual(inventory(accepted), 1)
        self.assertEqual(inventory(accepted, "Cobalt", "L"), 0)

    def test_changed_cart_even_at_same_total_is_detected(self):
        old = self.post("cart", line(1))["state"]
        self.post("cart", line(0))
        new = self.post("cart", line(1, "Cobalt", "L"))["state"]
        self.assertEqual(old["cart"]["totalCents"], new["cart"]["totalCents"])
        self.post("checkout", checkout(old), "cart_changed")
        self.assertEqual(self.state(), new)

    def test_empty_and_mismatched_total(self):
        self.post("checkout", checkout(self.state()), "empty_cart")
        state = self.post("cart", line(1))["state"]
        self.post("checkout", {**checkout(state), "expectedTotalCents": 1}, "price_changed")
        self.assertEqual(self.state(), state)

    def test_retry_after_new_cart_does_not_consume_it(self):
        body = checkout(self.post("cart", line(2))["state"])
        order = self.post("checkout", body)
        self.assertFalse(order["replayed"])
        self.assertEqual(order["order"]["id"], "D-0001")
        self.assertEqual(order["state"]["cart"]["items"], [])
        self.assertEqual(inventory(order["state"]), 1)
        new = self.post("cart", line(1))["state"]
        replay = self.post("checkout", body)
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["order"], order["order"])
        self.assertEqual(replay["state"], new)
        self.post("checkout", checkout(new), "request_conflict")

    def test_simultaneous_retries_create_one_order(self):
        body = checkout(self.post("cart", line(2))["state"])
        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(lambda _: self.shop.request("POST", "/api/checkout", body), range(8)))
        self.assertEqual([status for status, _ in outcomes], [200] * 8)
        self.assertEqual(sum(r["replayed"] for _, r in outcomes), 7)
        self.assertEqual(len(self.state()["orders"]), 1)
        self.assertEqual(inventory(self.state()), 1)

    def test_two_distinct_attempts_on_one_cart(self):
        state = self.post("cart", line(3))["state"]
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda k: self.shop.request("POST", "/api/checkout", checkout(state, k)),
                                     ["alpha", "beta"]))
        self.assertEqual(sorted(status for status, _ in outcomes), [200, 409])
        self.assertEqual(inventory(self.state()), 0)
        self.assertEqual(len(self.state()["orders"]), 1)

    def test_payment_is_a_local_flag_and_preserves_order_prices(self):
        body = checkout(self.post("cart", line(1))["state"])
        self.post("checkout", body)
        self.post("admin/product", {"priceCents": 19900})
        paid = self.post("orders/D-0001/pay")
        self.assertEqual(paid["order"]["status"], "paid")
        self.assertEqual(paid["order"]["items"][0]["priceCents"], 14900)
        self.assertTrue(self.post("orders/D-0001/pay")["replayed"])
        self.post("orders/D-0001/cancel", error="order_closed")
        self.assertEqual(self.post("checkout", body)["order"]["status"], "paid")
        self.assertEqual(inventory(self.state()), 2)

    def test_cancel_restores_stock_once(self):
        self.post("cart", line(2))
        state = self.post("cart", line(1, "Flame", "S"))["state"]
        body = checkout(state)
        self.post("checkout", body)
        cancelled = self.post("orders/D-0001/cancel")
        self.assertEqual(cancelled["order"]["status"], "cancelled")
        self.assertTrue(self.post("orders/D-0001/cancel")["replayed"])
        self.post("orders/D-0001/pay", error="order_closed")
        self.assertEqual(self.post("checkout", body)["order"]["status"], "cancelled")
        self.assertEqual(self.state()["product"], state["product"])

    def test_pay_and_cancel_have_one_winner(self):
        state = self.post("cart", line(2))["state"]
        self.post("checkout", checkout(state))
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda action: self.shop.request(
                "POST", "/api/orders/D-0001/" + action, {}), ("pay", "cancel")))
        self.assertEqual(sorted(status for status, _ in results), [200, 409])
        winner = next(response["order"]["status"] for status, response in results if status == 200)
        self.assertEqual(self.state()["orders"][0]["status"], winner)
        self.assertEqual(inventory(self.state()), {"paid": 1, "cancelled": 3}[winner])

    def test_cancel_restores_units_to_adjusted_available_stock(self):
        state = self.post("cart", line(2))["state"]
        self.post("checkout", checkout(state))
        self.post("admin/stock", {"color": "Jet", "size": "M", "stock": 5})
        self.post("orders/D-0001/cancel")
        self.post("orders/D-0001/cancel")
        self.assertEqual(inventory(self.state()), 7)

    def test_failed_second_line_rolls_back_order_inventory_and_cart(self):
        self.post("cart", line(1))
        state = self.post("cart", line(1, "Cobalt", "L"))["state"]
        self.shop.db.execute("""CREATE TEMP TRIGGER simulate_error BEFORE INSERT ON lines
                              WHEN NEW.color='Cobalt'
                              BEGIN SELECT RAISE(ABORT, 'simulated failure'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "simulated failure"):
            self.shop.request("POST", "/api/checkout", checkout(state))
        self.assertEqual(self.state(), state)
        self.shop.db.execute("DROP TRIGGER simulate_error")
        self.assertFalse(self.post("checkout", checkout(state))["replayed"])

    def test_reset_does_not_reuse_live_ids_or_versions(self):
        prior = checkout(self.post("cart", line())["state"])
        self.post("checkout", prior)
        reset = self.post("reset")["state"]
        self.assertEqual(reset["orders"], [])
        self.assertEqual(inventory(reset), 3)
        new = self.post("cart", line())["state"]
        self.post("checkout", prior, "cart_changed")
        self.assertEqual(self.post("checkout", checkout(new, "fresh"))["order"]["id"], "D-0002")
        self.post("orders/D-0001/pay", error="order_not_found")

    def test_invalid_or_extra_fields_are_rejected(self):
        initial = self.state()
        for bad in (True, -1, 1.0, "1", 10000):
            self.post("cart", line(bad), "invalid_input")
        self.post("admin/product", {"priceCents": 0}, "invalid_input")
        self.post("admin/stock", {"color": "Jet", "size": "M", "stock": -1}, "invalid_input")
        self.post("checkout", {**checkout(initial), "unknown": "omit"}, "invalid_input")
        self.post("orders/D-0001/pay", {"extra": True}, "invalid_input")
        self.assertEqual(self.state(), initial)


class LoopbackTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        cls.addClassCleanup(cls.temp.cleanup)
        root = Path(cls.temp.name)
        (root / "assets" / "styles").mkdir(parents=True)
        (root / "index.html").write_bytes(b"<h1>Local demo</h1>")
        (root / "assets" / "styles" / "demo.css").write_bytes(b"h1{color:teal}")
        cls.httpd = DemoServer(0, frontend=root)
        cls.thread = Thread(target=cls.httpd.serve_forever, kwargs=dict(poll_interval=0.02))
        cls.thread.start()
        cls.addClassCleanup(cls.httpd.server_close)
        cls.addClassCleanup(cls.thread.join)
        cls.addClassCleanup(cls.httpd.shutdown)

    def call(self, method, path, body=None, headers=None):
        conn = HTTPConnection("127.0.0.1", self.httpd.server_port, timeout=4)
        try:
            if isinstance(body, dict):
                body = json.dumps(body)
            conn.request(method, path, body, headers or {"Content-Type": "application/json"})
            res = conn.getresponse()
            data = res.read()
            if "application/json" in res.getheader("Content-Type") and data:
                data = json.loads(data)
            return res.status, data
        finally:
            conn.close()

    def test_loopback_and_static_files(self):
        self.assertEqual(self.httpd.server_address[0], "127.0.0.1")
        self.assertEqual(self.call("GET", "/"), (200, b"<h1>Local demo</h1>"))
        self.assertEqual(self.call("GET", "/assets/styles/demo.css?v=1"), (200, b"h1{color:teal}"))
        self.assertEqual(self.call("HEAD", "/index.html"), (200, b""))
        self.assertEqual(self.call("GET", "/missing.png")[0], 404)

    def test_http_copy_accepts_inclusive_limits_and_rejects_longer_text(self):
        self.call("POST", "/api/reset", {})
        body = {"name": "М" * 24, "summary": "🧥" * 200}
        status, response = self.call("POST", "/api/admin/copy", body)
        self.assertEqual(status, 200)
        for key, text in body.items():
            self.assertEqual(response["state"]["product"][key], text)
            status, failed = self.call("POST", "/api/admin/copy", {**body, key: text + "X"})
            self.assertEqual(status, 400)
            self.assertEqual(failed["error"]["code"], "invalid_input")
            self.assertEqual(failed["state"], response["state"])

    def test_http_cycle(self):
        self.call("POST", "/api/reset", {})
        status, state = self.call("GET", "/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(inventory(state["state"]), 3)
        _, added = self.call("POST", "/api/cart", line(1))
        body = checkout(added["state"])
        _, receipt = self.call("POST", "/api/checkout", body)
        self.assertEqual(receipt["order"]["status"], "pending")
        _, replay = self.call("POST", "/api/checkout", body)
        self.assertTrue(replay["replayed"])
        _, cancelled = self.call("POST", "/api/orders/" + receipt["order"]["id"] + "/cancel", {})
        self.assertEqual(inventory(cancelled["state"]), 3)

    def test_http_editor_price_confirmation_and_idempotent_checkout(self):
        self.call("POST", "/api/reset", {})
        _, initial = self.call("POST", "/api/cart", line(2))
        _, edited = self.call("POST", "/api/admin/product", {"priceCents": 15900})
        self.assertTrue(edited["state"]["cart"]["stale"])
        status, stopped = self.call("POST", "/api/checkout", checkout(initial["state"]))
        self.assertEqual((status, stopped["error"]["code"]), (409, "price_changed"))
        _, fresh = self.call("POST", "/api/cart/refresh", {"priceCents": 15900})
        body = checkout(fresh["state"])
        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = list(pool.map(lambda _: self.call("POST", "/api/checkout", body), range(4)))
        self.assertEqual([status for status, _ in outcomes], [200] * 4)
        self.assertEqual(sum(r["replayed"] for _, r in outcomes), 3)
        ids = {r["order"]["id"] for _, r in outcomes}
        self.assertEqual(len(ids), 1)
        _, paid = self.call("POST", "/api/orders/" + ids.pop() + "/pay", {})
        self.assertEqual(paid["order"]["status"], "paid")
        self.assertEqual(paid["order"]["totalCents"], 31800)
        self.assertEqual(inventory(paid["state"]), 1)

    def test_unknown_api_and_bad_json_are_reported(self):
        self.assertEqual(self.call("GET", "/api/missing")[0], 404)
        for data in ("{}", "null", "{", '{"qty":1,"qty":2}'):
            status, response = self.call("POST", "/api/cart", data)
            self.assertEqual(status, 400)
            self.assertEqual(response["error"]["code"], "invalid_input")
            self.assertIn("state", response)
        self.assertEqual(self.call("POST", "/api/cart", "{}", {"Content-Type": "text/plain"})[0], 415)


if __name__ == "__main__":
    unittest.main()
