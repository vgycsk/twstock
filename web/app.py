# -*- coding: utf-8 -*-
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, jsonify, send_from_directory
from twstock import realtime
from twstock.stock import Stock, StockIDNotFoundError
from twstock.analytics import BestFourPoint

WEB_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)


@app.route("/")
def index():
    return send_from_directory(WEB_DIR, "index.html")


@app.route("/api/realtime/<sid>")
def api_realtime(sid):
    data = realtime.get(sid)
    return jsonify(data)


@app.route("/api/stock/<sid>")
def api_stock(sid):
    try:
        s = Stock(sid)
    except StockIDNotFoundError as e:
        return jsonify({"success": False, "error": str(e)}), 404
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400

    prices = s.price
    ma5 = s.moving_average(prices, 5) if len(prices) >= 5 else []
    ma10 = s.moving_average(prices, 10) if len(prices) >= 10 else []

    history = [
        {
            "date": d.date.strftime("%Y-%m-%d"),
            "open": d.open,
            "high": d.high,
            "low": d.low,
            "close": d.close,
            "volume": d.capacity,
            "change": d.change,
        }
        for d in s.data
    ]

    # Pad MAs to align with history (MAs are shorter)
    def pad_left(lst, length):
        return [None] * (length - len(lst)) + lst

    n = len(history)
    signal = None
    try:
        bfp = BestFourPoint(s)
        raw = bfp.best_four_point()
        if raw is not None:
            signal = {"buy": raw[0], "reason": raw[1]}
    except Exception:
        pass

    return jsonify(
        {
            "success": True,
            "sid": sid,
            "history": history,
            "ma5": pad_left(ma5, n),
            "ma10": pad_left(ma10, n),
            "signal": signal,
        }
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
