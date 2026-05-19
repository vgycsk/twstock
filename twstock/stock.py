# -*- coding: utf-8 -*-

import datetime

try:
    from .codes import codes
except ImportError as e:
    if e.name == "lxml":
        raise e
    from codes import codes

from twstock.adapters.stock import bars_from_datatuples
from twstock.domain.series import BarSeries
from twstock.sources import DATA_FETCHER, DATATUPLE, TPEXFetcher, TWSEFetcher

# Backward-compatible re-exports
__all__ = [
    "Stock",
    "StockIDNotFoundError",
    "DATATUPLE",
    "DATA_FETCHER",
    "TWSEFetcher",
    "TPEXFetcher",
]


class StockIDNotFoundError(KeyError):
    """Exception raised when a stock ID is not found in the database."""

    def __str__(self):
        return super().__str__().replace("\\n", "\n")


class Stock(object):
    def __init__(
        self,
        sid: str,
        initial_fetch: bool = True,
        force_data_source: str = None,
    ):
        if force_data_source is None and sid not in codes:
            raise StockIDNotFoundError(
                f'Stock ID "{sid}" not found in database.\n'
                "Either you misspelled it or it is not in the database.\n"
                "If you believe your stock ID is correct, please update stock codes database using:\n"
                "  - CLI: twstock -U\n"
                '  - Python: python -c "import twstock; twstock.__update_codes()"'
            )

        self.sid = sid
        self.fetcher = DATA_FETCHER.get(
            force_data_source if force_data_source else codes[sid].data_source
        )()
        self.raw_data = []
        self.data = []

        if initial_fetch:
            self.fetch_31()

    def _month_year_iter(self, start_month, start_year, end_month, end_year):
        ym_start = 12 * start_year + start_month - 1
        ym_end = 12 * end_year + end_month
        for ym in range(ym_start, ym_end):
            y, m = divmod(ym, 12)
            yield y, m + 1

    def fetch(self, year: int, month: int):
        """Fetch year month data"""
        self.raw_data = [self.fetcher.fetch(year, month, self.sid)]
        self.data = self.raw_data[0]["data"]
        return self.data

    def fetch_from(self, year: int, month: int):
        """Fetch data from year, month to current year month data"""
        self.raw_data = []
        self.data = []
        today = datetime.datetime.today()
        for year, month in self._month_year_iter(month, year, today.month, today.year):
            self.raw_data.append(self.fetcher.fetch(year, month, self.sid))
            self.data.extend(self.raw_data[-1]["data"])
        return self.data

    def fetch_31(self):
        """Fetch 31 days data"""
        today = datetime.datetime.today()
        before = today - datetime.timedelta(days=60)
        self.fetch_from(before.year, before.month)
        self.data = self.data[-31:]
        return self.data

    @property
    def bars(self):
        return bars_from_datatuples(self.data)

    @property
    def series(self):
        return BarSeries(self.bars)

    @property
    def date(self):
        return [d.date for d in self.data]

    @property
    def capacity(self):
        return [d.capacity for d in self.data]

    @property
    def turnover(self):
        return [d.turnover for d in self.data]

    @property
    def price(self):
        return [d.close for d in self.data]

    @property
    def high(self):
        return [d.high for d in self.data]

    @property
    def low(self):
        return [d.low for d in self.data]

    @property
    def open(self):
        return [d.open for d in self.data]

    @property
    def close(self):
        return [d.close for d in self.data]

    @property
    def change(self):
        return [d.change for d in self.data]

    @property
    def transaction(self):
        return [d.transaction for d in self.data]
