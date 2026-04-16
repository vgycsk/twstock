# -*- coding: utf-8 -*-

import twstock
from twstock import realtime


def run(argv):
    for sid in argv:
        data = realtime.get(sid)
        print("-------------- %s ----------------" % sid)
        if not data["success"]:
            print("Error: %s (code: %s)" % (data.get("rtmessage", "Unknown"), data.get("rtcode", "?")))
            continue
        info = data["info"]
        rt = data["realtime"]
        print("名稱: %s (%s)" % (info["name"], info["code"]))
        print("時間: %s" % info["time"])
        print(
            "價格: %-8s 開盤: %-8s 最高: %-8s 最低: %-8s"
            % (
                rt.get("latest_trade_price") or "-",
                rt.get("open") or "-",
                rt.get("high") or "-",
                rt.get("low") or "-",
            )
        )
        print(
            "成交量: %-8s 累計: %s"
            % (rt.get("trade_volume") or "-", rt.get("accumulate_trade_volume") or "-")
        )
        bid_prices = rt.get("best_bid_price") or []
        ask_prices = rt.get("best_ask_price") or []
        bid_vols = rt.get("best_bid_volume") or []
        ask_vols = rt.get("best_ask_volume") or []
        if bid_prices:
            print("委買: %s" % "/".join(bid_prices))
            print("委買量: %s" % "/".join(bid_vols))
        if ask_prices:
            print("委賣: %s" % "/".join(ask_prices))
            print("委賣量: %s" % "/".join(ask_vols))
