# -*- coding: utf-8 -*-

from twstock.adapters.stock import bars_from_datatuples
from twstock.persistence.prices import SqlitePriceRepository
from twstock.services.errors import (
    InvalidDaysError,
    NoDataError,
    StockNotFoundError,
    UpstreamError,
)
from twstock.services.indicators import compute_indicators
from twstock.services.signals import compute_best_four_point_signal
from twstock.stock import Stock, StockIDNotFoundError


class HistoryService:
    MIN_DAYS = 1
    MAX_DAYS = 365

    def __init__(self, price_repo=None):
        self.price_repo = price_repo or SqlitePriceRepository()

    def parse_days(self, days_arg):
        try:
            days = int(days_arg)
        except (TypeError, ValueError):
            raise InvalidDaysError("Invalid days parameter") from None
        if days < self.MIN_DAYS or days > self.MAX_DAYS:
            raise InvalidDaysError(
                f"days must be between {self.MIN_DAYS} and {self.MAX_DAYS}"
            )
        return days

    def load_bars(self, sid, days, *, prefer_db=True):
        bars = []
        source = "live"

        if prefer_db:
            bars = self.price_repo.get_bars(sid, limit=days)
            if bars:
                source = "db"

        if not bars:
            try:
                stock = Stock(sid)
            except StockIDNotFoundError as exc:
                raise StockNotFoundError(str(exc)) from exc
            except Exception as exc:
                raise UpstreamError(str(exc)) from exc
            bars = bars_from_datatuples(stock.data[-days:])

        if not bars:
            raise NoDataError("No data available")

        return bars, source

    def build_stock_payload(self, sid, days_arg, *, prefer_db=True):
        days = self.parse_days(days_arg)
        bars, source = self.load_bars(sid, days, prefer_db=prefer_db)
        history = [bar.to_history_dict() for bar in bars]
        indicators = compute_indicators(history)
        signal = compute_best_four_point_signal(bars, sid=sid)
        return {
            "success": True,
            "sid": sid,
            "source": source,
            "history": history,
            "indicators": indicators,
            "signal": signal,
        }
