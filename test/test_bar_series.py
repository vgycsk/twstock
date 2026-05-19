import unittest
from datetime import datetime

from twstock.adapters.stock import bars_from_datatuples
from twstock.analytics import BestFourPoint
from twstock.domain.bar import Bar
from twstock.domain.series import BarSeries
from twstock.sources import DATATUPLE
from twstock.stock import Stock


def _bar(day, close, volume, open_=None):
    return Bar(
        date=datetime(2024, 1, day),
        open=open_ if open_ is not None else close - 1,
        high=close + 1,
        low=close - 2,
        close=close,
        volume=volume,
    )


def _bars_to_datatuples(bars):
    return [
        DATATUPLE(
            date=b.date,
            capacity=b.volume,
            turnover=b.turnover,
            open=b.open,
            high=b.high,
            low=b.low,
            close=b.close,
            change=b.change,
            transaction=b.transactions,
            note=b.note,
        )
        for b in bars
    ]


class BarSeriesTest(unittest.TestCase):
    def test_best_buy_2_volume_shrink_price_up(self):
        bars = [_bar(1, 100, 2000), _bar(2, 102, 1500)]
        self.assertTrue(BestFourPoint(BarSeries(bars)).best_buy_2())

    def test_stock_series_property_without_network(self):
        stk = Stock("2330", initial_fetch=False)
        bars = [_bar(1, 100, 2000), _bar(2, 102, 1500)]
        stk.data = _bars_to_datatuples(bars)
        self.assertEqual(len(stk.series.price), 2)
        self.assertEqual(bars_from_datatuples(stk.data)[0].close, 100)
