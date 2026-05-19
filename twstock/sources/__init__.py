from twstock.sources.datatuple import DATATUPLE
from twstock.sources.tpex import TPEX_BASE_URL, TPEXFetcher
from twstock.sources.twse import TWSE_BASE_URL, TWSEFetcher

DATA_FETCHER = {
    "twse": TWSEFetcher,
    "tpex": TPEXFetcher,
}

__all__ = [
    "DATATUPLE",
    "DATA_FETCHER",
    "TWSE_BASE_URL",
    "TWSEFetcher",
    "TPEX_BASE_URL",
    "TPEXFetcher",
]
