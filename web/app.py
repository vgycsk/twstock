# -*- coding: utf-8 -*-
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, jsonify, request, send_from_directory
from twstock import realtime
from twstock.stock import Stock, StockIDNotFoundError, DATATUPLE
from twstock.analytics import BestFourPoint
from twstock import database

WEB_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)


def _db_rows_to_datatuple(rows):
    result = []
    for r in rows:
        result.append(
            DATATUPLE(
                date=datetime.datetime.strptime(r["date"], "%Y-%m-%d"),
                capacity=r["volume"] or 0,
                turnover=r["turnover"] or 0,
                open=r["open"],
                high=r["high"],
                low=r["low"],
                close=r["close"],
                change=r["price_change"] or 0.0,
                transaction=r["transactions"] or 0,
                note=r["note"] or "",
            )
        )
    return result


@app.route("/")
def index():
    return send_from_directory(WEB_DIR, "index.html")


@app.route("/api/realtime/<sid>")
def api_realtime(sid):
    data = realtime.get(sid)
    return jsonify(data)


@app.route("/api/search")
def api_search():
    q = request.args.get("q", "").strip()
    if len(q) < 1:
        return jsonify({"stocks": []})
    rows = database.search_stocks(q, limit=10)
    return jsonify({"stocks": rows})


@app.route("/api/stocks")
def api_stocks():
    type_filter = request.args.get("type", "股票")
    rows = database.list_stocks(type_filter=type_filter if type_filter else None)
    return jsonify({"success": True, "stocks": rows, "count": len(rows)})


@app.route("/api/stock/<sid>")
def api_stock(sid):
    days = int(request.args.get("days", 31))
    use_db = request.args.get("live", "0") != "1"

    data = []
    source = "live"

    if use_db:
        db_rows = database.get_prices(sid, limit=days)
        if db_rows:
            data = _db_rows_to_datatuple(db_rows)
            source = "db"

    if not data:
        try:
            s = Stock(sid)
        except StockIDNotFoundError as e:
            return jsonify({"success": False, "error": str(e)}), 404
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 400
        data = s.data[-days:]

    if not data:
        return jsonify({"success": False, "error": "No data available"}), 404

    prices = [d.close for d in data]
    ma5 = _moving_average(prices, 5)
    ma10 = _moving_average(prices, 10)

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
        for d in data
    ]

    n = len(history)
    signal = None
    try:
        from twstock.stock import Stock as _Stock
        from twstock.analytics import Analytics
        mock = Analytics.__new__(Analytics)
        mock.data = data
        bfp = BestFourPoint(mock)
        raw = bfp.best_four_point()
        if raw is not None:
            signal = {"buy": raw[0], "reason": raw[1]}
    except Exception:
        pass

    indicators = _compute_indicators(history)
    indicators["ma5"]  = _pad_left(ma5,  n)
    indicators["ma10"] = _pad_left(ma10, n)

    return jsonify(
        {
            "success": True,
            "sid": sid,
            "source": source,
            "history": history,
            "indicators": indicators,
            "signal": signal,
        }
    )


@app.route("/api/stock/<sid>/info")
def api_stock_info(sid):
    info = database.get_stock_info(sid)
    if not info:
        return jsonify({"success": False, "error": "Stock not found"}), 404
    latest = database.get_latest_date(sid)
    info["latest_date"] = latest.strftime("%Y-%m-%d") if latest else None
    return jsonify({"success": True, **info})


def _moving_average(data, days):
    return [
        round(sum(data[i - days + 1 : i + 1]) / days, 2)
        for i in range(days - 1, len(data))
        if None not in data[i - days + 1 : i + 1]
    ]


def _pad_left(lst, length):
    return [None] * (length - len(lst)) + lst


def _ema(values, period):
    out = [None] * len(values)
    start = next((i for i, v in enumerate(values) if v is not None), None)
    if start is None or len(values) - start < period:
        return out
    idx = start + period - 1
    out[idx] = round(sum(values[start : idx + 1]) / period, 4)
    k = 2.0 / (period + 1)
    for i in range(idx + 1, len(values)):
        if values[i] is not None and out[i - 1] is not None:
            out[i] = round(values[i] * k + out[i - 1] * (1 - k), 4)
    return out


def _compute_indicators(history):
    closes  = [d["close"]  for d in history]
    highs   = [d["high"]   for d in history]
    lows    = [d["low"]    for d in history]
    volumes = [d["volume"] for d in history]
    n = len(closes)
    r = {}

    # Extra MAs
    r["ma20"] = _pad_left(_moving_average(closes, 20), n)
    r["ma60"] = _pad_left(_moving_average(closes, 60), n)

    # Bollinger Bands (20, 2σ)
    bb_u, bb_m, bb_l = [None] * n, [None] * n, [None] * n
    for i in range(19, n):
        w = closes[i - 19 : i + 1]
        m = sum(w) / 20
        std = (sum((x - m) ** 2 for x in w) / 20) ** 0.5
        bb_m[i] = round(m, 2)
        bb_u[i] = round(m + 2 * std, 2)
        bb_l[i] = round(m - 2 * std, 2)
    r["bb_upper"], r["bb_mid"], r["bb_lower"] = bb_u, bb_m, bb_l

    # MACD (12, 26, 9)
    ema12  = _ema(closes, 12)
    ema26  = _ema(closes, 26)
    macd   = [None if a is None or b is None else round(a - b, 4) for a, b in zip(ema12, ema26)]
    signal = _ema(macd, 9)
    mhist  = [None if m is None or s is None else round(m - s, 4) for m, s in zip(macd, signal)]
    r["macd"], r["macd_signal"], r["macd_hist"] = macd, signal, mhist

    # RSI (14)
    rsi = [None] * n
    if n > 14:
        gains  = [max(closes[i] - closes[i - 1], 0) for i in range(1, n)]
        losses = [max(closes[i - 1] - closes[i], 0) for i in range(1, n)]
        ag = sum(gains[:14])  / 14
        al = sum(losses[:14]) / 14
        for i in range(14, n):
            rsi[i] = round(100 - 100 / (1 + ag / al), 2) if al else 100.0
            if i < n - 1:
                ag = (ag * 13 + gains[i])  / 14
                al = (al * 13 + losses[i]) / 14
    r["rsi"] = rsi

    # Stochastic %K / %D (14, 3)
    sk, sd = [None] * n, [None] * n
    for i in range(13, n):
        h14 = max(highs[i - 13 : i + 1])
        l14 = min(lows[i - 13 : i + 1])
        sk[i] = round(100 * (closes[i] - l14) / (h14 - l14), 2) if h14 != l14 else 50.0
    for i in range(15, n):
        vals = [sk[j] for j in range(i - 2, i + 1) if sk[j] is not None]
        if len(vals) == 3:
            sd[i] = round(sum(vals) / 3, 2)
    r["stoch_k"], r["stoch_d"] = sk, sd

    # Williams %R (14)
    wr = [None] * n
    for i in range(13, n):
        h14 = max(highs[i - 13 : i + 1])
        l14 = min(lows[i - 13 : i + 1])
        wr[i] = round(-100 * (h14 - closes[i]) / (h14 - l14), 2) if h14 != l14 else -50.0
    r["williams_r"] = wr

    # ATR (14)
    tr  = [None] + [max(highs[i] - lows[i],
                        abs(highs[i]  - closes[i - 1]),
                        abs(lows[i]   - closes[i - 1])) for i in range(1, n)]
    atr = [None] * n
    if n >= 15:
        atr[14] = round(sum(tr[1:15]) / 14, 4)
        for i in range(15, n):
            atr[i] = round((atr[i - 1] * 13 + tr[i]) / 14, 4)
    r["atr"] = atr

    # OBV
    obv = [volumes[0]] + [0] * (n - 1)
    for i in range(1, n):
        delta = closes[i] - closes[i - 1]
        obv[i] = obv[i - 1] + (volumes[i] if delta > 0 else -volumes[i] if delta < 0 else 0)
    r["obv"] = obv

    # VWAP (cumulative for the displayed window)
    cum_tv = cum_v = 0
    vwap = []
    for i in range(n):
        tp = (highs[i] + lows[i] + closes[i]) / 3
        cum_tv += tp * volumes[i]
        cum_v  += volumes[i]
        vwap.append(round(cum_tv / cum_v, 2) if cum_v else None)
    r["vwap"] = vwap

    # Ichimoku
    def dm(period, i):
        if i < period - 1:
            return None
        return round((max(highs[i - period + 1 : i + 1]) + min(lows[i - period + 1 : i + 1])) / 2, 2)

    tenkan = [dm(9,  i) for i in range(n)]
    kijun  = [dm(26, i) for i in range(n)]
    span_a = [round((t + k) / 2, 2) if t is not None and k is not None else None
              for t, k in zip(tenkan, kijun)]
    span_b = [dm(52, i) for i in range(n)]
    chikou = closes[26:] + [None] * 26
    r["ichi_tenkan"] = tenkan
    r["ichi_kijun"]  = kijun
    r["ichi_span_a"] = span_a
    r["ichi_span_b"] = span_b
    r["ichi_chikou"] = chikou

    return r


if __name__ == "__main__":
    app.run(debug=True, port=5000)
