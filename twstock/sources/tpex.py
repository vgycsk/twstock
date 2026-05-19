# -*- coding: utf-8 -*-

import datetime
import urllib.parse

from twstock.proxy import get_proxies, get_session
from twstock.sources.base import BaseFetcher
from twstock.sources.datatuple import DATATUPLE

try:
    from json.decoder import JSONDecodeError
except ImportError:
    JSONDecodeError = ValueError

TPEX_BASE_URL = "http://www.tpex.org.tw/"


class TPEXFetcher(BaseFetcher):
    REPORT_URL = urllib.parse.urljoin(
        TPEX_BASE_URL, "www/zh-tw/afterTrading/tradingStock"
    )

    def fetch(self, year: int, month: int, sid: str, retry: int = 5):
        params = {
            "date": "%d/%02d/01" % (year, month),
            "code": sid,
            "response": "json",
        }
        session = get_session()
        for _ in range(retry):
            r = session.get(self.REPORT_URL, params=params, proxies=get_proxies())
            try:
                data = r.json()
            except JSONDecodeError:
                continue
            break
        else:
            data = {"aaData": []}

        data["data"] = self.purify(data)
        return data

    def _convert_date(self, date):
        return "/".join([str(int(date.split("/")[0]) + 1911)] + date.split("/")[1:])

    def _make_datatuple(self, data):
        data[0] = datetime.datetime.strptime(
            self._convert_date(data[0].replace("*", "").replace("＊", "")), "%Y/%m/%d"
        )
        data[1] = int(data[1].replace(",", "")) * 1000
        data[2] = int(data[2].replace(",", "")) * 1000
        data[3] = None if data[3] == "--" else float(data[3].replace(",", ""))
        data[4] = None if data[4] == "--" else float(data[4].replace(",", ""))
        data[5] = None if data[5] == "--" else float(data[5].replace(",", ""))
        data[6] = None if data[6] == "--" else float(data[6].replace(",", ""))
        data[7] = float(data[7].replace(",", ""))
        data[8] = int(data[8].replace(",", ""))
        return DATATUPLE(*data, note="")

    def purify(self, original_data):
        if "tables" not in original_data or not original_data["tables"]:
            return []
        return [self._make_datatuple(d) for d in original_data["tables"][0]["data"]]
