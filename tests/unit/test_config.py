import pytest
from pydantic import ValidationError

from yuho_rag.config import Settings


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    """Keep shell env vars from satisfying required fields; every test passes _env_file=None."""
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)

def test_missing_database_url_raises():
    with pytest.raises(ValidationError, match="database_url"):
        Settings(_env_file=None, api_key="dummy")

def test_missing_api_key_raises():
    with pytest.raises(ValidationError, match="api_key"):
        Settings(_env_file=None, database_url="postgres://localhost/test")

def test_defaults():
    settings = Settings(_env_file=None, database_url="postgres://localhost/test", api_key="dummy")
    assert settings.embed_model == "e5"
    assert settings.top_k == 8
    assert settings.aws_region == "ap-southeast-2"
    assert settings.bedrock_model_id == ""
    assert settings.judge_model_id == ""
    assert settings.langfuse_public_key == ""
    assert settings.langfuse_secret_key.get_secret_value() == ""
    assert settings.langfuse_host == "https://cloud.langfuse.com"
