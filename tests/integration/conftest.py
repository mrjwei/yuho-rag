import uuid

import psycopg
import pytest
from psycopg import sql

from yuho_rag import db
from yuho_rag.config import get_settings


@pytest.fixture
def fresh_db(monkeypatch):
    """Create a uniquely-named empty test database, point the app at it, drop it after."""
    base = psycopg.conninfo.make_conninfo(get_settings().database_url)
    admin_url = psycopg.conninfo.make_conninfo(base, dbname="postgres")
    dbname = f"test_{uuid.uuid4().hex[:12]}"

    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(dbname)))

    test_url = psycopg.conninfo.make_conninfo(base, dbname=dbname)
    monkeypatch.setenv("DATABASE_URL", test_url)
    get_settings.cache_clear()  # clear cached settings so it picks up the new DATABASE_URL
    if db.pool is not None:
        db.pool.close()
        db.pool = None

    try:
        yield test_url
    finally:
        if db.pool is not None:
            db.pool.close()
            db.pool = None
        get_settings.cache_clear()
        with psycopg.connect(admin_url, autocommit=True) as conn:
            conn.execute(
                sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(dbname))
            )
