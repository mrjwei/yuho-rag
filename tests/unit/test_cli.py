import json
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
import typer

from yuho_rag import cli
from yuho_rag.models import Block, DocumentMeta


def _meta(doc_id: str, company: str) -> DocumentMeta:
    return DocumentMeta(
        doc_id=doc_id,
        edinet_code="E0",
        sec_code="0000",
        company=company,
        filer_name="テスト株式会社",
        sector="x",
        period_start=date(2025, 4, 1),
        period_end=date(2026, 3, 31),
        fiscal_year=2026,
        source_url="http://example.com",
        path=Path(__file__),  # any existing file; the parser is faked
    )


@pytest.fixture
def metas() -> list[DocumentMeta]:
    return [_meta("D1", "sony"), _meta("D2", "aeon")]


@pytest.fixture
def parse_env(monkeypatch, tmp_path, metas):
    """Redirect REPO_ROOT to tmp_path and replace the slow PDF parser with a fake."""
    calls: list[str] = []

    def fake_parse_pdf(meta: DocumentMeta) -> list[Block]:
        calls.append(meta.doc_id)
        return [Block(meta.doc_id, 1, (0.0, 0.0, 1.0, 1.0), "text", "日本語のテキスト", 0)]

    monkeypatch.setattr(cli, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(cli, "load_manifest", lambda: metas)
    monkeypatch.setattr(cli, "parse_pdf", fake_parse_pdf)
    return calls, tmp_path / "data/interim/parsed"


def test_selected_filters_by_company_case_insensitively(metas):
    assert [m.company for m in cli.selected(metas, "AEON")] == ["aeon"]
    assert cli.selected(metas, "nope") == []


def test_selected_without_filter_returns_all(metas):
    assert cli.selected(metas) == metas


def test_parse_writes_jsonl_to_interim_dir(parse_env):
    calls, out_dir = parse_env
    cli.parse(company="sony", force=False)
    assert calls == ["D1"]
    assert (out_dir / "D1.jsonl").exists()
    assert not (out_dir / "D2.jsonl").exists()


def test_parse_jsonl_content_is_utf8_japanese_and_roundtrips(parse_env):
    _, out_dir = parse_env
    cli.parse(company="sony", force=False)
    raw = (out_dir / "D1.jsonl").read_text(encoding="utf-8")
    assert "日本語のテキスト" in raw  # ensure_ascii=False
    rows = [json.loads(line) for line in raw.splitlines()]
    assert rows == [
        {
            "doc_id": "D1",
            "page": 1,
            "bbox": [0.0, 0.0, 1.0, 1.0],
            "kind": "text",
            "text": "日本語のテキスト",
            "seq": 0,
        }
    ]


def test_parse_skips_cached_file_unless_forced(parse_env):
    calls, out_dir = parse_env
    out_dir.mkdir(parents=True)
    (out_dir / "D1.jsonl").write_text("dummy content", encoding="utf-8")

    cli.parse(company="sony", force=False)
    assert calls == []
    assert (out_dir / "D1.jsonl").read_text(encoding="utf-8") == "dummy content"

    cli.parse(company="sony", force=True)
    assert calls == ["D1"]
    assert (out_dir / "D1.jsonl").read_text(encoding="utf-8") != "dummy content"


def test_parse_without_company_parses_every_document(parse_env):
    calls, _ = parse_env
    cli.parse(company=None, force=False)
    assert calls == ["D1", "D2"]


def test_parse_unknown_company_exits_with_error(parse_env):
    calls, _ = parse_env
    with pytest.raises(typer.Exit) as exc:
        cli.parse(company="nope", force=False)
    assert exc.value.exit_code == 1
    assert calls == []


def test_parse_leaves_no_jsonl_when_parser_fails(parse_env, monkeypatch):
    _, out_dir = parse_env

    def boom(meta):
        raise RuntimeError("corrupt pdf")

    monkeypatch.setattr(cli, "parse_pdf", boom)
    with pytest.raises(RuntimeError):
        cli.parse(company="sony", force=False)
    assert not out_dir.exists() or not list(out_dir.glob("*.jsonl"))


def test_parse_fails_fast_when_a_selected_pdf_is_missing(parse_env, metas, monkeypatch):
    calls, _ = parse_env
    broken = [metas[0], replace(metas[1], path=Path("definitely_missing.pdf"))]
    monkeypatch.setattr(cli, "load_manifest", lambda: broken)
    with pytest.raises(typer.Exit):
        cli.parse(company=None, force=False)
    assert calls == []


def test_parse_uses_cache_even_if_pdf_is_missing(parse_env, metas, monkeypatch):
    calls, out_dir = parse_env
    out_dir.mkdir(parents=True)
    (out_dir / "D2.jsonl").write_text("", encoding="utf-8")
    broken = [metas[0], replace(metas[1], path=Path("definitely_missing.pdf"))]
    monkeypatch.setattr(cli, "load_manifest", lambda: broken)
    cli.parse(company="aeon", force=False)
    assert calls == []
