import unittest

from twstock.services.indicators import compute_indicators


class IndicatorsTest(unittest.TestCase):
    def test_compute_indicators_includes_ma5_ma10(self):
        history = [
            {
                "date": f"2024-01-{day:02d}",
                "open": 100 + day,
                "high": 101 + day,
                "low": 99 + day,
                "close": 100 + day,
                "volume": 1000 + day,
                "change": 1.0,
            }
            for day in range(1, 11)
        ]
        indicators = compute_indicators(history)
        self.assertEqual(len(indicators["ma5"]), len(history))
        self.assertEqual(len(indicators["ma10"]), len(history))
        self.assertIsNone(indicators["ma5"][3])
        self.assertIsNotNone(indicators["ma5"][4])
