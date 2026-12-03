"""
database/connection.py - the ONLY place that talks to MySQL directly.

Every query in the project goes through these helpers, and every helper uses
parameterised queries (%s placeholders) so user input can never change the SQL
(this prevents SQL injection).
"""
from contextlib import contextmanager
from datetime import timedelta
from decimal import Decimal

import threading

import mysql.connector
from mysql.connector import pooling

from config import DB_CONFIG

# Streamlit is optional here so check_setup.py and the tests still work without it.
try:
    import streamlit as st
    _cache_data = st.cache_data
except Exception:  # pragma: no cover
    def _cache_data(*args, **kwargs):
        def wrap(func):
            func.clear = lambda: None
            return func
        return wrap

# How long a SELECT result may be reused. Every write clears the cache at once,
# so data is never stale after you save something.
CACHE_TTL_SECONDS = 60
POOL_SIZE = 5

_pool = None
_pool_lock = threading.Lock()


def _get_pool():
    """One shared pool per server process (modules are imported once, so reruns reuse it)."""
    global _pool
    if _pool is None:
        with _pool_lock:
            if _pool is None:
                _pool = pooling.MySQLConnectionPool(
                    pool_name="smart_college_pool", pool_size=POOL_SIZE, pool_reset_session=True, **DB_CONFIG
                )
    return _pool


def get_connection():
    """Borrow a ready connection from the pool (conn.close() hands it back, it does not disconnect).

    Opening a fresh TCP + SSL connection for every query was the main reason the app felt slow
    on a cloud database; the pool pays that cost only once."""
    global _pool
    try:
        conn = _get_pool().get_connection()
        if not conn.is_connected():
            conn.reconnect(attempts=2, delay=1)
        return conn
    except mysql.connector.Error:
        _pool = None  # pool went bad (DB restarted / idle timeout): rebuild once and retry
        return _get_pool().get_connection()


def _clean_value(value):
    """Convert MySQL-specific types into plain Python types that pandas/Streamlit like."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, timedelta):  # MySQL TIME columns come back as timedelta
        total_minutes = int(value.total_seconds() // 60)
        return f"{total_minutes // 60:02d}:{total_minutes % 60:02d}"
    return value


def _clean_row(row):
    return {key: _clean_value(val) for key, val in row.items()}


def _run_select(sql, params):
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        rows = cur.fetchall()
        cur.close()
        return [_clean_row(r) for r in rows]
    finally:
        conn.close()


@_cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def _fetch_all_cached(sql, params):
    return _run_select(sql, params)


def clear_cache():
    """Forget cached SELECT results. Called automatically after every INSERT/UPDATE/DELETE."""
    _fetch_all_cached.clear()


def fetch_all(sql, params=None, cached=True):
    """Run a SELECT and return a list of dictionaries (one per row).
    Results are cached for a minute (pass cached=False for things like password hashes)."""
    params = tuple(params) if params else ()
    return _fetch_all_cached(sql, params) if cached else _run_select(sql, params)


def fetch_one(sql, params=None, cached=True):
    """Run a SELECT and return the first row as a dictionary (or None)."""
    rows = fetch_all(sql, params, cached)
    return rows[0] if rows else None


def execute(sql, params=None):
    """Run INSERT / UPDATE / DELETE. Returns (last_insert_id, affected_rows)."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        conn.commit()
        result = (cur.lastrowid, cur.rowcount)
        cur.close()
        clear_cache()
        return result
    finally:
        conn.close()


def execute_many(sql, rows):
    """Run the same INSERT/UPDATE for many rows inside ONE transaction."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        try:
            cur.executemany(sql, rows)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        count = cur.rowcount
        cur.close()
        clear_cache()
        return count
    finally:
        conn.close()


@contextmanager
def transaction():
    """
    Use for several statements that must succeed or fail together:

        with transaction() as cur:
            cur.execute(...)
            cur.execute(...)
    """
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        yield cur
        conn.commit()
        cur.close()
        clear_cache()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def test_connection():
    """Return (ok, message). Used by check_setup.py and the Settings page."""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT VERSION()")
        version = cur.fetchone()[0]
        cur.close()
        conn.close()
        return True, f"Connected to MySQL {version} (database: {DB_CONFIG['database']})"
    except mysql.connector.Error as err:
        return False, f"{err}"
