# -*- coding: utf-8 -*-

from twstock import database


class SqliteStockRepository:
    def __init__(self, db_path=None):
        self.db_path = db_path

    def search(self, query, limit=10):
        return database.search_stocks(query, limit=limit, db_path=self.db_path)

    def list_stocks(self, type_filter=None):
        return database.list_stocks(type_filter=type_filter, db_path=self.db_path)

    def get_info(self, code):
        return database.get_stock_info(code, db_path=self.db_path)
