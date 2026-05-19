# -*- coding: utf-8 -*-

from twstock.adapters.stock import bars_from_datatuples
from twstock.analytics_base import Analytics
from twstock.domain.series import BarSeries


def _as_series(target):
    if isinstance(target, BarSeries):
        return target
    if hasattr(target, "series"):
        return target.series
    if hasattr(target, "data"):
        return BarSeries(bars_from_datatuples(target.data))
    raise TypeError(
        "expected BarSeries, Stock, or object with .data bars, got %r" % type(target)
    )


class BestFourPoint(object):
    BEST_BUY_WHY = ["量大收紅", "量縮價不跌", "三日均價由下往上", "三日均價大於六日均價"]
    BEST_SELL_WHY = ["量大收黑", "量縮價跌", "三日均價由上往下", "三日均價小於六日均價"]

    def __init__(self, series):
        self.series = _as_series(series)

    def bias_ratio(self, position=False):
        return self.series.ma_bias_ratio_pivot(
            self.series.ma_bias_ratio(3, 6), position=position
        )

    def plus_bias_ratio(self):
        return self.bias_ratio(True)

    def mins_bias_ratio(self):
        return self.bias_ratio(False)

    def best_buy_1(self):
        return (
            self.series.capacity[-1] > self.series.capacity[-2]
            and self.series.price[-1] > self.series.open[-1]
        )

    def best_buy_2(self):
        return (
            self.series.capacity[-1] < self.series.capacity[-2]
            and self.series.price[-1] > self.series.price[-2]
        )

    def best_buy_3(self):
        return (
            self.series.continuous(self.series.moving_average(self.series.price, 3))
            == 1
        )

    def best_buy_4(self):
        return (
            self.series.moving_average(self.series.price, 3)[-1]
            > self.series.moving_average(self.series.price, 6)[-1]
        )

    def best_sell_1(self):
        return (
            self.series.capacity[-1] > self.series.capacity[-2]
            and self.series.price[-1] < self.series.open[-1]
        )

    def best_sell_2(self):
        return (
            self.series.capacity[-1] < self.series.capacity[-2]
            and self.series.price[-1] < self.series.price[-2]
        )

    def best_sell_3(self):
        return (
            self.series.continuous(self.series.moving_average(self.series.price, 3))
            == -1
        )

    def best_sell_4(self):
        return (
            self.series.moving_average(self.series.price, 3)[-1]
            < self.series.moving_average(self.series.price, 6)[-1]
        )

    def best_four_point_to_buy(self):
        result = []
        check = [
            self.best_buy_1(),
            self.best_buy_2(),
            self.best_buy_3(),
            self.best_buy_4(),
        ]
        if self.mins_bias_ratio() and any(check):
            for index, v in enumerate(check):
                if v:
                    result.append(self.BEST_BUY_WHY[index])
        else:
            return False
        return ", ".join(result)

    def best_four_point_to_sell(self):
        result = []
        check = [
            self.best_sell_1(),
            self.best_sell_2(),
            self.best_sell_3(),
            self.best_sell_4(),
        ]
        if self.plus_bias_ratio() and any(check):
            for index, v in enumerate(check):
                if v:
                    result.append(self.BEST_SELL_WHY[index])
        else:
            return False
        return ", ".join(result)

    def best_four_point(self):
        buy = self.best_four_point_to_buy()
        sell = self.best_four_point_to_sell()
        if buy:
            return (True, buy)
        elif sell:
            return (False, sell)

        return None


__all__ = ["Analytics", "BestFourPoint"]
