import re
import unicodedata
from typing import Literal, cast

import pymupdf
from pymupdf.table import Table

from yuho_rag.ingest.normaliser import normalise_text
from yuho_rag.models import Block, DocumentMeta

HEADER_MAX_Y = 40
FOOTER_MARGIN = 42  # 842 - 42 = 800 pt on portrait A4; adapts to landscape pages
PATTERNS = [r"^EDINET提出書類", r"^有価証券報告書\s*$", r"^\d+\s*/\s*\d+$"]


def parse_pdf(meta: DocumentMeta) -> list[Block]:
    """Parse a PDF file and return a list of Block objects."""
    if not meta.path.exists():
        raise FileNotFoundError(f"PDF for {meta.doc_id} does not exist: {meta.path}")
    with pymupdf.open(meta.path) as doc:
        blocks: list[Block] = []
        for page_no, page in enumerate(doc.pages(), start=1):
            blocks.extend(parse_page(page, meta.doc_id, page_no, start_seq=len(blocks)))
        return blocks


def parse_page(
    page: pymupdf.Page,
    doc_id: str,
    page_no: int,
    start_seq: int = 0,
) -> list[Block]:
    """Parse a single PDF page into reading-order Block objects."""
    page_height = page.rect.height
    body_rect = pymupdf.Rect(0, HEADER_MAX_Y, page.rect.width, page_height - FOOTER_MARGIN)
    tables = page.find_tables(clip=body_rect).tables  # pyright: ignore[reportOptionalMemberAccess]
    table_mds = [(t, table_to_markdown(t)) for t in tables]
    # Only tables that yield Markdown may suppress overlapping text.
    table_rects = [pymupdf.Rect(t.bbox) for t, md in table_mds if md.strip()]

    items: list[
        tuple[float, float, Literal["text", "table"], str, tuple[float, float, float, float]]
    ] = []

    raw_blocks = cast(
        "list[tuple[float, float, float, float, str, int, int]]", page.get_text("blocks")
    )
    for x0, y0, x1, y1, text, _, btype in raw_blocks:
        if btype != 0:  # ignore images
            continue
        if not text.strip():
            continue
        if is_header_or_footer(y0, y1, text, page_height=page_height):
            continue
        rect = pymupdf.Rect(x0, y0, x1, y1)
        if any(overlap_ratio(rect, t) > 0.6 for t in table_rects):
            continue
        text = normalise_text(text)
        if not text:
            continue
        items.append((y0, x0, "text", text, (x0, y0, x1, y1)))

    for t, md in table_mds:
        if md.strip():
            bbox = tuple(t.bbox)
            items.append((bbox[1], bbox[0], "table", md, bbox))

    blocks: list[Block] = []
    for offset, (_, _, kind, text, bbox) in enumerate(sorted(items, key=lambda x: (x[0], x[1]))):
        blocks.append(
            Block(
                doc_id=doc_id,
                page=page_no,
                bbox=bbox,
                kind=kind,
                text=text,
                seq=start_seq + offset,
            )
        )
    return blocks


def is_header_or_footer(
    y0: float,
    y1: float,
    text: str,
    page_height: float = 842.0,
) -> bool:
    """Check if a text block is likely a header or footer."""
    if y1 <= HEADER_MAX_Y or y0 >= page_height - FOOTER_MARGIN:
        stripped = unicodedata.normalize("NFKC", text).strip()
        for pattern in PATTERNS:
            if re.search(pattern, stripped):
                return True
    return False


def overlap_ratio(rect1: pymupdf.Rect, rect2: pymupdf.Rect) -> float:
    """
    Calculate the overlap ratio of two rectangles.
    rect1: text block
    rect2: table
    return: overlap area / text block area
    """
    inter = rect1 & rect2
    if inter.is_empty:
        return 0.0
    area = rect1.get_area()
    if area <= 0:
        return 0.0
    return inter.get_area() / area


def _clean_cell(cell: str | None) -> str:
    """Flatten a table cell: line breaks vanish between CJK, become a space between ASCII."""
    text = unicodedata.normalize("NFKC", cell or "")
    text = re.sub(r"(?<=[\x21-\x7e])[ \t]*[\r\n]+[ \t]*(?=[\x21-\x7e])", " ", text)
    return re.sub(r"[\r\n\t]", "", text).strip()


def table_to_markdown(table: Table) -> str:
    """Convert a table to markdown format."""
    rows = table.extract()
    if not rows:
        return ""

    # Replace None with "" and strip internal \n / \t
    rows = [[_clean_cell(cell) for cell in row] for row in rows]

    # Pad ragged rows so every row has the same number of columns
    width = max(len(row) for row in rows)
    rows = [row + [""] * (width - len(row)) for row in rows]

    # Drop fully empty rows
    rows = [row for row in rows if any(cell for cell in row)]
    if not rows:
        return ""

    # Drop fully empty columns
    num_cols = width
    keep_cols = [c for c in range(num_cols) if any(row[c] for row in rows)]
    if not keep_cols:
        return ""
    rows = [[row[c] for c in keep_cols] for row in rows]

    # Escape any literal | inside cells
    rows = [[cell.replace("|", "\\|") for cell in row] for row in rows]

    # Markdown generation (header + separator + body)
    header = "| " + " | ".join(rows[0]) + " |"
    separator = "| " + " | ".join("---" for _ in rows[0]) + " |"
    body = ["| " + " | ".join(row) + " |" for row in rows[1:]]
    return "\n".join([header, separator, *body])
