from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings

DEFAULT_DATA_DIR = Path.home() / ".recruit"


class SearchConfig(BaseModel):
    keywords: list[str] = Field(default_factory=lambda: ["Principal Software Engineer"])
    location: str = "India"
    remote: bool = True


class PreferencesConfig(BaseModel):
    exclude_keywords: list[str] = Field(default_factory=list)


class AppConfig(BaseModel):
    poll_interval_seconds: int = 1800
    score_threshold: int = 75
    daily_tailor_cap: int = 15
    max_jobs_per_discovery_run: int = 50
    max_tailor_per_cycle: int = 10
    linkedin_search_enabled: bool = True
    linkedin_search_interval_hours: int = 2
    linkedin_max_cards_per_run: int = 50
    search: SearchConfig = Field(default_factory=SearchConfig)
    preferences: PreferencesConfig = Field(default_factory=PreferencesConfig)


class EnvSettings(BaseSettings):
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_base_url: str | None = Field(default=None, alias="OPENAI_BASE_URL")
    openai_model: str = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")
    adzuna_app_id: str | None = Field(default=None, alias="ADZUNA_APP_ID")
    adzuna_app_key: str | None = Field(default=None, alias="ADZUNA_APP_KEY")
    adzuna_country: str = Field(default="in", alias="ADZUNA_COUNTRY")
    rapidapi_key: str | None = Field(default=None, alias="RAPIDAPI_KEY")
    smtp_host: str | None = Field(default=None, alias="SMTP_HOST")
    smtp_port: int = Field(default=587, alias="SMTP_PORT")
    smtp_user: str | None = Field(default=None, alias="SMTP_USER")
    smtp_password: str | None = Field(default=None, alias="SMTP_PASSWORD")
    notify_email: str | None = Field(default=None, alias="NOTIFY_EMAIL")

    model_config = {"env_file": ".env", "extra": "ignore"}


class Settings:
    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = Path(data_dir or os.environ.get("RECRUIT_DATA_DIR", DEFAULT_DATA_DIR))
        load_dotenv(self.data_dir / ".env")
        load_dotenv()
        self.env = EnvSettings()
        self.app = self._load_app_config()

    def _load_app_config(self) -> AppConfig:
        path = self.data_dir / "config.yaml"
        if not path.exists():
            return AppConfig()
        with path.open() as f:
            raw: dict[str, Any] = yaml.safe_load(f) or {}
        return AppConfig.model_validate(raw)

    @property
    def db_path(self) -> Path:
        return self.data_dir / "recruit.db"

    @property
    def profile_path(self) -> Path:
        return self.data_dir / "profiles" / "master.json"

    @property
    def linkedin_state_path(self) -> Path:
        return self.data_dir / "data" / "linkedin_storage_state.json"

    @property
    def artifacts_dir(self) -> Path:
        return self.data_dir / "artifacts"

    @property
    def logs_dir(self) -> Path:
        return self.data_dir / "logs"

    def ensure_dirs(self) -> None:
        for d in [
            self.data_dir,
            self.data_dir / "profiles",
            self.data_dir / "data",
            self.artifacts_dir,
            self.logs_dir,
        ]:
            d.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings(data_dir: str | None = None) -> Settings:
    return Settings(Path(data_dir) if data_dir else None)


def reset_settings_cache() -> None:
    get_settings.cache_clear()
