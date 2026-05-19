# -*- coding: utf-8 -*-

from twstock import database
from twstock.adapters.sqlite import bars_from_db_rows


class SqlitePriceRepository:
    def __init__(self, db_path=None):
        self.db_path = db_path

    def get_bars(self, code, limit=None):
        rows = database.get_prices(code, limit=limit, db_path=self.db_path)
        return bars_from_db_rows(rows)

    def get_latest_date(self, code):
        return database.get_latest_date(code, db_path=self.db_path)
