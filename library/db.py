"""Database access layer.

A tiny wrapper around psycopg2's connection pool. We deliberately use
plain SQL (no ORM) so every query is visible and easy to reason about.
"""
import os

import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool
from contextlib import contextmanager

_pool = None


def init_pool():
    """Create the connection pool once, at application start-up."""
    global _pool
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        raise RuntimeError("DATABASE_URL environment variable is not set")
    _pool = ThreadedConnectionPool(minconn=1, maxconn=10, dsn=dsn)


@contextmanager
def get_cursor(commit=False):
    """Hand out a cursor from a pooled connection.

    Rows come back as dicts (RealDictCursor) so they serialise straight
    to JSON. On any exception we roll back; otherwise we commit when
    asked. The connection is always returned to the pool.
    """
    conn = _pool.getconn()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        _pool.putconn(conn)
