from dataclasses import FrozenInstanceError
from datetime import date
from pathlib import Path

import pytest

from yuho_rag.models import Block, DocumentMeta, SectionedBlock


def test_mutating_document_meta_raises():
    meta = DocumentMeta(
        doc_id="doc1",
        edinet_code="",
        sec_code="1234",
        company="Company A",
        filer_name="Company A Filer",
        sector="Technology",
        period_start=date(2023, 1, 1),
        period_end=date(2023, 12, 31),
        fiscal_year=2023,
        source_url="https://example.com/doc1",
        path=Path("/path/to/doc1"),
    )
    with pytest.raises(FrozenInstanceError):
        meta.doc_id = "doc2"  # type: ignore[misc]


def test_sectioned_block_inherits_block():
    block = SectionedBlock(
        doc_id="doc1",
        page=1,
        bbox=(0.0, 0.0, 100.0, 100.0),
        kind="text",
        text="Sample text",
        seq=1,
        section_key="section1",
        section_title="Section 1",
        section_path=["Section 1"],
    )
    assert isinstance(block, Block)
    assert block.section_key == "section1"
    assert block.section_title == "Section 1"
    assert block.section_path == ["Section 1"]
