# -*- coding: utf-8 -*-

from twstock.sources import realtime as realtime_source


def fetch_realtime(sid):
    return realtime_source.get(sid)
