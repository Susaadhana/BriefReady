"""Request bodies accepted by the API."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.config import get_settings
from app.schemas.response import ProjectAnalysis
from app.utils.validators import clean_text, validate_project_request


class AnalyzeRequest(BaseModel):
    """Body sent by src/services/analysisService.ts: {"request": "..."}"""

    model_config = ConfigDict(extra="ignore")

    request: str = Field(description="The client's project description, as typed.")

    @field_validator("request", mode="before")
    @classmethod
    def _check_request(cls, value: object) -> str:
        settings = get_settings()
        return validate_project_request(value, settings.min_request_chars, settings.max_request_chars)


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: Optional[str] = Field(default=None, max_length=200)
    analysis: ProjectAnalysis

    @field_validator("name")
    @classmethod
    def _clean_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = clean_text(value, 200)
        if not cleaned:
            raise ValueError("'name' must not be empty")
        return cleaned


class ProjectUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: Optional[str] = Field(default=None, max_length=200)
    analysis: Optional[ProjectAnalysis] = None

    @field_validator("name")
    @classmethod
    def _clean_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = clean_text(value, 200)
        if not cleaned:
            raise ValueError("'name' must not be empty")
        return cleaned
