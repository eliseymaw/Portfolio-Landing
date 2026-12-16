import base64
import json
import threading
import unittest
from http.client import HTTPConnection

from sverka import BASE, Local, ThreadingHTTPServer, compact, demo_data, render


class Service(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Local)
        cls.t = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.t.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.t.join(2)

    def payload(self):
        return {
            key: {
                "filename": fn,
                "base64": base64.b64encode(
                    (BASE / "fixtures" / fn).read_bytes()
                ).decode(),
            }
            for key, fn in [("catalog", "catalog.csv"), ("order", "order.csv")]
        }

    def call(
        self,
        path="/v1/quote",
        body=None,
        content_type="application/json",
        method="POST",
        origin=None,
    ):
        c = HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        try:
            headers = {"Content-Type": content_type}
            if origin:
                headers["Origin"] = origin
            d = (
                body
                if isinstance(body, bytes)
                else json.dumps(body, ensure_ascii=False).encode()
            )
            c.request(method, path, body=None if method == "GET" else d, headers=headers)
            r = c.getresponse()
            data = r.read()
            return r.status, json.loads(
                data
            ) if r.headers.get_content_type() == "application/json" else data
        finally:
            c.close()

    def test_api_control(self):
        status, body = self.call(body=self.payload())
        self.assertEqual(status, 200)
        self.assertEqual(body, compact(demo_data()))
        self.assertTrue(
            all(
                not i["issues"] or i["price_kopeks"] is i["total_kopeks"] is None
                for i in body["items"]
            )
        )
        self.assertEqual(self.call(body=self.payload())[1], body)

    def test_api_items(self):
        req = {
            "catalog": [
                {
                    "sku": "004",
                    "name": "Лента",
                    "unit": "м",
                    "price": 129.99,
                    "stock": 9,
                }
            ],
            "order": [{"sku": "004", "qty": 1.5, "unit": "м"}],
        }
        status, body = self.call(body=req)
        self.assertEqual(status, 200)
        self.assertEqual(body["total_kopeks"], 19499)
        self.assertEqual(body["items"][0]["source_line"], 1)
        self.assertEqual(body["status"], "draft")

    def test_review_data(self):
        code, result = self.call("/v1/review", self.payload())
        self.assertEqual(code, 200)
        self.assertTrue(result["local"])
        self.assertFalse(result["demo"])
        self.assertEqual(result["total"], 8400000)

    def test_template(self):
        status, page = self.call("/", method="GET")
        self.assertEqual(status, 200)
        self.assertIn("Загрузить прайс".encode(), page)
        self.assertNotIn(b"__DATA_JSON__", page)
        self.assertIn(b'"local":true', page)
        for f in ("catalog.csv", "order.csv"):
            status, a = self.call("/" + f, method="GET")
            self.assertEqual(status, 200)
            self.assertEqual(a[3:], (BASE / "fixtures" / f).read_bytes())

    def test_embedded_report(self):
        r = demo_data()
        r["lines"][0]["request"]["name"] = "Клемма <A&B> белая"
        content = render(r)
        self.assertNotIn("<A&B>", content)
        self.assertIn('"local":false', content)
        parsed = json.loads(content.split('id="payload">')[1].split("</script>")[0])
        self.assertEqual(parsed["lines"], r["lines"])

    def test_json_errors(self):
        for body in [
            [],
            None,
            {"catalog": [], "order": []},
            {"order": None, "catalog": "example.csv"},
            dict(self.payload(), unsafe="extra"),
        ]:
            self.assertEqual(self.call(body=body)[0], 422)
        self.assertEqual(self.call(body=b"..")[0], 400)
        self.assertEqual(self.call(body=b"{}", content_type="text/plain")[0], 415)
        self.assertEqual(self.call("/other", body=b"{}")[0], 404)
        self.assertEqual(self.call("/health", method="GET")[1]["status"], "ok")
        self.assertEqual(
            self.call("/", method="GET", origin="https://example.test")[0], 403
        )

    def test_bad_file(self):
        obj = self.payload()
        obj["catalog"]["filename"] = "catalog.xlsx"
        self.assertEqual(self.call(body=obj)[0], 422)
        obj["catalog"]["base64"] = "*"
        self.assertEqual(self.call(body=obj)[0], 400)


if __name__ == "__main__":
    unittest.main()
