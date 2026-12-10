import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from yuho_rag.models import Block, Chunk


def write_jsonl(out: Path, records: list[dict[str, Any]]) -> None:
    """Write a list of dicts to a JSONL file, creating parent dirs if needed."""
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    tmp.replace(out)

def read_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    """Read a JSONL file and yield each line as a dict."""
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():  # skip empty lines
                yield json.loads(line)

def load_blocks(path: Path) -> list[Block]:
    """Load a list of Block objects from a JSONL file."""
    return [Block(**{**r, "bbox": tuple(r["bbox"])}) for r in read_jsonl(path)]

def load_chunks(path: Path) -> list[Chunk]:
    return [Chunk(**r) for r in read_jsonl(path)]
