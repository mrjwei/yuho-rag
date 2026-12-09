from datetime import date
from types import SimpleNamespace
from typing import cast

import pymupdf
import pytest
from pymupdf.table import Table

from yuho_rag.config import REPO_ROOT
from yuho_rag.ingest.parser import (
    is_header_or_footer,
    overlap_ratio,
    parse_page,
    parse_pdf,
    table_to_markdown,
)
from yuho_rag.models import Block, DocumentMeta

SAMPLE_PDF = REPO_ROOT / "tests/data/sample.pdf"
A4_HEIGHT = 842.0


@pytest.fixture(scope="module")
def doc():
    with pymupdf.open(SAMPLE_PDF) as src, pymupdf.open() as out:
        out.insert_pdf(src, from_page=0, to_page=2)  # first 3 pages of the sample PDF
        yield out


@pytest.fixture(scope="module")
def page2_blocks(doc) -> list[Block]:
    """Page 2 holds the 主要な経営指標等 table (find_tables is slow, so parse once)."""
    return parse_page(doc[1], "test_id", 2)


@pytest.fixture(scope="module")
def page1_blocks(doc) -> list[Block]:
    return parse_page(doc[0], "test_id", 1)


# --- parse_page -------------------------------------------------------------


def test_parse_page_returns_blocks_with_correct_fields(page2_blocks):
    assert page2_blocks
    for b in page2_blocks:
        assert b.doc_id == "test_id"
        assert b.page == 2
        assert b.kind in ("text", "table")
        assert b.text.strip()
        x0, y0, x1, y1 = b.bbox
        assert x0 < x1 and y0 < y1


def test_parse_page_strips_header_and_footer(page1_blocks, page2_blocks):
    for blocks in (page1_blocks, page2_blocks):
        joined = "\n".join(b.text for b in blocks)
        assert "EDINET提出書類" not in joined
        assert "/328" not in joined


def test_parse_page_emits_single_table_block_on_page_2(page2_blocks):
    tables = [b for b in page2_blocks if b.kind == "table"]
    assert len(tables) == 1
    assert "6,075,887" in tables[0].text  # 連結経常収益 for FY2021


def test_parse_page_drops_text_blocks_duplicating_table(page2_blocks):
    text = "\n".join(b.text for b in page2_blocks if b.kind == "text")
    assert "6,075,887" not in text
    assert "連結経常収益" not in text


def test_parse_page_keeps_text_outside_table(page2_blocks):
    text = "\n".join(b.text for b in page2_blocks if b.kind == "text")
    assert "第1【企業の概況】" in text
    assert "(注)" in text  # footnote sits below the table


def test_parse_page_is_in_reading_order(page2_blocks):
    assert [b.seq for b in page2_blocks] == list(range(len(page2_blocks)))
    ys = [b.bbox[1] for b in page2_blocks]
    assert ys == sorted(ys)
    # heading precedes the table, footnote follows it
    kinds_text = [(b.kind, b.text) for b in page2_blocks]
    table_idx = next(i for i, (k, _) in enumerate(kinds_text) if k == "table")
    heading_idx = next(i for i, (_, t) in enumerate(kinds_text) if "主要な経営指標等" in t)
    note_idx = next(i for i, (_, t) in enumerate(kinds_text) if "(注)" in t)
    assert heading_idx < table_idx < note_idx


def test_parse_page_respects_start_seq(doc):
    blocks = parse_page(doc[0], "test_id", 1, start_seq=100)
    assert blocks[0].seq == 100
    assert [b.seq for b in blocks] == list(range(100, 100 + len(blocks)))


def test_parse_page_numbers_are_one_based(page1_blocks):
    assert {b.page for b in page1_blocks} == {1}


# --- parse_pdf --------------------------------------------------------------


def test_parse_pdf_seq_is_monotonic_across_pages(tmp_path):
    # Build a 3-page PDF so the test stays fast (find_tables on 328 pages is ~100 s).
    small = tmp_path / "small.pdf"
    with pymupdf.open(SAMPLE_PDF) as src, pymupdf.open() as out:
        out.insert_pdf(src, from_page=0, to_page=2)
        out.save(small)
    meta = DocumentMeta(
        doc_id="small",
        edinet_code="E0",
        sec_code="0000",
        company="test",
        filer_name="テスト",
        sector="x",
        period_start=date(2025, 4, 1),
        period_end=date(2026, 3, 31),
        fiscal_year=2026,
        source_url="http://example.com",
        path=small,
    )
    blocks = parse_pdf(meta)
    assert [b.seq for b in blocks] == list(range(len(blocks)))
    assert [b.page for b in blocks] == sorted(b.page for b in blocks)
    assert {b.page for b in blocks} == {1, 2, 3}


# --- is_header_or_footer ----------------------------------------------------


@pytest.mark.parametrize(
    "text",
    ["EDINET提出書類\n株式会社テスト(E00000)", "有価証券報告書\n", "有価証券報告書  ", "  2/328\n"],
)
def test_header_band_and_footer_band_matching_patterns(text):
    assert is_header_or_footer(y0=4, y1=24, text=text, page_height=A4_HEIGHT)  # header
    assert is_header_or_footer(y0=812, y1=820, text=text, page_height=A4_HEIGHT)  # footer


def test_pattern_in_body_is_kept():
    # A body paragraph that happens to equal a header string must survive.
    assert not is_header_or_footer(y0=300, y1=320, text="有価証券報告書\n", page_height=A4_HEIGHT)
    assert not is_header_or_footer(y0=300, y1=320, text="12/34", page_height=A4_HEIGHT)


def test_non_matching_text_in_margin_is_kept():
    assert not is_header_or_footer(y0=4, y1=24, text="第一部【企業情報】", page_height=A4_HEIGHT)
    assert not is_header_or_footer(y0=812, y1=820, text="注記事項", page_height=A4_HEIGHT)


def test_header_boundary():
    assert is_header_or_footer(y0=4, y1=40, text="有価証券報告書", page_height=A4_HEIGHT)
    assert not is_header_or_footer(y0=4, y1=41, text="有価証券報告書", page_height=A4_HEIGHT)


def test_footer_boundary_uses_page_height():
    # footer band starts at page_height - 42
    assert is_header_or_footer(y0=800, y1=812, text="1/10", page_height=A4_HEIGHT)
    assert not is_header_or_footer(y0=799, y1=811, text="1/10", page_height=A4_HEIGHT)
    # landscape page (height 595): same y0=800 is off-page, but y0=553 is in the footer band
    assert is_header_or_footer(y0=553, y1=565, text="1/10", page_height=595.0)
    assert not is_header_or_footer(y0=500, y1=512, text="1/10", page_height=595.0)


# --- overlap_ratio ----------------------------------------------------------


def test_overlap_ratio_full_containment_is_one():
    assert overlap_ratio(pymupdf.Rect(10, 10, 20, 20), pymupdf.Rect(0, 0, 100, 100)) == 1.0


def test_overlap_ratio_disjoint_is_zero():
    assert overlap_ratio(pymupdf.Rect(0, 0, 10, 10), pymupdf.Rect(50, 50, 60, 60)) == 0.0


def test_overlap_ratio_partial_is_fraction_of_first_rect():
    # text block 10x10, half of it inside the table
    ratio = overlap_ratio(pymupdf.Rect(0, 0, 10, 10), pymupdf.Rect(5, 0, 100, 100))
    assert ratio == pytest.approx(0.5)


def test_overlap_ratio_is_relative_to_text_block_not_table():
    small, big = pymupdf.Rect(0, 0, 10, 10), pymupdf.Rect(0, 0, 100, 100)
    assert overlap_ratio(small, big) == 1.0
    assert overlap_ratio(big, small) == pytest.approx(0.01)


def test_overlap_ratio_touching_edges_is_zero():
    assert overlap_ratio(pymupdf.Rect(0, 0, 10, 10), pymupdf.Rect(10, 0, 20, 10)) == 0.0


def test_overlap_ratio_zero_area_rect_is_zero():
    assert overlap_ratio(pymupdf.Rect(5, 5, 5, 5), pymupdf.Rect(0, 0, 10, 10)) == 0.0


# --- table_to_markdown ------------------------------------------------------


def _table(rows):
    return cast(Table, SimpleNamespace(extract=lambda: rows))


def test_table_to_markdown_basic():
    md = table_to_markdown(_table([["項目", "金額"], ["売上", "100"], ["利益", "△5"]]))
    assert md == "| 項目 | 金額 |\n| --- | --- |\n| 売上 | 100 |\n| 利益 | △5 |"


def test_table_to_markdown_empty_table_returns_empty_string():
    assert table_to_markdown(_table([])) == ""
    assert table_to_markdown(_table([[None, ""], ["", None]])) == ""


def test_table_to_markdown_none_cells_become_empty():
    md = table_to_markdown(_table([["a", "b"], ["x", None]]))
    assert md.splitlines()[-1] == "| x |  |"


def test_table_to_markdown_removes_wrapped_newlines_in_cells():
    md = table_to_markdown(_table([["h1", "h2"], ["当社株主に帰属する当期純利益（損\n失）", "1"]]))
    assert "当社株主に帰属する当期純利益(損失)" in md  # NFKC folds the full-width parens


def test_table_to_markdown_applies_nfkc():
    md = table_to_markdown(_table([["年", "x"], ["２０２６年３月", "１,０００"]]))
    assert "2026年3月" in md and "1,000" in md


def test_table_to_markdown_drops_empty_rows_and_columns():
    rows = [["a", None, "b"], [None, None, None], ["c", "", "d"]]
    assert table_to_markdown(_table(rows)) == "| a | b |\n| --- | --- |\n| c | d |"


def test_table_to_markdown_escapes_pipes():
    md = table_to_markdown(_table([["a|b", "c"], ["1", "2"]]))
    assert md.splitlines()[0] == "| a\\|b | c |"


def test_table_to_markdown_keeps_triangle_negative_marker():
    md = table_to_markdown(_table([["x", "y"], ["損益", "△326,865"]]))
    assert "△326,865" in md
