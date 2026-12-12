from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal


@dataclass(frozen=True)
class DocumentMeta:
    """Metadata for a document."""

    doc_id: str            # EDINET docID, e.g. "S100Y4VB"
    edinet_code: str       # "E01777"
    sec_code: str          # "6758"
    company: str           # "sony"
    filer_name: str        # "ソニーグループ株式会社"
    sector: str
    period_start: date
    period_end: date
    fiscal_year: int       # DECISION: = period_end.year  (決算期 convention, e.g. 2026年3月期)
    source_url: str
    path: Path

@dataclass
class Block:
    """Output of the parser, one per text block or table."""

    doc_id: str
    page: int              # 1-based, matches the PDF viewer and "p.21/286"
    bbox: tuple[float, float, float, float]
    kind: Literal["text", "table"]
    text: str              # raw for text; markdown for tables
    seq: int               # reading order within the document

@dataclass
class SectionedBlock(Block):
    """A Block with section information."""

    section_key: str           # canonical, e.g. "business_risks"
    section_title: str         # human-readable, e.g. "事業等のリスク"
    section_path: list[str]    # ["第２【事業の状況】", "３【事業等のリスク】"]

@dataclass
class Chunk:
    chunk_id: str # f"{}doc_id}:{seq:05d}"
    doc_id: str
    seq: int
    section_key: str
    section_title: str
    section_path: list[str]
    chunk_type: Literal["text", "table"]
    page_from: int
    page_to: int
    text: str
    embed_text: str
    chunker_version: str

@dataclass
class Filters:
    sec_codes: list[str] | None = None
    fiscal_years: list[int] | None = None
    section_keys: list[str] | None = None

@dataclass
class RetrievedChunk:
    chunk: Chunk
    company: str
    filer_name: str
    score: float
    rank: int        # 1-based rank in the retrieved list
    sec_code: str = ""
    source_url: str = ""

@dataclass
class Citation:
    n: int           # the [n] in the answer
    chunk_id: str
    company: str
    page_from: int
    page_to: int
    section_title: str
    sec_code: str = ""
    source_url: str = ""

@dataclass
class Answer:
    text: str
    citations: list[Citation]
    refused: bool
    retrieved: list[RetrievedChunk]
    usage: dict      # tokens, latency per stage



