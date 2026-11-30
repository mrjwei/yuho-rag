from pathlib import Path

import typer
import uvicorn

from yuho_rag import db
from yuho_rag.config import REPO_ROOT

app = typer.Typer()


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
    _not_implemented("parse")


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
