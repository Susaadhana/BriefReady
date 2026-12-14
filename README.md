# BriefReady

**Turn vague client requests into clear, structured project briefs.**

A client says *"Build a modern one-page e-commerce site quickly, and add a separate shop page."* BriefReady works out what is actually confirmed, what is vague, what is missing and what contradicts itself. It then writes the questions to send back to the client and builds an editable project brief.

---

## Features

- **Requirement analysis.** Each requirement is labelled *confirmed*, *unclear* or *missing*. A confirmed requirement must quote the client's own words: the backend downgrades any "confirmed" item whose quote does not appear in the request, so the AI cannot invent requirements.
- **Conflict detection.** Finds statements that contradict each other and shows both quotes side by side.
- **Missing information.** Checks nine brief categories: goal, deliverables, features, content, design, deadline, budget, responsibilities and definition of done.
- **Clarification questions.** Plain-language questions ranked high, medium or low priority, with one-click copy.
- **Structured project brief.** An editable brief built from the analysis, with copy and save.
- **PDF export** of the analysis.
- **Dashboard** with counts, a completeness score and status filters.
- **Graceful errors.** Every failure shows a clear message with Retry and Edit request.
- **Demo mode.** With no backend configured, the frontend shows sample data, which is handy for UI work.

## Technologies

| Part | Stack |
|---|---|
| Frontend | React 18, TypeScript, Vite 5, Tailwind CSS, React Router, Framer Motion, lucide-react |
| Backend | Python 3.11+, FastAPI, Uvicorn, Pydantic 2, SQLAlchemy 2 (SQLite by default, MySQL optional), httpx, ReportLab |
| AI | Any OpenAI-compatible Chat Completions API (Groq, OpenAI, OpenRouter, Gemini, Ollama ...) |
| Hosting | GitHub Pages or Vercel (frontend) and Render (backend), all free |

## Folder structure

```
BriefReady/
├── briefready/                  React + Vite frontend (Susaadhana)
│   ├── src/
│   │   ├── pages/               Landing, Workspace, Loading, Results, BriefEditor
│   │   ├── components/ui.tsx    Navbar, footer, toast, copy helpers
│   │   ├── services/analysisService.ts   All calls to the backend API
│   │   ├── data/mockData.ts     Examples, checklist fields, demo data
│   │   ├── hooks/useStored.ts   localStorage-backed state
│   │   └── types/index.ts       ProjectAnalysis types (shared contract with backend)
│   ├── .env.example             VITE_API_BASE_URL
│   ├── vercel.json              SPA route rewrites for Vercel
│   └── package.json
├── backend/                     FastAPI backend (Vikas)
│   ├── app/
│   │   ├── main.py              App, CORS, error handlers
│   │   ├── config.py            Settings from environment variables
│   │   ├── routes/              /api/analyze, /api/health, /api/projects, /api/export
│   │   ├── services/            AI client, grounding checks, storage, PDF
│   │   ├── schemas/  models/  utils/
│   ├── tests/                   pytest suite (no API key needed)
│   ├── .env.example
│   ├── requirements.txt
│   └── README.md                Detailed backend guide and troubleshooting
├── .github/workflows/deploy-pages.yml   Builds and publishes the frontend to GitHub Pages
├── render.yaml                  Render Blueprint for the backend
├── .gitignore
└── README.md
```

## Local setup (Windows PowerShell)

You need **Node.js 18+** and **Python 3.11+**. Use two PowerShell windows, one for each part.

### Backend (window 1)

```powershell
cd C:\path\to\BriefReady\backend
python -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env          # fill in AI_API_KEY, AI_MODEL, AI_BASE_URL (see below)
uvicorn app.main:app --reload --port 8000
```

Check it at http://localhost:8000/api/health. `"aiConfigured": true` means the AI settings were read. Interactive API docs are at http://localhost:8000/docs.

### Frontend (window 2)

```powershell
cd C:\path\to\BriefReady\briefready
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open http://localhost:5173.

## Environment configuration

**Never commit `.env` or `.env.local`.** Both are ignored by `.gitignore`. The `.env.example` files contain placeholders only.

### Backend: `backend/.env`

| Variable | Required | Example / meaning |
|---|---|---|
| `AI_API_KEY` | yes | Your provider key. It stays on the server and is never sent to the browser. |
| `AI_MODEL` | yes | The model ID from your provider's model list |
| `AI_BASE_URL` | yes | e.g. `https://api.groq.com/openai/v1` (Groq has a free tier) |
| `CORS_ORIGINS` | yes | Frontend URLs allowed to call the API, comma-separated. Local: `http://localhost:5173` |
| `DATABASE_URL` | no | Empty = local SQLite file. Optional MySQL URL. |
| `RATE_LIMIT_PER_MINUTE` | no | Per-IP limit for analyze and export (default 20) |
| `MIN_REQUEST_CHARS` / `MAX_REQUEST_CHARS` | no | Input limits (10 / 8000) |

The full list is in `backend/.env.example`.

### Frontend: `briefready/.env.local`

| Variable | Meaning |
|---|---|
| `VITE_API_BASE_URL` | Backend base URL with no trailing slash and no `/api`, e.g. `http://localhost:8000`. Leave empty for demo mode. |

> Anything starting with `VITE_` is built into the public JavaScript. Never put a secret there.

## API documentation

Base URL: `http://localhost:8000` locally, or your Render URL. Errors always look like `{"detail": "...", "code": "..."}`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Status, database connection, whether AI is configured |
| POST | `/api/analyze` | Analyse a request. Body: `{"request": "text"}`. Returns a `ProjectAnalysis`. |
| POST | `/api/export/pdf` | Body: a `ProjectAnalysis`. Returns a PDF file. |
| GET | `/api/export/pdf/{id}` | PDF of a saved project |
| GET / POST | `/api/projects` | List or save analyses |
| GET / PUT / DELETE | `/api/projects/{id}` | Read, update or delete a saved analysis |

**`ProjectAnalysis` response** (same shape as `briefready/src/types/index.ts`):

```json
{
  "projectName": "E-commerce Website",
  "originalRequest": "Build a modern one-page e-commerce website quickly. ...",
  "requirements": [
    {"id": "1", "title": "Online purchasing", "description": "Customers can buy products online",
     "status": "confirmed", "evidence": "Customers should be able to buy products online.", "category": "Feature"}
  ],
  "conflicts": [{"id": "c1", "title": "Website structure", "statement1": "one-page e-commerce website",
                 "statement2": "Add a separate shop page.", "explanation": "..."}],
  "missingFields": ["Budget", "Deadline"],
  "questions": [{"id": "q1", "question": "What is the budget?", "priority": "high"}]
}
```

| Status | `code` | When |
|---|---|---|
| 422 | `validation_error` | Empty, too short (<10), too long (>8000), no letters, wrong type |
| 413 | `payload_too_large` | Body over 256 KB |
| 429 | `rate_limited` | Too many requests from one IP |
| 502 | `ai_provider_error` / `ai_invalid_response` | AI provider failed or returned bad output |
| 503 | `ai_not_configured` | AI settings missing on the server |
| 504 | `ai_timeout` | AI provider too slow |

## Testing

**Backend unit and API tests** (no API key or internet needed, because the AI is simulated):

```powershell
cd C:\path\to\BriefReady\backend
.\venv\Scripts\Activate.ps1
python -m pytest -q
```

**Frontend type check and production build:**

```powershell
cd C:\path\to\BriefReady\briefready
npm run build
```

**Manual end-to-end check:** start both parts, open http://localhost:5173/workspace, click **Example request**, then **Analyze requirements**. You should see confirmed, unclear and missing items, the conflict, the questions, and **Open brief**. Try an empty box, a 5-character request, and stopping the backend: each one should show a clear message.

## Deployment (free tiers)

GitHub Pages cannot run Python, so the backend goes to **Render** and the frontend to **GitHub Pages** (or Vercel). Deploy the backend first, because the frontend needs its URL.

### 1. Backend on Render

1. Sign in at https://render.com with GitHub and choose **New > Blueprint**. Pick this repository; `render.yaml` sets up the service.
   *Manual alternative:* **New > Web Service**, Root Directory `backend`, Build `pip install -r requirements.txt`, Start `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips "*"`, Instance type **Free**.
2. When asked, enter `AI_API_KEY`, `AI_MODEL` and `AI_BASE_URL`. Set `CORS_ORIGINS` to `http://localhost:5173` for now.
3. After it deploys, open `https://<service>.onrender.com/api/health`. It should show `"status":"ok"`.

### 2. Frontend on GitHub Pages (recommended for this repo)

The workflow `.github/workflows/deploy-pages.yml` builds `briefready/` and publishes it on every push to `main`.

1. **Settings > Pages > Build and deployment > Source:** choose **GitHub Actions** (not "Deploy from a branch").
2. **Settings > Secrets and variables > Actions > Variables tab > New repository variable:** name `VITE_API_BASE_URL`, value `https://<service>.onrender.com`.
3. **Settings > General > Default branch:** switch to `main`. By default only the default branch is allowed to deploy to Pages.
4. **Actions > Deploy frontend to GitHub Pages > Run workflow** (or push to `main`).
5. The site appears at `https://<username>.github.io/BriefReady/`.

### 2b. Frontend on Vercel (alternative)

1. Sign in at https://vercel.com with GitHub, choose **Add New > Project** and import this repository.
2. Set **Root Directory** to `briefready`. The framework (Vite), build command (`npm run build`) and output folder (`dist`) are detected automatically.
3. Add the environment variable `VITE_API_BASE_URL` = `https://<service>.onrender.com`, then click **Deploy**.

### 3. Connect them

Back in Render, open **Environment** and set `CORS_ORIGINS` to your frontend's *origin*: the scheme and host only, with no path and no trailing slash. For GitHub Pages that is `https://<username>.github.io`; for Vercel it is e.g. `https://briefready.vercel.app`. Save. Render restarts the service.

**Free-tier notes:**
- Render's free service sleeps after about 15 minutes of no traffic, so the first request can take up to a minute. The app tells the user to retry.
- Render's free disk is temporary, so saved projects (SQLite) are lost on each restart or redeploy. The main analysis flow does not depend on them. For permanent storage, set `DATABASE_URL` to a hosted MySQL database.

## Team contributions

| Member | Role |
|---|---|
| **Susaadhana** | Frontend development: React/TypeScript UI, workspace, results dashboard, brief editor |
| **Vikas** | Backend development: FastAPI API, AI integration, grounding checks, database, PDF export, tests |
