# -*- coding: utf-8 -*-

from twstock.analytics_base import Analytics


class BarSeries(Analytics):
    """Analytics surface backed by a sequence of :class:`Bar` records."""

    def __init__(self, bars):
        self._bars = list(bars)

    @property
    def data(self):
        return self._bars

    @property
    def capacity(self):
        return [b.volume for b in self._bars]

    @property
    def price(self):
        return [b.close for b in self._bars]

    @property
    def open(self):
        return [b.open for b in self._bars]
