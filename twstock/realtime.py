# -*- coding: utf-8 -*-
"""Backward-compatible realtime module; aliases twstock.sources.realtime."""

import sys

from twstock.sources import realtime as _impl

sys.modules[__name__] = _impl
