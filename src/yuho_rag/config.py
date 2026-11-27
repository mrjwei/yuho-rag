from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr, model_validator  # noqa: F401
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")
    database_url: str
    embed_model: Literal["e5", "ruri"] = "e5"
    top_k: int = 8
    aws_region: str = "ap-southeast-2"
    bedrock_model_id: str = ""
    judge_model_id: str = ""
    api_key: SecretStr
    langfuse_public_key: str = ""
    langfuse_secret_key: SecretStr = SecretStr("")
    langfuse_host: str = "https://cloud.langfuse.com"

    # @model_validator(mode="after")
    # def check_model_ids(self) -> "Settings":
    #     """Fail at startup rather than at first Bedrock call if model IDs are unset."""
    #     missing = [
    #         name for name in ("bedrock_model_id", "judge_model_id") if not getattr(self, name)
    #     ]
    #     if missing:
    #         raise ValueError(f"Missing required setting(s): {', '.join(missing)}")
    #     return self

@lru_cache
def get_settings() -> Settings:
    """Get application settings."""
    return Settings()
