"""Application settings, read from environment variables (and a local .env file).

Secrets (database password, AI API key) are only ever read here, on the server.
They are never returned by any endpoint.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


def _int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"Environment variable {name} must be an integer, got {raw!r}") from exc


def _float(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise RuntimeError(f"Environment variable {name} must be a number, got {raw!r}") from exc


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "on"}


def _list(name: str, default: str) -> list[str]:
    raw = os.getenv(name, default)
    return [item.strip().rstrip("/") for item in raw.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", "").strip())

    ai_api_key: str = field(default_factory=lambda: os.getenv("AI_API_KEY", "").strip())
    ai_model: str = field(default_factory=lambda: os.getenv("AI_MODEL", "").strip())
    ai_base_url: str = field(default_factory=lambda: os.getenv("AI_BASE_URL", "").strip().rstrip("/"))
    ai_timeout_seconds: float = field(default_factory=lambda: _float("AI_TIMEOUT_SECONDS", 60.0))
    ai_max_retries: int = field(default_factory=lambda: _int("AI_MAX_RETRIES", 1))
    ai_json_mode: bool = field(default_factory=lambda: _bool("AI_JSON_MODE", True))
    ai_temperature: float = field(default_factory=lambda: _float("AI_TEMPERATURE", 0.1))

    cors_origins: list[str] = field(default_factory=lambda: _list("CORS_ORIGINS", "http://localhost:5173"))

    max_request_chars: int = field(default_factory=lambda: _int("MAX_REQUEST_CHARS", 8000))
    min_request_chars: int = field(default_factory=lambda: _int("MIN_REQUEST_CHARS", 10))
    max_body_bytes: int = field(default_factory=lambda: _int("MAX_BODY_BYTES", 256 * 1024))
    rate_limit_per_minute: int = field(default_factory=lambda: _int("RATE_LIMIT_PER_MINUTE", 20))
    auto_save_analyses: bool = field(default_factory=lambda: _bool("AUTO_SAVE_ANALYSES", True))
    pdf_font_path: str = field(default_factory=lambda: os.getenv("PDF_FONT_PATH", "").strip())

    @property
    def ai_configured(self) -> bool:
        return bool(self.ai_api_key and self.ai_model and self.ai_base_url)

    @property
    def missing_ai_settings(self) -> list[str]:
        missing = []
        if not self.ai_api_key:
            missing.append("AI_API_KEY")
        if not self.ai_model:
            missing.append("AI_MODEL")
        if not self.ai_base_url:
            missing.append("AI_BASE_URL")
        return missing


@lru_cache
def get_settings() -> Settings:
    return Settings()
