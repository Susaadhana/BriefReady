"""Test setup: in-memory SQLite database and a fake AI provider served through httpx.MockTransport.

The real AIClient code path (HTTP request, status handling, JSON parsing) is exercised; only the
network is replaced, so no API key or internet connection is needed to run the tests.
"""
from __future__ import annotations

import json
import os
from typing import Callable

# Must be set before the app is imported.
# Set TEST_DATABASE_URL to run the same tests against a real MySQL database.
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", "sqlite://")
os.environ["AI_API_KEY"] = "test-key"
os.environ["AI_MODEL"] = "test-model"
os.environ["AI_BASE_URL"] = "https://ai.example.test/v1"
os.environ["AI_MAX_RETRIES"] = "1"
os.environ["RATE_LIMIT_PER_MINUTE"] = "1000"
os.environ["AUTO_SAVE_ANALYSES"] = "true"

import httpx  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.ai_service import AIClient, get_ai_client  # noqa: E402
from app.utils.security import analyze_rate_limit, export_rate_limit  # noqa: E402

SAMPLE_REQUEST = (
    "Build a modern one-page e-commerce website quickly. Customers should be able to buy products "
    "online. Add a separate shop page."
)

GOOD_AI_OUTPUT = {
    "projectName": "E-commerce Website",
    "requirements": [
        {"id": "1", "title": "E-commerce website", "description": "An e-commerce website.",
         "status": "confirmed", "evidence": "e-commerce website", "category": "Deliverable"},
        {"id": "2", "title": "Online purchasing", "description": "Customers can buy products online.",
         "status": "confirmed", "evidence": "Customers should be able to buy products online.", "category": "Feature"},
        {"id": "3", "title": "Modern design", "description": "No style references given.",
         "status": "unclear", "evidence": "modern", "category": "Design"},
        {"id": "4", "title": "Quick delivery", "description": "No exact deadline given.",
         "status": "unclear", "evidence": "quickly", "category": "Timeline"},
        {"id": "5", "title": "Budget", "description": "No budget given.", "status": "missing",
         "evidence": None, "category": "Budget"},
    ],
    "conflicts": [
        {"id": "c1", "title": "Website structure", "statement1": "one-page e-commerce website",
         "statement2": "Add a separate shop page.", "explanation": "A one-page site cannot have a separate page."},
    ],
    "missingFields": ["Budget", "Deadline", "Design direction", "Definition of done"],
    "questions": [
        {"id": "q1", "question": "Should the website be one page or have a separate shop page?", "priority": "high"},
        {"id": "q2", "question": "What is the expected launch date?", "priority": "high"},
        {"id": "q3", "question": "Do you have design references?", "priority": "medium"},
    ],
}


def chat_response(content: str | dict, status: int = 200) -> httpx.Response:
    if isinstance(content, dict):
        content = json.dumps(content)
    return httpx.Response(status, json={"choices": [{"message": {"role": "assistant", "content": content}}]})


class FakeProvider:
    """Collects requests and replies with a configurable handler."""

    def __init__(self) -> None:
        self.calls: list[httpx.Request] = []
        self.handler: Callable[[httpx.Request], httpx.Response] = lambda req: chat_response(GOOD_AI_OUTPUT)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.calls.append(request)
        return self.handler(request)


@pytest.fixture()
def provider() -> FakeProvider:
    return FakeProvider()


@pytest.fixture()
def client(provider: FakeProvider):
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    analyze_rate_limit.reset()
    export_rate_limit.reset()
    app.dependency_overrides[get_ai_client] = lambda: AIClient(get_settings(), transport=httpx.MockTransport(provider))
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ---------------------------------------------------------------- frontend contract
# Mirrors src/types/index.ts of the React frontend.
REQUIREMENT_KEYS = {"id", "title", "description", "status", "category"}
REQUIREMENT_OPTIONAL = {"evidence"}
CONFLICT_KEYS = {"id", "title", "statement1", "statement2", "explanation"}
QUESTION_KEYS = {"id", "question", "priority"}
ANALYSIS_KEYS = {"projectName", "originalRequest", "requirements", "conflicts", "missingFields", "questions"}
ANALYSIS_OPTIONAL = {"isDemo"}


def assert_matches_project_analysis(data: dict) -> None:
    """Fails unless `data` is assignable to the frontend's `ProjectAnalysis` TypeScript interface."""
    assert isinstance(data, dict)
    assert ANALYSIS_KEYS <= set(data) <= ANALYSIS_KEYS | ANALYSIS_OPTIONAL, set(data)
    assert isinstance(data["projectName"], str) and data["projectName"]
    assert isinstance(data["originalRequest"], str)
    if "isDemo" in data:
        assert isinstance(data["isDemo"], bool)
    for r in data["requirements"]:
        assert REQUIREMENT_KEYS <= set(r) <= REQUIREMENT_KEYS | REQUIREMENT_OPTIONAL, set(r)
        for k in ("id", "title", "description", "category"):
            assert isinstance(r[k], str)
        assert r["status"] in ("confirmed", "unclear", "missing")
        if "evidence" in r:
            assert isinstance(r["evidence"], str)  # TS `evidence?: string` -> never null
    for c in data["conflicts"]:
        assert set(c) == CONFLICT_KEYS
        assert all(isinstance(c[k], str) for k in CONFLICT_KEYS)
    assert all(isinstance(f, str) for f in data["missingFields"])
    for q in data["questions"]:
        assert set(q) == QUESTION_KEYS
        assert isinstance(q["id"], str) and isinstance(q["question"], str)
        assert q["priority"] in ("high", "medium", "low")
