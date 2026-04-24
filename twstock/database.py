# -*- coding: utf-8 -*-

import datetime
import os
import sqlite3

from .codes.codes import codes

DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "twstock.db"
)


def get_connection(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path=DB_PATH):
    conn = get_connection(db_path)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS stocks (
            code        TEXT PRIMARY KEY,
            name        TEXT,
            market      TEXT,
            type        TEXT,
            isin        TEXT,
            start_date  TEXT,
            group_name  TEXT,
            cfi         TEXT,
            data_source TEXT
        );

        CREATE TABLE IF NOT EXISTS stock_prices (
            code         TEXT    NOT NULL,
            date         TEXT    NOT NULL,
            open         REAL,
            high         REAL,
            low          REAL,
            close        REAL,
            volume       INTEGER,
            turnover     INTEGER,
            price_change REAL,
            transactions INTEGER,
            note         TEXT,
            PRIMARY KEY (code, date),
            FOREIGN KEY (code) REFERENCES stocks(code)
        );

        CREATE INDEX IF NOT EXISTS idx_prices_code_date
            ON stock_prices(code, date DESC);
    """
    )
    conn.commit()
    conn.close()


def insert_stocks_metadata(db_path=DB_PATH):
    """Populate stocks table from the bundled CSV files."""
    conn = get_connection(db_path)
    rows = [
        (
            info.code,
            info.name,
            info.market,
            info.type,
            info.ISIN,
            info.start,
            info.group,
            info.CFI,
            info.data_source,
        )
        for info in codes.values()
    ]
    conn.executemany(
        """
        INSERT OR REPLACE INTO stocks
            (code, name, market, type, isin, start_date, group_name, cfi, data_source)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()
    conn.close()
    return len(rows)


def save_prices(code, data, db_path=DB_PATH):
    """Insert or replace OHLCV records for a stock."""
    if not data:
        return 0
    conn = get_connection(db_path)
    rows = [
        (
            code,
            d.date.strftime("%Y-%m-%d"),
            d.open,
            d.high,
            d.low,
            d.close,
            d.capacity,
            d.turnover,
            d.change,
            d.transaction,
            d.note,
        )
        for d in data
    ]
    conn.executemany(
        """
        INSERT OR REPLACE INTO stock_prices
            (code, date, open, high, low, close, volume, turnover, price_change, transactions, note)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()
    conn.close()
    return len(rows)


def get_prices(code, start_date=None, end_date=None, limit=None, db_path=DB_PATH):
    """Return price rows for a stock, oldest first. When only limit is given, returns the most recent N rows."""
    conn = get_connection(db_path)
    params = [code]
    if limit and not start_date and not end_date:
        sql = (
            f"SELECT * FROM ("
            f"SELECT * FROM stock_prices WHERE code = ? ORDER BY date DESC LIMIT {int(limit)}"
            f") t ORDER BY date ASC"
        )
    else:
        sql = "SELECT * FROM stock_prices WHERE code = ?"
        if start_date:
            sd = start_date.strftime("%Y-%m-%d") if hasattr(start_date, "strftime") else start_date
            sql += " AND date >= ?"
            params.append(sd)
        if end_date:
            ed = end_date.strftime("%Y-%m-%d") if hasattr(end_date, "strftime") else end_date
            sql += " AND date <= ?"
            params.append(ed)
        sql += " ORDER BY date ASC"
        if limit:
            sql += f" LIMIT {int(limit)}"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return rows


def search_stocks(query, limit=10, db_path=DB_PATH):
    """Search stocks by code prefix or name substring (equities only)."""
    conn = get_connection(db_path)
    rows = conn.execute(
        "SELECT code, name, market FROM stocks WHERE type = '股票' AND (code LIKE ? OR name LIKE ?) ORDER BY code LIMIT ?",
        (query + "%", "%" + query + "%", int(limit)),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_latest_date(code, db_path=DB_PATH):
    """Return the most recent date stored for a stock, or None."""
    conn = get_connection(db_path)
    row = conn.execute(
        "SELECT MAX(date) AS d FROM stock_prices WHERE code = ?", (code,)
    ).fetchone()
    conn.close()
    if row and row["d"]:
        return datetime.datetime.strptime(row["d"], "%Y-%m-%d").date()
    return None


def get_stock_info(code, db_path=DB_PATH):
    conn = get_connection(db_path)
    row = conn.execute("SELECT * FROM stocks WHERE code = ?", (code,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_equity_codes(db_path=DB_PATH):
    """Return codes of all 股票-type stocks."""
    conn = get_connection(db_path)
    rows = conn.execute(
        "SELECT code, data_source FROM stocks WHERE type = '股票' ORDER BY code"
    ).fetchall()
    conn.close()
    return [(r["code"], r["data_source"]) for r in rows]


def list_stocks(type_filter=None, db_path=DB_PATH):
    conn = get_connection(db_path)
    sql = "SELECT code, name, market, type, data_source FROM stocks"
    params = []
    if type_filter:
        sql += " WHERE type = ?"
        params.append(type_filter)
    sql += " ORDER BY code"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]
