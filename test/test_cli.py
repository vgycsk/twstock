# -*- coding: utf-8 -*-

import unittest

import vcr
from freezegun import freeze_time

from test.support import VCR_FROZEN_DATE
from twstock import cli

MY_VCR = vcr.VCR(cassette_library_dir="test/cassettes", record_mode="none")


class CLIFunctionTest(unittest.TestCase):
    def setUp(self):
        self.stocks = ["2330", "6223"]

    @freeze_time(VCR_FROZEN_DATE)
    @MY_VCR.use_cassette("cli_2330_6223.yaml")
    def test_best_four_point(self):
        cli.best_four_point.run(self.stocks)

    @freeze_time(VCR_FROZEN_DATE)
    @MY_VCR.use_cassette("cli_2330_6223.yaml")
    def test_stock(self):
        cli.stock.run(self.stocks)
