import unittest

from twstock.sources import realtime as realtime_source


class SourcesRealtimeMockTest(unittest.TestCase):
    def setUp(self):
        self._prev = realtime_source.mock
        realtime_source.mock = True

    def tearDown(self):
        realtime_source.mock = self._prev

    def test_get_uses_mock_without_network(self):
        data = realtime_source.get("2330")
        self.assertTrue(data["success"])
        self.assertEqual(data["info"]["code"], "2330")
