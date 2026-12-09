# Architecture & Engineering Decisions

Newest entries at top.

## 2026-12-09 — Phase 1: parser and normaliser design
**Context:** Filings repeat an EDINET header/footer on every page, duplicate table content in the text stream, hard-wrap Japanese mid-word, and `find_tables()` costs ~50 s per filing (Sony) to ~100 s (MUFG).
**Decision:** Parse with `page.get_text("blocks")` plus `find_tables()`. Drop header/footer blocks by band (y ≤ 40 pt, or y0 ≥ page height − 42 pt) AND a regex match, so body text that equals a header string survives. Drop text blocks that overlap a table bbox by more than 0.6 of their own area. Render tables as NFKC-normalised Markdown with `|` escaped. Sort by `(y0, x0)`. Cache each filing as `data/interim/parsed/{doc_id}.jsonl`, written via temp file + rename. The normaliser joins wrapped lines without a space around CJK, detects list markers before NFKC, and treats `3.5` at line start as a number, not a list marker.
**Why:** `"dict"` mode is more verbose than we need, and plain `get_text()` loses the positions that header stripping and table de-duplication depend on. Requiring both position and pattern avoids deleting real content. The atomic write stops an interrupted parse from being served as a complete cache.
**Revisit if:** Tables spanning two pages lose their header row and hurt retrieval evals (known limitation, one table block per page), or a company's header band differs from the 40 pt / 42 pt measurements.

## 2026-11-30 — Phase 0 infrastructure & boilerplate (`docker-compose.yml`, `config.py`, `db.py`, `cli.py`, tests)
**Context:** Phase 0 requires local Postgres + pgvector, typed env configuration, connection pooling/migrations, a Typer CLI skeleton, and unit/integration test scaffolding.
**Decision:** Use `pgvector/pgvector:pg17` in Docker Compose, `pydantic-settings` anchored to `REPO_ROOT / ".env"`, `psycopg_pool.ConnectionPool` with `contextlib.suppress(psycopg.ProgrammingError)` on `register_vector` for pre-migration connections, and Typer subcommands (`migrate`, `parse`, `chunk`, `embed`, `ingest`, `eval`, `serve`).
**Why:** Keeps local/CI/Aurora environments consistent, avoids failing on a fresh DB before `CREATE EXTENSION vector` runs, and separates slow pipeline stages (`parse` / `chunk` / `embed`) for stage caching.
**Revisit if:** Pooling needs async I/O (`AsyncConnectionPool`) under FastAPI load or migrations grow complex enough to warrant Alembic.

## 2026-11-30 — Schema: `chunk_embeddings` keyed by `(chunk_id, model_name)`
**Context:** Experiment A compares two 768-dim embedding models (`e5-base` and `Ruri v3-310m`) over the same corpus.
**Decision:** Store embeddings in a separate `chunk_embeddings(chunk_id, model_name, embedding vector(768))` table with `ON DELETE CASCADE` from `documents` → `chunks` → `chunk_embeddings`.
**Why:** Allows A/B testing embedding models without duplicating chunk text/metadata, and makes document re-ingestion atomic via cascade delete.
**Revisit if:** We add an embedding model with a different dimensionality (e.g., 1024 or 1536), which would require a separate column or table.

## 2026-11-30 — `fiscal_year = period_end.year` (決算期 convention)
**Context:** Japanese filings use two naming conventions—for example, Sony's year ending March 2026 is called `2025年度` in some contexts and `2026年3月期` in most Japanese financial reporting.
**Decision:** Define `fiscal_year` as `period_end.year` (決算期 convention, so March 2026 → `2026`).
**Why:** Consistent across companies with different fiscal year-ends (e.g., Feb, Mar, Aug) and matches EDINET `period_end` directly. Note: queries mentioning `2025年度` will need explicit mapping in the query parser.
**Revisit if:** User queries overwhelmingly assume Japanese FY start-year (`年度`) semantics without mapping.

## 2026-11-30 — Use one Postgres for metadata and vectors, exact search in v1
**Context:** Need filtering by company/year/section plus vector similarity search.
**Decision:** Postgres 17 + `pgvector` with exact search (no HNSW/IVFFlat index) for v1.
**Why:** ~8k chunks across 10 filings → exact scan takes milliseconds; a single SQL query combines metadata filters and vector ranking with perfect recall and no extra vector-DB service.
**Revisit if:** Corpus grows past ~200k chunks or p95 retrieval latency exceeds 200 ms.

## 2026-11-30 — Trimmed scope in `SPEC.md`
**Context:** Initial `SPEC.md` promised a frontend UI, visualization tools, and high-concurrency scaling that will not be built in v1.
**Decision:** Scope v1 to an HTTP API (`/ask`, `/compare`) with mandatory company + page citations, single-instance warm latency target (`p95 < 6 s`), and an explicit "Out of Scope" list (auth, uploads, frontend, XBRL, fine-tuning).
**Why:** Keeps written scope honest and aligned with what is actually built and evaluated.
**Revisit if:** Moving beyond the single-instance portfolio demo to a multi-user product.
