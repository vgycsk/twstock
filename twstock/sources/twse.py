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

TWSE_BASE_URL = "http://www.twse.com.tw/"


class TWSEFetcher(BaseFetcher):
    REPORT_URL = urllib.parse.urljoin(TWSE_BASE_URL, "exchangeReport/STOCK_DAY")

    def fetch(self, year: int, month: int, sid: str, retry: int = 5):
        params = {"date": "%d%02d01" % (year, month), "stockNo": sid}
        session = get_session()
        for _ in range(retry):
            r = session.get(self.REPORT_URL, params=params, proxies=get_proxies())
            try:
                data = r.json()
            except JSONDecodeError:
                continue
            break
        else:
            data = {"stat": "", "data": []}

        if data["stat"] == "OK":
            data["data"] = self.purify(data)
        else:
            data["data"] = []
        return data

    def _make_datatuple(self, data):
        data[0] = datetime.datetime.strptime(self._convert_date(data[0]), "%Y/%m/%d")
        data[1] = int(data[1].replace(",", ""))
        data[2] = int(data[2].replace(",", ""))
        data[3] = None if data[3] == "--" else float(data[3].replace(",", ""))
        data[4] = None if data[4] == "--" else float(data[4].replace(",", ""))
        data[5] = None if data[5] == "--" else float(data[5].replace(",", ""))
        data[6] = None if data[6] == "--" else float(data[6].replace(",", ""))
        data[7] = float(
            0.0 if data[7].replace(",", "") == "X0.00" else data[7].replace(",", "")
        )
        data[8] = int(data[8].replace(",", ""))
        note = data[9] if len(data) > 9 else ""
        return DATATUPLE(*data[:9], note=note)

    def purify(self, original_data):
        return [self._make_datatuple(d) for d in original_data["data"]]
