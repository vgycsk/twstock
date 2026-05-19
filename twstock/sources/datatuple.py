# -*- coding: utf-8 -*-

from collections import namedtuple

DATATUPLE = namedtuple(
    "Data",
    [
        "date",
        "capacity",
        "turnover",
        "open",
        "high",
        "low",
        "close",
        "change",
        "transaction",
        "note",
    ],
)
