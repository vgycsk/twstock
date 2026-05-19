# -*- coding: utf-8 -*-

from datetime import datetime

from twstock.domain.bar import Bar


def bars_from_db_rows(rows):
    result = []
    for row in rows:
        result.append(
            Bar(
                date=datetime.strptime(row["date"], "%Y-%m-%d"),
                open=row["open"],
                high=row["high"],
                low=row["low"],
                close=row["close"],
                volume=row["volume"] or 0,
                turnover=row["turnover"] or 0,
                change=row["price_change"] or 0.0,
                transactions=row["transactions"] or 0,
                note=row["note"] or "",
            )
        )
    return result
