# -*- coding: utf-8 -*-

from twstock.domain.bar import Bar


def bars_from_datatuples(data):
    return [
        Bar(
            date=d.date,
            open=d.open,
            high=d.high,
            low=d.low,
            close=d.close,
            volume=d.capacity,
            turnover=d.turnover,
            change=d.change,
            transactions=d.transaction,
            note=d.note,
        )
        for d in data
    ]
