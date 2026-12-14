# BriefReady Backend

AI-powered project requirement analysis and clarification API for the BriefReady React frontend.

A user types a vague project description. The backend sends it to an AI model, then checks the result against the original text. It returns confirmed, unclear and missing requirements, conflicts, missing information and client questions. The JSON matches the frontend's `ProjectAnalysis` TypeScript interface exactly. Analyses are saved so they can be listed later, and the backend can export a PDF project brief.

**No database to install.** Projects are saved in a single local file, `backend\briefready.db`, using SQLite, which is built into Python. The file and its tables are created automatically the first time the backend starts. (MySQL is still supported as an option; see [Optional: use MySQL instead](#optional-use-mysql-instead).)

**Stack:** Python 3.11+ · FastAPI · Uvicorn · SQLAlchemy 2 (SQLite by default) · Pydantic 2 · python-dotenv · ReportLab · httpx (AI calls)

All commands below are for **Windows PowerShell**.

---

## Contents

1. [Check Python](#1-check-python)
2. [Create and activate a virtual environment](#2-create-and-activate-a-virtual-environment)
3. [Install dependencies](#3-install-dependencies)
4. [Set the environment variables and AI key](#4-set-the-environment-variables-and-ai-key)
5. [Start the backend](#5-start-the-backend)
6. [Connect the frontend](#6-connect-the-frontend)
7. [Run the tests](#7-run-the-tests)
8. [API reference](#8-api-reference)
9. [Run the complete application (quick reference)](#9-run-the-complete-application-quick-reference)
10. [How the AI output is kept honest](#10-how-the-ai-output-is-kept-honest)
11. [Security and reliability](#11-security-and-reliability)
12. [Troubleshooting](#12-troubleshooting)

---

## Project structure

Put the `backend` folder next to your frontend folder:

```
WeCodeCoders\
├── briefready\              <- existing React + Vite frontend (unchanged)
└── backend\
    ├── app\
    │   ├── main.py          FastAPI app, CORS, error handlers, middleware
    │   ├── config.py        Settings read from .env
    │   ├── database.py      SQLAlchemy engine (SQLite file by default), table creation
    │   ├── models\          projects, project_analyses, requirements, conflicts, client_questions
    │   ├── schemas\         Request validation and response models (match the frontend types)
    │   ├── routes\          /api/analyze, /api/health, /api/projects, /api/export
    │   ├── services\        AI client, analysis checks, storage, PDF generation
    │   └── utils\           Input validation, request size limit, rate limiter
    ├── tests\               Automated tests (pytest)
    ├── .env.example
    ├── requirements.txt
    └── README.md
```

`briefready.db` appears in `backend\` after the first start. Delete it to wipe all saved projects.

---

## 1. Check Python

You need Python **3.11 or newer**:

```powershell
python --version
```

If `python` is not recognised or the version is older than 3.11, install Python from https://www.python.org/downloads/windows/ and tick **"Add python.exe to PATH"**. Then open a new PowerShell window.

> Use `python`, not `py`. The `py` launcher isn't installed on every PC.

## 2. Create and activate a virtual environment

```powershell
cd C:\Users\<you>\OneDrive\Desktop\WeCodeCoders\backend
python -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

When your prompt starts with `(venv)`, the environment is active.

- `Set-ExecutionPolicy -Scope Process ...` fixes *"running scripts is disabled on this system"*. It only applies to the current window, so run it again in each new window. To allow scripts permanently for your user account, run this once and answer `Y`:

  ```powershell
  Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
  ```

- **Alternative without activating:** call the venv's Python directly, e.g. `.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000`. [Troubleshooting](#12-troubleshooting) lists the equivalent commands for installing and testing.

## 3. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Set the environment variables and AI key

```powershell
Copy-Item .env.example .env
notepad .env
```

Fill in the three AI settings. **Leave `DATABASE_URL` empty**, which means the local SQLite file is used:

```ini
DATABASE_URL=
AI_API_KEY=your-provider-api-key
AI_MODEL=your-model-id
AI_BASE_URL=https://api.groq.com/openai/v1
CORS_ORIGINS=http://localhost:5173
```

Save and close Notepad.

The backend works with any **OpenAI-compatible Chat Completions** provider:

| Provider | `AI_BASE_URL` | Get a key |
|---|---|---|
| Groq (free tier, fast) | `https://api.groq.com/openai/v1` | https://console.groq.com/keys |
| OpenAI | `https://api.openai.com/v1` | https://platform.openai.com/api-keys |
| OpenRouter | `https://openrouter.ai/api/v1` | https://openrouter.ai/keys |
| Google Gemini | `https://generativelanguage.googleapis.com/v1beta/openai` | https://aistudio.google.com/apikey |
| Ollama (local, no key) | `http://localhost:11434/v1` (set `AI_API_KEY=ollama`) | — |

Set `AI_MODEL` to a model id from your provider's model list. Pick a capable instruction-following model; small models give weaker analyses.

Rules for the key:

- It lives **only** in `backend\.env`. It is never sent to the browser or returned by any endpoint.
- **Do not** put it in the frontend `.env`. Any `VITE_*` variable becomes public JavaScript.
- Restart the backend after you change `.env`.

If the AI settings are missing, `/api/analyze` returns **HTTP 503** and names what's missing. The backend never falls back to mock data.

## 5. Start the backend

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The log should show `Database ready (sqlite)` and `Uvicorn running on http://127.0.0.1:8000`.

In a **second** PowerShell window, check it:

```powershell
Invoke-RestMethod http://localhost:8000/api/health
```

The expected result is `status: ok`, `database: connected`, `aiConfigured: True`.

Try an analysis:

```powershell
$body = @{ request = "I want to build an e-commerce website quickly. Customers should be able to buy products online. Add a separate shop page." } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/analyze -ContentType "application/json" -Body $body | ConvertTo-Json -Depth 6
```

Interactive API docs (Swagger UI) are at **http://localhost:8000/docs**.

## 6. Connect the frontend

The frontend does **not** need code changes. `src/services/analysisService.ts` already posts `{"request": text}` to `VITE_API_URL` and uses the JSON response. If `VITE_API_URL` is not set, it shows demo data.

```powershell
cd C:\Users\<you>\OneDrive\Desktop\WeCodeCoders\briefready
Set-Content -Path .env -Value "VITE_API_URL=http://localhost:8000/api/analyze" -Encoding ascii
npm install
npm run dev
```

Open http://localhost:5173, enter a project description and click **Analyze requirements**. The Results page now shows real AI output, and the "Demonstration data" banner no longer appears.

- Restart `npm run dev` whenever you change the frontend `.env`.
- CORS allows `http://localhost:5173`. If Vite uses another port (e.g. 5174), set `CORS_ORIGINS=http://localhost:5173,http://localhost:5174` in `backend\.env` and restart the backend.
- **Optional:** the Results page's **Export** button currently shows "Export is coming soon". To use the PDF endpoint, you can replace that button's `onClick` in `src/pages/ResultsPage.tsx` with this (same button, same styling):

  ```ts
  onClick={async()=>{const base=(import.meta as any).env.VITE_API_URL?.replace(/\/analyze$/,"");
    if(!base)return toast("Set VITE_API_URL to export");
    const res=await fetch(`${base}/export/pdf`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(a)});
    if(!res.ok)return toast("Export failed");
    const url=URL.createObjectURL(await res.blob());const l=document.createElement("a");
    l.href=url;l.download=`${a.projectName}-brief.pdf`;l.click();URL.revokeObjectURL(url);}}
  ```

## 7. Run the tests

```powershell
cd C:\Users\<you>\OneDrive\Desktop\WeCodeCoders\backend
python -m pytest
```

The tests use an in-memory database and a simulated AI provider, so they need no API key and no internet. They don't touch `briefready.db`. There are 48 tests covering:

- health endpoint
- valid analysis, with the response checked key by key against the frontend `ProjectAnalysis`, `Requirement`, `Conflict` and `ClientQuestion` interfaces
- empty input, invalid input (wrong type, missing field, malformed JSON, too long), oversized body
- AI provider failure (5xx, bad key, unreachable), timeout, missing configuration
- invalid AI response (non-JSON, wrong structure), retry and recovery, providers without JSON mode
- invented evidence downgraded, invented conflicts removed, missing fields mapped to the nine names
- project save / retrieve / list / update / delete, including the default SQLite file setup
- PDF generation (including markup/Unicode injection safety), saved-project PDF
- CORS and rate limiting

Show each test name:

```powershell
python -m pytest -v
```

---

## 8. API reference

Base URL: `http://localhost:8000`. All request and response bodies are JSON (except the PDF). Every error has this shape:

```json
{ "detail": "Human-readable message", "code": "machine_readable_code" }
```

Validation errors (422) also include `errors: [{ "field", "message" }]`.

### `GET /api/health`

Reports backend, database and AI configuration status. It never exposes secrets.

```json
{ "status": "ok", "database": "connected", "aiConfigured": true, "aiModel": "your-model-id", "version": "1.0.0" }
```

`status` is `"degraded"` when the database is unreachable or the AI provider is not configured.

### `POST /api/analyze`

The frontend calls this endpoint.

Request:

```json
{ "request": "User's project description" }
```

Response `200`: a `ProjectAnalysis` object, exactly the frontend interface with no wrapper:

```json
{
  "projectName": "E-commerce Website",
  "originalRequest": "Build a modern one-page e-commerce website quickly. Customers should be able to buy products online. Add a separate shop page.",
  "requirements": [
    { "id": "1", "title": "E-commerce website", "description": "An e-commerce website.", "status": "confirmed", "evidence": "e-commerce website", "category": "Deliverable" },
    { "id": "3", "title": "Modern design", "description": "No style references given.", "status": "unclear", "evidence": "modern", "category": "Design" },
    { "id": "5", "title": "Budget", "description": "No budget given.", "status": "missing", "category": "Budget" }
  ],
  "conflicts": [
    { "id": "c1", "title": "Website structure", "statement1": "one-page e-commerce website", "statement2": "Add a separate shop page.", "explanation": "A one-page site cannot also have a separate shop page." }
  ],
  "missingFields": ["Design direction", "Deadline", "Budget", "Definition of done"],
  "questions": [
    { "id": "q1", "question": "Should the website be one page or have a separate shop page?", "priority": "high" }
  ]
}
```

- `evidence` is left out (not `null`) when there is none, matching `evidence?: string`.
- `missingFields` only uses these names: Project goal, Deliverables and page count, Required features, Content and content owner, Design direction, Deadline, Budget, Responsibilities, Definition of done.
- Response header `X-Project-Id` gives the id of the saved project (when `AUTO_SAVE_ANALYSES=true`).

| Status | `code` | When |
|---|---|---|
| 422 | `validation_error` | Empty, whitespace-only, too short, too long, or non-string `request` |
| 413 | `payload_too_large` | Body larger than `MAX_BODY_BYTES` |
| 429 | `rate_limited` | More than `RATE_LIMIT_PER_MINUTE` requests per IP (see `Retry-After`) |
| 502 | `ai_provider_error` | Provider unreachable, rejected the key, model not found, quota exceeded, provider error |
| 502 | `ai_invalid_response` | AI returned non-JSON or the wrong structure (after the retry) |
| 503 | `ai_not_configured` | `AI_API_KEY` / `AI_MODEL` / `AI_BASE_URL` missing |
| 504 | `ai_timeout` | Provider did not answer within `AI_TIMEOUT_SECONDS` |

### `GET /api/projects?limit=50&offset=0`

Lists saved projects, newest first.

```json
[ { "id": 2, "name": "E-commerce Website", "originalRequest": "...", "createdAt": "2026-12-13T18:48:40", "updatedAt": "2026-12-13T18:48:40", "requirementCount": 5, "conflictCount": 1, "questionCount": 3 } ]
```

### `GET /api/projects/{project_id}`

Returns one project with its latest analysis:

```json
{ "id": 2, "name": "E-commerce Website", "originalRequest": "...", "createdAt": "...", "updatedAt": "...", "analysis": { /* ProjectAnalysis */ } }
```

Returns `404` if the project does not exist and `422` if the id is not a positive integer.

### `POST /api/projects`

Saves a project and its analysis. Returns `201` and the same shape as `GET /api/projects/{id}`.

```json
{ "name": "Optional custom name", "analysis": { /* ProjectAnalysis */ } }
```

### `PUT /api/projects/{project_id}`

Updates the name and/or stores an edited analysis, which becomes the latest version. Earlier analyses are kept.

```json
{ "name": "New name" }
{ "analysis": { /* edited ProjectAnalysis */ } }
```

### `DELETE /api/projects/{project_id}`

Deletes the project and all its analyses, requirements, conflicts and questions. Returns `204`, or `404` if not found.

### `POST /api/export/pdf`

Body: a `ProjectAnalysis` (for example the object returned by `/api/analyze`, edits included). Returns `application/pdf` as a download (`Content-Disposition: attachment; filename="<project>-brief.pdf"`).

The PDF contains: project name, original request, confirmed / unclear / missing requirements, information still needed, conflicts, client clarification questions and a project checklist.

### `GET /api/export/pdf/{project_id}`

Builds the same PDF for a saved project.

```powershell
Invoke-WebRequest http://localhost:8000/api/export/pdf/1 -OutFile brief.pdf; Start-Process brief.pdf
```

---

## 9. Run the complete application (quick reference)

**First-time setup**

```powershell
# Backend
cd C:\Users\<you>\OneDrive\Desktop\WeCodeCoders\backend
python -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env          # fill AI_API_KEY, AI_MODEL, AI_BASE_URL; leave DATABASE_URL empty

# Frontend
cd ..\briefready
Set-Content -Path .env -Value "VITE_API_URL=http://localhost:8000/api/analyze" -Encoding ascii
npm install
```

**Every time.** Use two PowerShell windows.

Terminal 1, backend:

```powershell
cd C:\Users\<you>\OneDrive\Desktop\WeCodeCoders\backend
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2, frontend:

```powershell
cd C:\Users\<you>\OneDrive\Desktop\WeCodeCoders\briefready
npm run dev
```

Open http://localhost:5173. API docs are at http://localhost:8000/docs.

---

## 10. How the AI output is kept honest

The model's answer goes through several checks in `services/analysis_service.py` before it reaches the frontend:

1. **Parse.** The reply must be one JSON object. Code fences and surrounding text are tolerated. Anything else counts as an invalid response.
2. **Validate with Pydantic.** Required fields, allowed `status` / `priority` values and types are checked. If the output is malformed, the AI is asked once more (`AI_MAX_RETRIES`). After that the API returns 502 `ai_invalid_response`. It never returns made-up data.
3. **Check every confirmed requirement.** Its `evidence` must be an exact quote from the original request. Small differences in case, whitespace or quote style are tolerated, but the evidence returned is always copied **verbatim** from the user's text. If the quote can't be found, the item is **downgraded to `unclear`**.
4. **Check conflicts.** Both statements must be quotes from the request, and must differ from each other. Otherwise the conflict is dropped.
5. **Normalise.** Missing items carry no evidence. `missingFields` is mapped onto the nine standard names. Duplicates are removed. IDs are renumbered (`1..n`, `c1..`, `q1..`). Questions are sorted high → medium → low.
6. **Preserve the request.** `originalRequest` is always the user's exact text.

## 11. Security and reliability

| Measure | Where |
|---|---|
| Secrets only in server `.env`, never returned or logged | `config.py`, `ai_service.py` |
| Input validation (type, empty, min/max length) | `schemas/request.py`, `utils/validators.py` |
| CORS restricted to `CORS_ORIGINS` | `main.py` |
| SQL injection protection: all queries go through the SQLAlchemy ORM / bound parameters | `services/project_service.py` |
| Request body size limit (413) | `utils/security.py` |
| Per-IP rate limiting on analyze/export (429 + `Retry-After`) | `utils/security.py` |
| AI timeout (504), provider errors (502), not configured (503) | `services/ai_service.py` |
| Consistent JSON errors, no stack traces sent to clients | `main.py` |
| Safe PDFs: all text XML-escaped before ReportLab markup parsing | `services/pdf_service.py` |
| A storage failure doesn't hide a finished analysis (`X-Save-Error` header) | `routes/analysis.py` |

## 12. Troubleshooting

| Symptom | Fix |
|---|---|
| `py` is not recognized | Use `python` instead (as in this README) |
| `Activate.ps1 cannot be loaded ... running scripts is disabled` | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again |
| `.\.venv\Scripts\Activate.ps1` not recognized | The folder is `venv` (no dot): `.\venv\Scripts\Activate.ps1` |
| Activation still fails | Skip it: `.\venv\Scripts\python.exe -m pip install -r requirements.txt`, then `.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000`, and `.\venv\Scripts\python.exe -m pytest` |
| `uvicorn` / `pytest` not recognized | The venv isn't active; use `python -m uvicorn ...` / `python -m pytest` or the line above |
| Analyze returns 503 `ai_not_configured` | Fill `AI_API_KEY`, `AI_MODEL`, `AI_BASE_URL` in `backend\.env`, then restart the backend |
| 502 "rejected the API key" / "model not found" | Wrong key or model id for that `AI_BASE_URL` |
| 504 `ai_timeout` | The provider is slow; raise `AI_TIMEOUT_SECONDS` in `.env` |
| Browser shows a CORS error | Add the exact frontend URL to `CORS_ORIGINS` (no trailing slash) and restart the backend |
| Frontend still shows demo data | Create `briefready\.env` with `VITE_API_URL=...` and **restart** `npm run dev` |
| Port 8000 in use | `uvicorn app.main:app --reload --port 8001` and update `VITE_API_URL` |
| "database is locked" | Only run one backend at a time; OneDrive syncing can also lock the file, so pause OneDrive or move the project out of OneDrive |
| Start with an empty project history | Stop the backend and delete `backend\briefready.db` |

---

## Optional: use MySQL instead

You don't need this. To store projects in MySQL instead of the SQLite file:

1. Create a database and user:

   ```sql
   CREATE DATABASE briefready CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'briefready'@'localhost' IDENTIFIED BY 'StrongPassword123';
   GRANT ALL PRIVILEGES ON briefready.* TO 'briefready'@'localhost';
   FLUSH PRIVILEGES;
   ```

2. Set the URL in `backend\.env`. URL-encode special characters in the password: `@` → `%40`, `#` → `%23`.

   ```ini
   DATABASE_URL=mysql+pymysql://briefready:StrongPassword123@localhost:3306/briefready?charset=utf8mb4
   ```

3. Restart the backend. The tables are created automatically.
