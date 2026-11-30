import contextlib
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector
from psycopg_pool import ConnectionPool

from .config import get_settings

pool: ConnectionPool | None = None


def _configure(conn: psycopg.Connection) -> None:
    """Register pgvector types, tolerating databases where the extension is not installed yet."""
    # 'vector type not found in the database': CREATE EXTENSION vector
    # has not run yet (migrations do it), so there is nothing to register.
    with contextlib.suppress(psycopg.ProgrammingError):
        register_vector(conn)


def get_pool() -> ConnectionPool:
    """Get a connection pool to the database."""
    global pool
    if pool is None:
        settings = get_settings()
        pool = ConnectionPool(
            settings.database_url, min_size=1, max_size=5, open=True, configure=_configure
        )
    return pool

def migrate(migrations_dir: Path = Path("migrations")) -> None:
    """Run database migrations."""
    with get_pool().connection() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS migrations "
            "(version TEXT PRIMARY KEY, applied_at TIMESTAMPTZ DEFAULT now())"
        )
        applied = {row[0] for row in conn.execute("SELECT version FROM migrations")}
        for f in sorted(migrations_dir.glob("*.sql")):
            if f.stem in applied:
                continue
            with conn.transaction():
                sql = f.read_text()
                conn.execute(sql)
                conn.execute("INSERT INTO migrations (version) VALUES (%s)", (f.stem,))
            print("applied", f.stem)
