"""Unit tests for the analysis pipeline: grounding rules, validation and AI output handling."""
from __future__ import annotations

import pytest

from app.services.ai_service import AIInvalidResponseError, parse_json_object
from app.services.analysis_service import ground_analysis, parse_ai_output
from app.utils.validators import canonical_missing_field, find_exact_quote, validate_project_request
from tests.conftest import GOOD_AI_OUTPUT, SAMPLE_REQUEST, assert_matches_project_analysis


def _ground(data: dict, source: str = SAMPLE_REQUEST):
    return ground_analysis(parse_ai_output(data), source).model_dump(exclude_none=True)


def test_good_output_is_grounded_and_matches_frontend_contract():
    result = _ground(GOOD_AI_OUTPUT)
    assert_matches_project_analysis(result)
    assert result["originalRequest"] == SAMPLE_REQUEST
    confirmed = [r for r in result["requirements"] if r["status"] == "confirmed"]
    assert len(confirmed) == 2
    for r in confirmed:
        assert r["evidence"] in SAMPLE_REQUEST
    assert [r["id"] for r in result["requirements"]] == [str(i) for i in range(1, len(result["requirements"]) + 1)]
    assert len(result["conflicts"]) == 1 and result["conflicts"][0]["id"] == "c1"


def test_confirmed_requirement_with_invented_evidence_is_downgraded():
    data = dict(GOOD_AI_OUTPUT)
    data["requirements"] = [
        {"title": "Mobile app", "description": "An iOS app", "status": "confirmed",
         "evidence": "We also need an iOS app", "category": "Deliverable"},
        {"title": "Payments", "description": "Stripe", "status": "confirmed", "evidence": None, "category": "Payment"},
    ]
    result = _ground(data)
    assert all(r["status"] == "unclear" for r in result["requirements"])
    assert all("evidence" not in r for r in result["requirements"])


def test_evidence_is_matched_loosely_but_returned_verbatim():
    source = "We need a “Modern” look.\nCustomers   should pay online."
    data = {"projectName": "X", "requirements": [
        {"title": "Pay online", "description": "d", "status": "confirmed",
         "evidence": "customers should pay online", "category": "Feature"}]}
    result = _ground(data, source)
    ev = result["requirements"][0]["evidence"]
    assert ev == "Customers   should pay online" and ev in source
    assert result["requirements"][0]["status"] == "confirmed"


def test_missing_requirements_never_carry_evidence():
    data = {"projectName": "X", "requirements": [
        {"title": "Budget", "description": "none", "status": "missing", "evidence": "quickly", "category": "Budget"}]}
    result = _ground(data)
    assert "evidence" not in result["requirements"][0]
    assert result["missingFields"] == ["Budget"]


def test_fabricated_or_self_conflicts_are_removed():
    data = dict(GOOD_AI_OUTPUT)
    data["conflicts"] = [
        {"title": "Fake", "statement1": "Use WordPress", "statement2": "Add a separate shop page.", "explanation": "x"},
        {"title": "Same", "statement1": "Add a separate shop page.", "statement2": "add a separate shop page", "explanation": "x"},
        {"title": "Real", "statement1": "one-page", "statement2": "Add a separate shop page.", "explanation": ""},
    ]
    result = _ground(data)
    assert [c["title"] for c in result["conflicts"]] == ["Real"]
    assert result["conflicts"][0]["explanation"]


def test_missing_fields_are_mapped_to_canonical_categories_and_ordered():
    data = dict(GOOD_AI_OUTPUT)
    data["missingFields"] = ["timeline", "BUDGET", "Content owner", "Favourite colour", "Acceptance criteria"]
    result = _ground(data)
    assert result["missingFields"] == ["Content and content owner", "Deadline", "Budget", "Definition of done"]


def test_questions_are_normalised_deduplicated_and_sorted():
    data = dict(GOOD_AI_OUTPUT)
    data["questions"] = [
        {"question": "Do you have a logo?", "priority": "LOW"},
        {"question": "What is the budget?", "priority": "critical"},
        {"question": "What is the budget?", "priority": "high"},
        {"question": "Who writes content?"},
    ]
    result = _ground(data)
    assert [(q["id"], q["priority"]) for q in result["questions"]] == [("q1", "high"), ("q2", "medium"), ("q3", "low")]


def test_empty_project_name_falls_back_to_request_words():
    data = dict(GOOD_AI_OUTPUT, projectName="  ")
    assert _ground(data)["projectName"] == "Build A Modern One-Page E-Commerce"


def test_wrong_structure_raises_invalid_response():
    with pytest.raises(AIInvalidResponseError):
        parse_ai_output({"projectName": "X", "requirements": [{"title": "A", "status": "maybe"}]})
    with pytest.raises(AIInvalidResponseError):
        parse_ai_output({"projectName": "X"})


@pytest.mark.parametrize("content", ["", "Sure! Here is your analysis.", "[1, 2, 3]", "{broken json"])
def test_parse_json_object_rejects_non_objects(content):
    with pytest.raises(AIInvalidResponseError):
        parse_json_object(content)


def test_parse_json_object_accepts_code_fences():
    assert parse_json_object('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json_object('Here you go: {"a": 1} thanks') == {"a": 1}


@pytest.mark.parametrize("value", ["", "    ", None, 42, ["x"], "short", "1234567890 !!!"])
def test_invalid_project_requests_are_rejected(value):
    with pytest.raises(ValueError):
        validate_project_request(value, 10, 8000)


def test_valid_project_request_is_preserved_exactly():
    text = "  Build a shop website with a cart.  "
    assert validate_project_request(text, 10, 8000) == text


def test_find_exact_quote_rejects_paraphrase():
    assert find_exact_quote("buyers can purchase items", SAMPLE_REQUEST) is None
    assert find_exact_quote("Add a separate shop page", SAMPLE_REQUEST) == "Add a separate shop page"


def test_canonical_missing_field():
    assert canonical_missing_field("Page count") == "Deliverables and page count"
    assert canonical_missing_field("Who is responsible for hosting") == "Responsibilities"
    assert canonical_missing_field("Weather") is None
