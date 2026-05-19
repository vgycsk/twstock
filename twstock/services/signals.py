# -*- coding: utf-8 -*-

import logging

from twstock.analytics import BestFourPoint
from twstock.domain.series import BarSeries

logger = logging.getLogger(__name__)


def compute_best_four_point_signal(bars, *, sid=None):
    if len(bars) < 2:
        return None
    try:
        raw = BestFourPoint(BarSeries(bars)).best_four_point()
    except Exception:
        logger.exception("failed to compute best four point", extra={"sid": sid})
        return None
    if raw is None:
        return None
    return {"buy": raw[0], "reason": raw[1]}
