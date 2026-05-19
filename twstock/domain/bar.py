# -*- coding: utf-8 -*-

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Bar:
    date: datetime
    open: float | None
    high: float | None
    low: float | None
    close: float | None
    volume: int
    turnover: int = 0
    change: float = 0.0
    transactions: int = 0
    note: str = ""

    def to_history_dict(self):
        return {
            "date": self.date.strftime("%Y-%m-%d"),
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "change": self.change,
        }
