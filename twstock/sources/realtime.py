# -*- coding: utf-8 -*-

import datetime
import json
import time

from twstock.codes import tpex, twse
from twstock.proxy import get_proxies, get_session

SESSION_URL = "http://mis.twse.com.tw/stock/index.jsp"
STOCKINFO_URL = (
    "http://mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch={stock_id}&_={time}"
)

mock = False


def _format_stock_info(data) -> dict:
    result = {"timestamp": 0.0, "info": {}, "realtime": {}}

    result["timestamp"] = int(data["tlong"]) / 1000

    result["info"]["code"] = data["c"]
    result["info"]["channel"] = data["ch"]
    result["info"]["name"] = data["n"]
    result["info"]["fullname"] = data["nf"]
    result["info"]["time"] = datetime.datetime.fromtimestamp(
        int(data["tlong"]) / 1000
    ).strftime("%Y-%m-%d %H:%M:%S")

    def _split_best(d):
        if d:
            return d.strip("_").split("_")
        return d

    result["realtime"]["latest_trade_price"] = data.get("z", None)
    result["realtime"]["trade_volume"] = data.get("tv", None)
    result["realtime"]["accumulate_trade_volume"] = data.get("v", None)
    result["realtime"]["best_bid_price"] = _split_best(data.get("b", None))
    result["realtime"]["best_bid_volume"] = _split_best(data.get("g", None))
    result["realtime"]["best_ask_price"] = _split_best(data.get("a", None))
    result["realtime"]["best_ask_volume"] = _split_best(data.get("f", None))
    result["realtime"]["open"] = data.get("o", None)
    result["realtime"]["high"] = data.get("h", None)
    result["realtime"]["low"] = data.get("l", None)
    result["success"] = True

    return result


def _join_stock_id(stocks) -> str:
    if isinstance(stocks, list):
        return "|".join(
            [
                "{}_{}.tw".format("tse" if s in twse else "otc", s)
                for s in stocks
            ]
        )
    return "{}_{stock_id}.tw".format(
        "tse" if stocks in twse else "otc", stock_id=stocks
    )


def get_raw(stocks) -> dict:
    session = get_session()
    session.get(SESSION_URL, proxies=get_proxies())

    response = session.get(
        STOCKINFO_URL.format(
            stock_id=_join_stock_id(stocks), time=int(time.time()) * 1000
        ),
        proxies=get_proxies(),
    )

    try:
        return response.json()
    except json.decoder.JSONDecodeError:
        return {"rtmessage": "json decode error", "rtcode": "5000"}


def get(stocks, retry=3):
    attempts = max(int(retry), 0) + 1
    data = {}
    for _ in range(attempts):
        if mock:
            from twstock import mock as mock_mod

            data = mock_mod.get(stocks)
        else:
            data = get_raw(stocks)

        data["success"] = False
        if data.get("rtcode") != "5000":
            break

    if "msgArray" not in data:
        return data

    if not len(data["msgArray"]):
        data["rtmessage"] = "Empty Query."
        data["rtcode"] = "5001"
        return data

    if "tlong" not in data["msgArray"][0]:
        data["rtmessage"] = "Invalid Stock ID."
        data["rtcode"] = "5002"
        return data

    if isinstance(stocks, list):
        result = {
            item["info"]["code"]: item
            for item in map(_format_stock_info, data["msgArray"])
        }
        result["success"] = True
        return result

    return _format_stock_info(data["msgArray"][0])
