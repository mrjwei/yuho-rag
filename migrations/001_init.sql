CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    doc_id TEXT PRIMARY KEY,
    edinet_code TEXT NOT NULL,
    sec_code TEXT NOT NULL,
    company TEXT NOT NULL,
    filer_name TEXT NOT NULL,
    sector TEXT NOT NULL,
    period_start DATE,
    period_end DATE NOT NULL,
    fiscal_year INT NOT NULL,
    source_url TEXT NOT NULL,
    page_count INT,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chunks (
    chunk_id TEXT PRIMARY KEY,
    doc_id TEXT NOT NULL REFERENCES documents ON DELETE CASCADE,
    seq INT NOT NULL,
    section_key TEXT NOT NULL,
    section_title TEXT NOT NULL,
    section_path TEXT[] NOT NULL,
    chunk_type TEXT NOT NULL CHECK (chunk_type IN ('text', 'table')),
    page_from INT NOT NULL,
    page_to INT NOT NULL,
    text TEXT NOT NULL,
    embed_text TEXT NOT NULL,
    chunker_version TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS chunks_doc_idx ON chunks (doc_id);
CREATE INDEX IF NOT EXISTS chunks_section_idx ON chunks (section_key);

CREATE TABLE IF NOT EXISTS chunk_embeddings (
    chunk_id TEXT NOT NULL REFERENCES chunks ON DELETE CASCADE,
    model_name TEXT NOT NULL,
    embedding vector(768) NOT NULL,
    PRIMARY KEY (chunk_id, model_name)
);

CREATE TABLE IF NOT EXISTS query_log (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    endpoint TEXT NOT NULL,
    question TEXT NOT NULL,
    filters JSONB,
    chunk_ids TEXT[],
    refused BOOLEAN,
    latency_ms INT,
    trace_id TEXT
);
