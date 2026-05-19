import unittest

from web.app import app


class WebAppValidationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.testing = True
        cls.client = app.test_client()

    def test_api_stock_rejects_non_integer_days(self):
        resp = self.client.get("/api/stock/2330?days=abc")
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(resp.get_json()["success"])

    def test_api_stock_rejects_out_of_range_days(self):
        for days in ("0", "-3", "366"):
            with self.subTest(days=days):
                resp = self.client.get(f"/api/stock/2330?days={days}")
                self.assertEqual(resp.status_code, 400)
                self.assertFalse(resp.get_json()["success"])
