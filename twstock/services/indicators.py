# -*- coding: utf-8 -*-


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


def compute_indicators(history):
    closes = [d["close"] for d in history]
    highs = [d["high"] for d in history]
    lows = [d["low"] for d in history]
    volumes = [d["volume"] for d in history]
    n = len(closes)
    r = {}

    r["ma20"] = _pad_left(_moving_average(closes, 20), n)
    r["ma60"] = _pad_left(_moving_average(closes, 60), n)

    bb_u, bb_m, bb_l = [None] * n, [None] * n, [None] * n
    for i in range(19, n):
        w = closes[i - 19 : i + 1]
        m = sum(w) / 20
        std = (sum((x - m) ** 2 for x in w) / 20) ** 0.5
        bb_m[i] = round(m, 2)
        bb_u[i] = round(m + 2 * std, 2)
        bb_l[i] = round(m - 2 * std, 2)
    r["bb_upper"], r["bb_mid"], r["bb_lower"] = bb_u, bb_m, bb_l

    ema12 = _ema(closes, 12)
    ema26 = _ema(closes, 26)
    macd = [
        None if a is None or b is None else round(a - b, 4)
        for a, b in zip(ema12, ema26)
    ]
    signal = _ema(macd, 9)
    mhist = [
        None if m is None or s is None else round(m - s, 4)
        for m, s in zip(macd, signal)
    ]
    r["macd"], r["macd_signal"], r["macd_hist"] = macd, signal, mhist

    rsi = [None] * n
    if n > 14:
        gains = [max(closes[i] - closes[i - 1], 0) for i in range(1, n)]
        losses = [max(closes[i - 1] - closes[i], 0) for i in range(1, n)]
        ag = sum(gains[:14]) / 14
        al = sum(losses[:14]) / 14
        for i in range(14, n):
            rsi[i] = round(100 - 100 / (1 + ag / al), 2) if al else 100.0
            if i < n - 1:
                ag = (ag * 13 + gains[i]) / 14
                al = (al * 13 + losses[i]) / 14
    r["rsi"] = rsi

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

    wr = [None] * n
    for i in range(13, n):
        h14 = max(highs[i - 13 : i + 1])
        l14 = min(lows[i - 13 : i + 1])
        wr[i] = round(-100 * (h14 - closes[i]) / (h14 - l14), 2) if h14 != l14 else -50.0
    r["williams_r"] = wr

    tr = [None] + [
        max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )
        for i in range(1, n)
    ]
    atr = [None] * n
    if n >= 15:
        atr[14] = round(sum(tr[1:15]) / 14, 4)
        for i in range(15, n):
            atr[i] = round((atr[i - 1] * 13 + tr[i]) / 14, 4)
    r["atr"] = atr

    obv = [volumes[0]] + [0] * (n - 1)
    for i in range(1, n):
        delta = closes[i] - closes[i - 1]
        obv[i] = obv[i - 1] + (
            volumes[i] if delta > 0 else -volumes[i] if delta < 0 else 0
        )
    r["obv"] = obv

    cum_tv = cum_v = 0
    vwap = []
    for i in range(n):
        tp = (highs[i] + lows[i] + closes[i]) / 3
        cum_tv += tp * volumes[i]
        cum_v += volumes[i]
        vwap.append(round(cum_tv / cum_v, 2) if cum_v else None)
    r["vwap"] = vwap

    def dm(period, i):
        if i < period - 1:
            return None
        return round(
            (
                max(highs[i - period + 1 : i + 1])
                + min(lows[i - period + 1 : i + 1])
            )
            / 2,
            2,
        )

    tenkan = [dm(9, i) for i in range(n)]
    kijun = [dm(26, i) for i in range(n)]
    span_a = [
        round((t + k) / 2, 2) if t is not None and k is not None else None
        for t, k in zip(tenkan, kijun)
    ]
    span_b = [dm(52, i) for i in range(n)]
    chikou = closes[26:] + [None] * 26
    r["ichi_tenkan"] = tenkan
    r["ichi_kijun"] = kijun
    r["ichi_span_a"] = span_a
    r["ichi_span_b"] = span_b
    r["ichi_chikou"] = chikou

    closes_for_ma = closes
    n_len = len(history)
    r["ma5"] = _pad_left(_moving_average(closes_for_ma, 5), n_len)
    r["ma10"] = _pad_left(_moving_average(closes_for_ma, 10), n_len)

    return r
