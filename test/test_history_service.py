import unittest

from twstock.services.errors import InvalidDaysError
from twstock.services.history import HistoryService


class HistoryServiceValidationTest(unittest.TestCase):
    def setUp(self):
        self.service = HistoryService()

    def test_parse_days_defaults(self):
        self.assertEqual(self.service.parse_days("31"), 31)

    def test_parse_days_rejects_non_integer(self):
        with self.assertRaises(InvalidDaysError):
            self.service.parse_days("abc")

    def test_parse_days_rejects_out_of_range(self):
        for value in ("0", "-1", "366"):
            with self.subTest(value=value):
                with self.assertRaises(InvalidDaysError):
                    self.service.parse_days(value)
