"""Turns a project request into a validated ProjectAnalysis.

Pipeline: AI call -> Pydantic validation of the raw AI JSON -> grounding checks against the
original request -> normalised ProjectAnalysis that matches the frontend interface.

Grounding guarantees (the AI is not trusted blindly):
* A "confirmed" requirement must carry evidence that is an exact quotation of the request.
  If it does not, it is downgraded to "unclear" (never silently kept as confirmed).
* Evidence returned to the client is always copied verbatim from the original request.
* A conflict is only kept if both statements are exact quotations from the request.
* missingFields only contains the nine canonical categories.
* originalRequest is always the user's text, unchanged.
"""
from __future__ import annotations

import logging
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from app.schemas.response import ClientQuestion, Conflict, ProjectAnalysis, Requirement
from app.services.ai_service import AIClient, AIInvalidResponseError
from app.utils.validators import (
    MISSING_FIELD_CATEGORIES,
    canonical_missing_field,
    clean_text,
    find_exact_quote,
)

logger = logging.getLogger("briefready.analysis")

MAX_REQUIREMENTS = 40
MAX_CONFLICTS = 10
MAX_QUESTIONS = 15
_STATUS_ORDER = {"confirmed": 0, "unclear": 1, "missing": 2}
_PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


# ---------------------------------------------------------------- raw AI output schema
class _AIRequirement(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str = Field(min_length=1)
    description: str = ""
    status: Literal["confirmed", "unclear", "missing"]
    evidence: Optional[str] = None
    category: str = "General"

    @field_validator("title", "description", "category", mode="before")
    @classmethod
    def _to_str(cls, v: Any) -> Any:
        return "" if v is None else (str(v) if isinstance(v, (int, float)) else v)

    @field_validator("status", mode="before")
    @classmethod
    def _norm_status(cls, v: Any) -> Any:
        return v.strip().lower() if isinstance(v, str) else v

    @field_validator("evidence", mode="before")
    @classmethod
    def _norm_evidence(cls, v: Any) -> Any:
        if v is None or (isinstance(v, str) and v.strip().lower() in {"", "null", "none", "n/a"}):
            return None
        return v


class _AIConflict(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str = "Conflicting requirements"
    statement1: str = Field(min_length=1)
    statement2: str = Field(min_length=1)
    explanation: str = ""


class _AIQuestion(BaseModel):
    model_config = ConfigDict(extra="ignore")

    question: str = Field(min_length=1)
    priority: Literal["high", "medium", "low"] = "medium"

    @field_validator("priority", mode="before")
    @classmethod
    def _norm_priority(cls, v: Any) -> Any:
        if v is None:
            return "medium"
        if isinstance(v, str):
            v = v.strip().lower()
            return {"critical": "high", "urgent": "high", "normal": "medium", "optional": "low"}.get(v, v)
        return v


class _AIAnalysis(BaseModel):
    model_config = ConfigDict(extra="ignore")

    projectName: str = ""
    requirements: list[_AIRequirement]
    conflicts: list[_AIConflict] = Field(default_factory=list)
    missingFields: list[str] = Field(default_factory=list)
    questions: list[_AIQuestion] = Field(default_factory=list)

    @field_validator("conflicts", "missingFields", "questions", mode="before")
    @classmethod
    def _none_to_list(cls, v: Any) -> Any:
        return [] if v is None else v

    @field_validator("missingFields", mode="before")
    @classmethod
    def _fields_to_str(cls, v: Any) -> Any:
        if isinstance(v, list):
            return [str(x) for x in v if x is not None and not isinstance(x, (dict, list))]
        return v


def parse_ai_output(data: dict[str, Any]) -> _AIAnalysis:
    try:
        return _AIAnalysis.model_validate(data)
    except ValidationError as exc:
        first = exc.errors()[0]
        where = ".".join(str(p) for p in first.get("loc", ()))
        raise AIInvalidResponseError(
            f"The AI response did not match the expected structure ({where}: {first.get('msg')})."
        ) from None


# ---------------------------------------------------------------- grounding / normalisation
def _fallback_project_name(text: str) -> str:
    words = clean_text(text).split()[:5]
    return clean_text(" ".join(words), 60).title() or "Untitled Project"


def ground_analysis(raw: _AIAnalysis, original_request: str) -> ProjectAnalysis:
    source = original_request

    # Requirements -------------------------------------------------------
    reqs: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    downgraded = 0
    for item in raw.requirements:
        title = clean_text(item.title, 200)
        if not title:
            continue
        status = item.status
        description = clean_text(item.description, 2000) or title
        category = clean_text(item.category, 100) or "General"
        evidence: Optional[str] = None

        if status in ("confirmed", "unclear") and item.evidence:
            evidence = find_exact_quote(item.evidence, source)
        if status == "confirmed" and evidence is None:
            # Not provably stated by the client -> cannot be confirmed.
            status = "unclear"
            downgraded += 1
        if status == "missing":
            evidence = None

        key = (status, title.lower())
        if key in seen:
            continue
        seen.add(key)
        reqs.append({"title": title, "description": description, "status": status,
                     "evidence": evidence, "category": category})
        if len(reqs) >= MAX_REQUIREMENTS:
            break

    if downgraded:
        logger.info("Downgraded %d unsupported 'confirmed' requirement(s) to 'unclear'", downgraded)

    reqs.sort(key=lambda r: _STATUS_ORDER[r["status"]])  # stable: keeps AI order within a status
    requirements = [Requirement(id=str(i), **r) for i, r in enumerate(reqs, start=1)]

    # Conflicts ----------------------------------------------------------
    conflicts: list[Conflict] = []
    seen_pairs: set[frozenset[str]] = set()
    for item in raw.conflicts:
        s1 = find_exact_quote(item.statement1, source)
        s2 = find_exact_quote(item.statement2, source)
        if not s1 or not s2:
            continue  # not quoted from the request -> not a real, verifiable conflict
        if s1.lower() == s2.lower() or s1.lower() in s2.lower() or s2.lower() in s1.lower():
            continue  # a statement cannot conflict with itself
        pair = frozenset({s1.lower(), s2.lower()})
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)
        conflicts.append(Conflict(
            id=f"c{len(conflicts) + 1}",
            title=clean_text(item.title, 200) or "Conflicting requirements",
            statement1=s1,
            statement2=s2,
            explanation=clean_text(item.explanation, 2000)
            or "These statements contradict each other. Client clarification is required.",
        ))
        if len(conflicts) >= MAX_CONFLICTS:
            break

    # Missing fields -----------------------------------------------------
    found: set[str] = set()
    for label in raw.missingFields:
        name = canonical_missing_field(label)
        if name:
            found.add(name)
    for r in reqs:
        if r["status"] == "missing":
            name = canonical_missing_field(r["category"]) or canonical_missing_field(r["title"])
            if name:
                found.add(name)
    missing_fields = [f for f in MISSING_FIELD_CATEGORIES if f in found]

    # Questions ----------------------------------------------------------
    qs: list[tuple[str, str]] = []
    seen_q: set[str] = set()
    for item in raw.questions:
        text = clean_text(item.question, 500)
        if not text or text.lower() in seen_q:
            continue
        seen_q.add(text.lower())
        qs.append((text, item.priority))
    qs.sort(key=lambda q: _PRIORITY_ORDER[q[1]])
    questions = [ClientQuestion(id=f"q{i}", question=t, priority=p) for i, (t, p) in enumerate(qs[:MAX_QUESTIONS], 1)]

    project_name = clean_text(raw.projectName, 80) or _fallback_project_name(source)

    return ProjectAnalysis(
        projectName=project_name,
        originalRequest=original_request,
        requirements=requirements,
        conflicts=conflicts,
        missingFields=missing_fields,
        questions=questions,
    )


def analyse_request(project_request: str, ai: AIClient) -> ProjectAnalysis:
    """Run the full AI analysis. Retries when the AI returns malformed output; never returns mock data."""
    attempts = 1 + max(0, ai.settings.ai_max_retries)
    last_error: Optional[AIInvalidResponseError] = None
    for attempt in range(1, attempts + 1):
        try:
            data = ai.analyse(project_request)
            raw = parse_ai_output(data)
            return ground_analysis(raw, project_request)
        except AIInvalidResponseError as exc:
            last_error = exc
            logger.warning("Invalid AI response (attempt %d/%d): %s", attempt, attempts, exc.message)
    assert last_error is not None
    raise last_error
