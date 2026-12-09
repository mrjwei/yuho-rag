import json
from pathlib import Path

import pytest

from yuho_rag.config import REPO_ROOT
from yuho_rag.ingest.manifest import load_manifest
from yuho_rag.ingest.parser import parse_pdf
from yuho_rag.models import DocumentMeta

path: Path = REPO_ROOT / "tests/data/manifest.json"

def test_manifest_loads_correct_json_content():
    data = load_manifest(path)
    assert isinstance(data, list)
    assert all(isinstance(item, DocumentMeta) for item in data)
    assert len(data) == 10

def test_load_manifest_raises_when_file_missing(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        load_manifest(tmp_path / "non_exist_manifest.json")


def test_load_manifest_rejects_duplicate_doc_ids(tmp_path: Path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    rows[1]["doc_id"] = rows[0]["doc_id"]
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(rows), encoding="utf-8")

    with pytest.raises(ValueError, match="Duplicate doc_id"):
        load_manifest(manifest_path)


def test_load_manifest_tolerates_missing_document_path(tmp_path: Path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    rows[0]["path"] = "data/raw/missing.pdf"
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(rows), encoding="utf-8")

    docs = load_manifest(manifest_path)
    with pytest.raises(FileNotFoundError, match="does not exist"):
        parse_pdf(docs[0])
