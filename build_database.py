#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build (or incrementally update) a local SQLite database of Taiwan stock prices.

Usage examples:
    # Full build from 2020-01-01 (default)
    python build_database.py

    # From a specific year
    python build_database.py --from-year 2023

    # Only specific stocks
    python build_database.py --codes 2330 2317 0050

    # Custom DB path and faster delay (if you have a fast connection / proxy)
    python build_database.py --db twstock.db --delay 2.0
"""

import argparse
import datetime
import sys
import time

sys.path.insert(0, ".")

from twstock.database import (
    init_db,
    insert_stocks_metadata,
    get_equity_codes,
    get_latest_date,
    save_prices,
    DB_PATH,
)
from twstock.stock import DATA_FETCHER


def _month_range(start_year, start_month, end_year, end_month):
    ym_start = 12 * start_year + start_month - 1
    ym_end = 12 * end_year + end_month
    for ym in range(ym_start, ym_end):
        y, m = divmod(ym, 12)
        yield y, m + 1


def fetch_stock(code, data_source, from_year, from_month, delay, db_path):
    """Fetch and store all months of data for one stock. Returns (saved, errors)."""
    today = datetime.date.today()

    # Incremental: start from the month after the last stored date
    latest = get_latest_date(code, db_path=db_path)
    if latest and (latest.year, latest.month) >= (today.year, today.month - 1):
        return 0, 0  # already up to date

    start_year, start_month = from_year, from_month
    if latest:
        # resume from next month
        if latest.month == 12:
            start_year, start_month = latest.year + 1, 1
        else:
            start_year, start_month = latest.year, latest.month + 1

    fetcher = DATA_FETCHER[data_source]()
    saved = errors = 0

    months = list(_month_range(start_year, start_month, today.year, today.month + 1))
    for i, (year, month) in enumerate(months):
        try:
            result = fetcher.fetch(year, month, code)
            data = result.get("data", [])
            if data:
                saved += save_prices(code, data, db_path=db_path)
        except Exception:
            errors += 1
        if i < len(months) - 1:
            time.sleep(delay)

    return saved, errors


def main():
    parser = argparse.ArgumentParser(description="Build twstock SQLite database")
    parser.add_argument("--db", default=DB_PATH, help="Path to SQLite database file")
    parser.add_argument(
        "--from-year", type=int, default=2020, help="Fetch history from this year (default: 2020)"
    )
    parser.add_argument(
        "--from-month", type=int, default=1, help="Fetch history from this month (default: 1)"
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=2.0,
        help="Seconds between API requests (default: 2.0, TWSE limit: 3 req/5s)",
    )
    parser.add_argument(
        "--codes",
        nargs="+",
        metavar="CODE",
        help="Only fetch these stock codes (default: all equity stocks)",
    )
    parser.add_argument(
        "--skip-metadata",
        action="store_true",
        help="Skip reinserting stock metadata (faster if already populated)",
    )
    args = parser.parse_args()

    db_path = args.db
    print(f"[init] Database: {db_path}")
    init_db(db_path=db_path)

    if not args.skip_metadata:
        n = insert_stocks_metadata(db_path=db_path)
        print(f"[init] Inserted/updated {n} stock metadata records")

    if args.codes:
        from twstock.codes.codes import codes as code_db
        targets = []
        for c in args.codes:
            if c in code_db:
                targets.append((c, code_db[c].data_source))
            else:
                print(f"[warn] Code {c!r} not found in database, skipping")
    else:
        targets = get_equity_codes(db_path=db_path)

    total = len(targets)
    print(f"[fetch] {total} stocks to process from {args.from_year}/{args.from_month:02d}")

    total_saved = total_errors = skipped = 0
    start_time = time.time()

    for i, (code, data_source) in enumerate(targets, 1):
        elapsed = time.time() - start_time
        eta = (elapsed / i * (total - i)) if i > 1 else 0
        print(
            f"\r[{i:>5}/{total}] {code:<8} elapsed={elapsed:>6.0f}s  eta={eta:>7.0f}s",
            end="",
            flush=True,
        )
        saved, errors = fetch_stock(
            code, data_source, args.from_year, args.from_month, args.delay, db_path
        )
        if saved == 0 and errors == 0:
            skipped += 1
        total_saved += saved
        total_errors += errors

    elapsed = time.time() - start_time
    print(
        f"\n[done] {total_saved} rows saved, {total_errors} fetch errors, "
        f"{skipped} stocks skipped (up to date)  total={elapsed:.0f}s"
    )


if __name__ == "__main__":
    main()
