"""Response models. Field names match the frontend TypeScript interfaces in src/types/index.ts exactly."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Status = Literal["confirmed", "unclear", "missing"]
Priority = Literal["high", "medium", "low"]


class Requirement(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=1, max_length=50)
    title: str = Field(min_length=1, max_length=255)
    description: str = Field(max_length=5000)
    status: Status
    evidence: Optional[str] = Field(default=None, max_length=5000)
    category: str = Field(min_length=1, max_length=100)


class Conflict(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=1, max_length=50)
    title: str = Field(min_length=1, max_length=255)
    statement1: str = Field(min_length=1, max_length=5000)
    statement2: str = Field(min_length=1, max_length=5000)
    explanation: str = Field(max_length=5000)


class ClientQuestion(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=1, max_length=50)
    question: str = Field(min_length=1, max_length=2000)
    priority: Priority


class ProjectAnalysis(BaseModel):
    """Mirrors `interface ProjectAnalysis` in the frontend."""

    model_config = ConfigDict(extra="ignore")

    projectName: str = Field(min_length=1, max_length=200)
    originalRequest: str = Field(min_length=1, max_length=20000)
    requirements: list[Requirement] = Field(default_factory=list, max_length=200)
    conflicts: list[Conflict] = Field(default_factory=list, max_length=100)
    missingFields: list[str] = Field(default_factory=list, max_length=50)
    questions: list[ClientQuestion] = Field(default_factory=list, max_length=100)
    isDemo: Optional[bool] = None


class ProjectSummary(BaseModel):
    id: int
    name: str
    originalRequest: str
    createdAt: datetime
    updatedAt: datetime
    requirementCount: int
    conflictCount: int
    questionCount: int


class ProjectDetail(BaseModel):
    id: int
    name: str
    originalRequest: str
    createdAt: datetime
    updatedAt: datetime
    analysis: Optional[ProjectAnalysis] = None


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    database: Literal["connected", "disconnected"]
    aiConfigured: bool
    aiModel: Optional[str] = None
    version: str


class ErrorResponse(BaseModel):
    detail: str
    code: str
