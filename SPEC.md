# Yuho RAG Specification

## Overview
This specification outlines the requirements and design for the Yuho RAG (Retrieval-Augmented Generation) system for retrieving and querying Japanese annual securities reports (有価証券報告書 / Yuho). The system fetches Yuho PDFs via the EDINET API v2, indexes them in PostgreSQL with `pgvector`, and serves grounded, cited answers over an HTTP API.

## Functional Requirements
1. **Data Retrieval**: Fetch the latest Yuho PDFs from the EDINET API v2.
2. **Data Storage**: Store parsed sections, chunks, metadata, and embeddings in a structured schema supporting company/year/section filtering and vector search.
3. **HTTP API**: Provide `/ask` and `/compare` endpoints with OpenAPI docs.
4. **Grounded Q&A with Citations**: Answer questions based on retrieved Yuho passages. Every answer must cite the source company and page number(s), or refuse when evidence is insufficient.
5. **Cross-company Comparison (`/compare`)**: Compare disclosures across multiple companies on a shared topic, with per-company citations.

## Non-Functional Requirements
1. **Retrieval Quality**: Measured primarily by `recall@5` and `MRR` (Mean Reciprocal Rank). `precision@5` and `F1` are tracked as secondary metrics.
2. **Answer Quality**: Measured using a 3-point LLM-as-judge rubric for faithfulness and citation correctness.
3. **Performance**: Warm `p95` latency target of `< 6 s` for `/ask` on a single-instance demo deployment.

## Out of Scope
- User authentication and accounts
- User-initiated PDF uploads
- Frontend / web UI
- XBRL parsing
- Model fine-tuning
