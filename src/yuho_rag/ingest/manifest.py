import json
from datetime import date
from pathlib import Path

from yuho_rag.config import REPO_ROOT
from yuho_rag.models import DocumentMeta


def load_manifest(path: Path = REPO_ROOT / "data/raw/manifest.json") -> list[DocumentMeta]:
    """Load the manifest file and return a list of DocumentMeta objects."""
    rows = json.loads(path.read_text(encoding="utf-8"))
    docs = []
    seen_doc_ids: set[str] = set()
    for r in rows:
        doc_id = r["doc_id"]
        if doc_id in seen_doc_ids:
            raise ValueError(f"Duplicate doc_id in manifest: {doc_id}")
        seen_doc_ids.add(doc_id)

        period_end = date.fromisoformat(r["period_end"])
        raw_path = Path(r["path"])
        document_path = raw_path if raw_path.is_absolute() else REPO_ROOT / raw_path
        if not document_path.exists():
            raise FileNotFoundError(f"Manifest path for {doc_id} does not exist: {document_path}")
        docs.append(DocumentMeta(
            doc_id=doc_id,
            edinet_code=r["edinet_code"],
            sec_code=r["sec_code"],
            company=r["name"],
            filer_name=r["filer_name"],
            sector=r["sector"],
            period_start=date.fromisoformat(r["period_start"]),
            period_end=period_end,
            fiscal_year=period_end.year,
            source_url=r["source"],
            path=document_path,
        ))
    return docs
