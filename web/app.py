# -*- coding: utf-8 -*-

import os

from flask import Flask, jsonify, request, send_from_directory

from twstock.services.realtime import fetch_realtime
from twstock.persistence.stocks import SqliteStockRepository
from twstock.services.errors import (
    InvalidDaysError,
    NoDataError,
    StockNotFoundError,
    UpstreamError,
)
from twstock.services.history import HistoryService

WEB_DIR = os.path.dirname(os.path.abspath(__file__))


def create_app(history_service=None, stock_repo=None):
    app = Flask(__name__)
    history = history_service or HistoryService()
    stocks = stock_repo or SqliteStockRepository()

    @app.route("/")
    def index():
        return send_from_directory(WEB_DIR, "index.html")

    @app.route("/api/realtime/<sid>")
    def api_realtime(sid):
        return jsonify(fetch_realtime(sid))

    @app.route("/api/search")
    def api_search():
        q = request.args.get("q", "").strip()
        if len(q) < 1:
            return jsonify({"stocks": []})
        return jsonify({"stocks": stocks.search(q, limit=10)})

    @app.route("/api/stocks")
    def api_stocks():
        type_filter = request.args.get("type", "股票")
        rows = stocks.list_stocks(type_filter=type_filter if type_filter else None)
        return jsonify({"success": True, "stocks": rows, "count": len(rows)})

    @app.route("/api/stock/<sid>")
    def api_stock(sid):
        prefer_db = request.args.get("live", "0") != "1"
        try:
            payload = history.build_stock_payload(
                sid,
                request.args.get("days", "31"),
                prefer_db=prefer_db,
            )
        except InvalidDaysError as exc:
            return jsonify({"success": False, "error": str(exc)}), 400
        except StockNotFoundError as exc:
            return jsonify({"success": False, "error": str(exc)}), 404
        except UpstreamError as exc:
            return jsonify({"success": False, "error": str(exc)}), 400
        except NoDataError as exc:
            return jsonify({"success": False, "error": str(exc)}), 404
        return jsonify(payload)

    @app.route("/api/stock/<sid>/info")
    def api_stock_info(sid):
        info = stocks.get_info(sid)
        if not info:
            return jsonify({"success": False, "error": "Stock not found"}), 404
        price_repo = history.price_repo
        latest = price_repo.get_latest_date(sid)
        info["latest_date"] = latest.strftime("%Y-%m-%d") if latest else None
        return jsonify({"success": True, **info})

    return app


app = create_app()


def main():
    app.run(debug=True, port=5000)


if __name__ == "__main__":
    main()
