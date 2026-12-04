"""Environment-backed process configuration."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validated runtime settings with offline-safe defaults."""

    model_config = SettingsConfigDict(env_prefix="YUBI_", extra="ignore")

    database_url: str = "sqlite+aiosqlite:///./yubiverify.db"
    policy_path: Path = Path("policies/policy.v1.yaml")
    dnc_path: Path = Path("data/dnc_list.txt")
    queue_shards: int = Field(default=4, ge=1, le=64)
    queue_capacity: int = Field(default=256, ge=1, le=10000)
    worker_count: int = Field(default=4, ge=1, le=64)
    reorder_window: int = Field(default=8, ge=0, le=1000)
    call_state_ttl_seconds: int = Field(default=3600, ge=30)
    judge_budget: int = Field(default=100, ge=0)
    judge_timeout_seconds: float = Field(default=2.0, gt=0, le=60)
    canary_rate: float = Field(default=0.01, ge=0, le=1)
    canary_window: int = Field(default=500, ge=10)
    canary_slo: float = Field(default=0.95, gt=0, le=1)
    use_external_judge: bool = False
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-3-5-haiku-latest"
    log_level: str = "INFO"

    @property
    def external_judge_enabled(self) -> bool:
        """Return true only when explicitly enabled and credentials are present."""
        return self.use_external_judge and bool(self.anthropic_api_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process settings singleton."""
    return Settings()
