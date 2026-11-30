import psycopg
import pytest

from yuho_rag.config import REPO_ROOT
from yuho_rag.db import migrate

pytestmark = pytest.mark.integration

EXPECTED_TABLES = {"documents", "chunks", "chunk_embeddings", "query_log", "migrations"}


def test_migrate_creates_tables_and_vector_extension(fresh_db, capsys):
    migrate(REPO_ROOT / "migrations")
    out = capsys.readouterr().out
    assert "applied 001_init" in out

    with psycopg.connect(fresh_db) as conn:
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
            )
        }
        ext = conn.execute(
            "SELECT extname FROM pg_extension WHERE extname = 'vector'"
        ).fetchone()

    assert EXPECTED_TABLES.issubset(tables)
    assert ext is not None


def test_migrate_is_idempotent(fresh_db, capsys):
    migrate(REPO_ROOT / "migrations")
    capsys.readouterr()

    migrate(REPO_ROOT / "migrations")
    assert capsys.readouterr().out == ""

    with psycopg.connect(fresh_db) as conn:
        versions = [row[0] for row in conn.execute("SELECT version FROM migrations")]

    assert versions == ["001_init"]
