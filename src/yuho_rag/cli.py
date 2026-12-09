import json
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

import typer
import uvicorn

from yuho_rag import db
from yuho_rag.config import REPO_ROOT
from yuho_rag.ingest.manifest import load_manifest
from yuho_rag.ingest.parser import parse_pdf
from yuho_rag.models import DocumentMeta

app = typer.Typer()

PARSED_SUBDIR = "data/interim/parsed"


def selected(metas: list[DocumentMeta], company: str | None = None):
    if not company:
        return metas
    return [m for m in metas if m.company.lower() == company.lower()]

def write_jsonl(out: Path, records: list[dict[str, Any]]):
    out.parent.mkdir(parents=True, exist_ok=True)
    # Write to a temp file then rename, so an interrupted parse never leaves a partial
    # file that the cache check would treat as complete.
    tmp = out.with_suffix(out.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    tmp.replace(out)



def _not_implemented(command: str) -> None:
    typer.echo(f"Error: '{command}' is not implemented yet.", err=True)
    raise typer.Exit(code=1)


@app.command()
def migrate():
    """Run database migrations from migrations/."""
    db.migrate(REPO_ROOT / "migrations")


@app.command()
def parse(company: str | None = None, force: bool = False):
    """PDF → data/interim/parsed/{doc_id}.jsonl (slow; cached)."""
    chosen = selected(load_manifest(), company)
    if company and not chosen:
        typer.echo(f"Error: no company named '{company}' in the manifest.", err=True)
        raise typer.Exit(code=1)
    # Fail fast before the slow loop, but only for docs that will actually be parsed.
    to_parse = [
        m for m in chosen if force or not (REPO_ROOT / PARSED_SUBDIR / f"{m.doc_id}.jsonl").exists()
    ]
    missing = [m for m in to_parse if not m.path.exists()]
    if missing:
        for m in missing:
            typer.echo(f"Error: PDF for {m.company} not found: {m.path}", err=True)
        raise typer.Exit(code=1)
    for meta in chosen:
        out = REPO_ROOT / PARSED_SUBDIR / f"{meta.doc_id}.jsonl"
        if out.exists() and not force:
            typer.echo(f"Cached {meta.company}")
            continue
        t0 = time.perf_counter()
        blocks = parse_pdf(meta)
        write_jsonl(out, [asdict(b) for b in blocks])
        typer.echo(
            f"{meta.company} {len(blocks)} blocks {time.perf_counter() - t0:.0f}s"
        )


@app.command()
def chunk(company: str | None = None):
    """parsed → sectioned → data/interim/chunks/{doc_id}.jsonl"""
    _not_implemented("chunk")


@app.command()
def embed(model: str = "e5", company: str | None = None):
    """chunks JSONL → Postgres (documents, chunks, chunk_embeddings)"""
    _not_implemented("embed")


@app.command()
def ingest(model: str = "e5", force_parse: bool = False):
    """parse + chunk + embed, skipping cached stages"""
    _not_implemented("ingest")


@app.command(name="eval")
def eval_(
    subset: str | None = None,
    model: str = "e5",
    hybrid: bool = False,
    judge: bool = False,
    out: Path = Path("evals/results"),
):
    """Run retrieval/answer evaluation."""
    _not_implemented("eval")


@app.command()
def serve():
    """Start the API server."""
    uvicorn.run("yuho_rag.api.app:app", host="0.0.0.0", port=8000)
