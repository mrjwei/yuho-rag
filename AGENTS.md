# AGENTS.md

Repository-specific guidelines and code review rules for `yuho-rag` (used by the `code-review` skill and coding agents).
Consult [SPEC.md](SPEC.md) for product scope and [DECISIONS.md](DECISIONS.md) for architectural rationale.

## Local Verification Checks

Run these fast checks when reviewing changes (skip formatting/import nitpicks already enforced by `ruff`):

- **Lint**: `uv run ruff check .` (line length 100; rules `E`, `F`, `I`, `B`, `UP`, `SIM`)
- **Typecheck**: `uv run pyright`
- **Unit tests**: `uv run pytest` (default `addopts` excludes `integration`)
- **Integration tests** (when `migrations/`, `db.py`, or SQL/ingestion queries change and local Postgres is up): `uv run pytest -m integration`

## Repo-Specific Review Rules

### 1. Paths & Configuration
- **Anchor repo-relative paths to `REPO_ROOT`**: Default paths to repo files (`migrations/`, `.env`, `data/raw/manifest.json`, `data/interim/...`) should resolve from `yuho_rag.config.REPO_ROOT`, not bare relative `Path(...)` that break when the CLI or tests run from another working directory.
- **Settings & secrets**: Read configuration through `get_settings()` (`pydantic-settings`), keep secrets as `SecretStr`, and never log raw secret values or commit `.env`, `data/raw/.cache/`, or `data/interim/`.

### 2. Domain & Data Invariants
- **`fiscal_year` convention**: `fiscal_year = period_end.year` (決算期 convention, e.g., 2026年3月期 → `2026`). Do not switch to Japanese FY start-year (`年度`); any query-side `年度` phrasing must be mapped explicitly.
- **1-based page numbers**: `Block.page`, `Chunk.page_from`, `Chunk.page_to`, and `Citation` page fields are **1-based** to match PDF viewers and EDINET page labels. Flag any 0-based page indexing.
- **IDs & ordering**: `Chunk.chunk_id` follows `f"{doc_id}:{seq:05d}"`. `Block.seq` and `Chunk.seq` must be monotonic in reading order within each document.
- **Model ↔ schema parity**: Keep dataclasses in `src/yuho_rag/models.py` aligned with `migrations/*.sql` (e.g., `chunk_type` constrained to `('text', 'table')`, `section_path TEXT[]`, `embedding vector(768)`).

### 3. Database, Migrations & pgvector
- **Migrations**: New schema changes go in a new numbered SQL file (`migrations/002_*.sql`, etc.) with idempotent DDL (`IF NOT EXISTS`). Do not mutate already-applied migrations.
- **Model-scoped embeddings**: `chunk_embeddings` is keyed by `(chunk_id, model_name)` with `vector(768)` and `ON DELETE CASCADE` from `documents` → `chunks` → `chunk_embeddings`. Vector queries must always filter by `model_name` so `e5` and `ruri` vectors are never mixed.
- **Pre-migration pool safety**: Keep `register_vector` tolerant of fresh databases where `CREATE EXTENSION vector` has not run yet (`contextlib.suppress(psycopg.ProgrammingError)`).
- **Exact search in v1**: Exact `pgvector` scan (no HNSW/IVFFlat index) is intentional for the ~8k-chunk v1 corpus (see `DECISIONS.md`); do not flag missing ANN indexes.
- **SQL safety**: Always use parameterized `psycopg` queries for values and `psycopg.sql.Identifier` for dynamic identifiers—never interpolate variables into SQL strings.

### 4. PDF Parsing & Ingestion Pipeline
- **Stage separation**: Keep `parse`, `chunk`, and `embed` as distinct, cacheable stages using `data/interim/` so slow PDF parsing is not re-run unnecessarily.
- **Page geometry**: Layout heuristics (header/footer bands, table overlap) must use `page.rect.height` / `page.rect.width` rather than hardcoded portrait A4 constants.
- **Japanese text & Markdown tables**: Always read/write UTF-8 (`encoding="utf-8"`, `ensure_ascii=False` for JSONL) so Japanese text is preserved cleanly, and escape literal `|` inside Markdown table cells.

### 5. Grounded Q&A, Citations & Scope
- **Mandatory grounding**: Every `/ask` and `/compare` response must cite the source company and 1-based page number(s) backed by retrieved chunks, or explicitly refuse when evidence is insufficient.
- **Scope guardrails**: Flag features listed under `SPEC.md` → *Out of Scope* (user auth/accounts, PDF uploads, frontend UI, XBRL parsing, model fine-tuning) unless `SPEC.md` is intentionally updated.

### 6. Testing & Decision Records
- **Unit tests (`tests/unit/`)**: Must run fast and offline with no Postgres, Bedrock, or network calls. Tests constructing `Settings` must clear env vars and pass `_env_file=None`.
- **Integration tests (`tests/integration/`)**: Must be marked `@pytest.mark.integration` and use the `fresh_db` fixture (clearing `get_settings.cache_clear()` and resetting `db.pool`) so tests never pollute the dev database.
- **Decision log**: Non-trivial architectural, schema, or modeling decisions should add an entry at the top of `DECISIONS.md` (`Context` / `Decision` / `Why` / `Revisit if`).
