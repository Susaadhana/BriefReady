"""End-to-end API tests through FastAPI's TestClient."""
from __future__ import annotations

import json

import httpx

from app.config import get_settings
from app.services.ai_service import AIClient, get_ai_client
from app.main import app
from tests.conftest import GOOD_AI_OUTPUT, SAMPLE_REQUEST, assert_matches_project_analysis, chat_response


def analyse(client, text=SAMPLE_REQUEST):
    return client.post("/api/analyze", json={"request": text})


# ---------------------------------------------------------------- health
def test_health_reports_database_and_ai(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["database"] == "connected"
    assert body["aiConfigured"] is True
    assert body["status"] == "ok"
    assert "test-key" not in res.text  # never leak secrets


# ---------------------------------------------------------------- analyze
def test_valid_analysis_returns_frontend_project_analysis(client, provider):
    res = analyse(client)
    assert res.status_code == 200, res.text
    data = res.json()
    assert_matches_project_analysis(data)
    assert data["originalRequest"] == SAMPLE_REQUEST
    assert data["projectName"] == "E-commerce Website"
    assert "isDemo" not in data
    assert {r["status"] for r in data["requirements"]} == {"confirmed", "unclear", "missing"}
    assert data["conflicts"][0]["statement2"] == "Add a separate shop page."
    # Provider got the key server-side and the user's text.
    sent = provider.calls[0]
    assert sent.headers["Authorization"] == "Bearer test-key"
    payload = json.loads(sent.content)
    assert payload["model"] == "test-model"
    assert SAMPLE_REQUEST in payload["messages"][1]["content"]
    assert payload["response_format"] == {"type": "json_object"}
    # Auto-saved.
    assert res.headers["X-Project-Id"]


def test_cors_allows_vite_dev_server(client):
    res = client.options("/api/analyze", headers={"Origin": "http://localhost:5173",
                                                  "Access-Control-Request-Method": "POST",
                                                  "Access-Control-Request-Headers": "content-type"})
    assert res.status_code == 200
    assert res.headers["access-control-allow-origin"] == "http://localhost:5173"
    res = client.options("/api/analyze", headers={"Origin": "http://evil.example",
                                                  "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in res.headers


def test_empty_input_is_rejected(client, provider):
    for text in ["", "     ", "\n\t"]:
        res = analyse(client, text)
        assert res.status_code == 422
        assert "empty" in res.json()["detail"]
    assert provider.calls == []


def test_invalid_input_is_rejected(client, provider):
    assert client.post("/api/analyze", json={"request": 123}).status_code == 422
    assert client.post("/api/analyze", json={"text": "Build me a website please"}).status_code == 422
    assert client.post("/api/analyze", json=["Build me a website"]).status_code == 422
    assert client.post("/api/analyze", content="not json", headers={"Content-Type": "application/json"}).status_code == 422
    too_long = "a" * (get_settings().max_request_chars + 1)
    res = analyse(client, too_long)
    assert res.status_code == 422 and "too long" in res.json()["detail"]
    assert provider.calls == []


def test_oversized_body_is_rejected(client):
    res = client.post("/api/analyze", content=b"x" * (get_settings().max_body_bytes + 1),
                      headers={"Content-Type": "application/json"})
    assert res.status_code == 413


def test_ai_provider_failure_returns_502_not_mock_data(client, provider):
    provider.handler = lambda req: httpx.Response(500, json={"error": {"message": "upstream exploded"}})
    res = analyse(client)
    assert res.status_code == 502
    body = res.json()
    assert body["code"] == "ai_provider_error"
    assert "projectName" not in body


def test_ai_auth_failure_has_helpful_message(client, provider):
    provider.handler = lambda req: httpx.Response(401, json={"error": {"message": "Invalid API key"}})
    res = analyse(client)
    assert res.status_code == 502 and "AI_API_KEY" in res.json()["detail"]


def test_ai_timeout_returns_504(client, provider):
    def boom(req):
        raise httpx.ReadTimeout("slow", request=req)
    provider.handler = boom
    res = analyse(client)
    assert res.status_code == 504 and res.json()["code"] == "ai_timeout"


def test_ai_unreachable_returns_502(client, provider):
    def boom(req):
        raise httpx.ConnectError("no route", request=req)
    provider.handler = boom
    assert analyse(client).status_code == 502


def test_invalid_ai_response_is_retried_then_reported(client, provider):
    provider.handler = lambda req: chat_response("I think you should build a website!")
    res = analyse(client)
    assert res.status_code == 502
    assert res.json()["code"] == "ai_invalid_response"
    assert len(provider.calls) == 2  # original + 1 retry


def test_invalid_ai_response_recovers_on_retry(client, provider):
    replies = iter([chat_response({"projectName": "X", "requirements": "nope"}), chat_response(GOOD_AI_OUTPUT)])
    provider.handler = lambda req: next(replies)
    res = analyse(client)
    assert res.status_code == 200
    assert_matches_project_analysis(res.json())


def test_malformed_provider_envelope(client, provider):
    provider.handler = lambda req: httpx.Response(200, json={"unexpected": True})
    assert analyse(client).status_code == 502


def test_provider_without_json_mode_is_retried_without_it(client, provider):
    def handler(req):
        if "response_format" in json.loads(req.content):
            return httpx.Response(400, json={"error": {"message": "response_format is not supported"}})
        return chat_response(GOOD_AI_OUTPUT)
    provider.handler = handler
    assert analyse(client).status_code == 200


def test_ai_not_configured_returns_503(client):
    from dataclasses import replace
    settings = replace(get_settings(), ai_api_key="")
    app.dependency_overrides[get_ai_client] = lambda: AIClient(settings)
    res = analyse(client)
    assert res.status_code == 503
    assert "AI_API_KEY" in res.json()["detail"]


def test_rate_limit(client, monkeypatch):
    from dataclasses import replace
    import app.utils.security as security
    limited = replace(get_settings(), rate_limit_per_minute=2)
    monkeypatch.setattr(security, "get_settings", lambda: limited)
    assert analyse(client).status_code == 200
    assert analyse(client).status_code == 200
    res = analyse(client)
    assert res.status_code == 429 and "Retry-After" in res.headers


# ---------------------------------------------------------------- projects
def test_project_saving_and_retrieval(client):
    analysis = analyse(client).json()
    res = client.post("/api/projects", json={"name": "My Shop", "analysis": analysis})
    assert res.status_code == 201, res.text
    created = res.json()
    assert created["name"] == "My Shop"
    assert created["analysis"] == analysis  # round-trips exactly

    pid = created["id"]
    got = client.get(f"/api/projects/{pid}")
    assert got.status_code == 200
    assert_matches_project_analysis(got.json()["analysis"])
    assert got.json()["analysis"] == analysis

    listing = client.get("/api/projects").json()
    assert len(listing) == 2  # the auto-saved one + the explicit one
    mine = next(p for p in listing if p["id"] == pid)
    assert mine["requirementCount"] == len(analysis["requirements"])
    assert mine["conflictCount"] == 1


def test_auto_saved_analysis_is_retrievable(client):
    res = analyse(client)
    pid = res.headers["X-Project-Id"]
    detail = client.get(f"/api/projects/{pid}").json()
    assert detail["analysis"] == res.json()


def test_project_update_and_delete(client):
    analysis = analyse(client).json()
    pid = client.post("/api/projects", json={"analysis": analysis}).json()["id"]

    renamed = client.put(f"/api/projects/{pid}", json={"name": "Renamed"})
    assert renamed.status_code == 200 and renamed.json()["name"] == "Renamed"

    edited = dict(analysis, questions=[{"id": "q1", "question": "Budget?", "priority": "high"}])
    res = client.put(f"/api/projects/{pid}", json={"analysis": edited})
    assert res.json()["analysis"]["questions"] == edited["questions"]

    assert client.put(f"/api/projects/{pid}", json={}).status_code == 422
    assert client.delete(f"/api/projects/{pid}").status_code == 204
    assert client.get(f"/api/projects/{pid}").status_code == 404
    assert client.delete(f"/api/projects/{pid}").status_code == 404


def test_project_validation(client):
    assert client.get("/api/projects/0").status_code == 422
    assert client.get("/api/projects/abc").status_code == 422
    assert client.get("/api/projects/999").status_code == 404
    bad = {"analysis": {"projectName": "X", "originalRequest": "y", "requirements": [
        {"id": "1", "title": "t", "description": "d", "status": "done", "category": "c"}]}}
    assert client.post("/api/projects", json=bad).status_code == 422
    assert client.post("/api/projects", json={"name": "only a name"}).status_code == 422


# ---------------------------------------------------------------- export
def test_pdf_generation(client):
    analysis = analyse(client).json()
    res = client.post("/api/export/pdf", json=analysis)
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert res.content.startswith(b"%PDF")
    assert "e-commerce-website-brief.pdf" in res.headers["content-disposition"]


def test_pdf_is_safe_with_markup_and_unicode(client):
    analysis = {
        "projectName": "<script>alert(1)</script> & Co ₹",
        "originalRequest": "Use <b>bold</b> & <font color='red'>tags</font> \x01 — “quotes” ₹5000",
        "requirements": [{"id": "1", "title": "<para>", "description": "&amp; <br/>", "status": "confirmed",
                          "evidence": "<b>bold</b>", "category": "</font>"}],
        "conflicts": [{"id": "c1", "title": "<x>", "statement1": "<", "statement2": ">", "explanation": "&"}],
        "missingFields": ["Budget"],
        "questions": [{"id": "q1", "question": "<i>?</i>", "priority": "low"}],
    }
    res = client.post("/api/export/pdf", json=analysis)
    assert res.status_code == 200 and res.content.startswith(b"%PDF")


def test_pdf_for_saved_project_and_validation(client):
    pid = analyse(client).headers["X-Project-Id"]
    res = client.get(f"/api/export/pdf/{pid}")
    assert res.status_code == 200 and res.content.startswith(b"%PDF")
    assert client.get("/api/export/pdf/999").status_code == 404
    assert client.post("/api/export/pdf", json={"projectName": "X"}).status_code == 422


def test_default_database_is_local_sqlite_file():
    from app.config import BACKEND_DIR
    from app.database import resolve_database_url
    url = resolve_database_url("")
    assert url.startswith("sqlite:///") and url.endswith("briefready.db")
    assert str(BACKEND_DIR.as_posix()) in url
    assert resolve_database_url("mysql+pymysql://u:p@h/db") == "mysql+pymysql://u:p@h/db"
