<p align="center">
  <h1 align="center">📄 OneResume</h1>
  <p align="center">
    <strong>AI-Powered Role-Specific Resume Generation Platform</strong>
  </p>
  <p align="center">
    Maintain one profile. Get a tailored, ATS-friendly resume for each job, see what changed and why, and approve it before downloading.
  </p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-0.104+-009688?logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/Next.js-16-000000?logo=next.js&logoColor=white" />
  <img src="https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black" />
  <img src="https://img.shields.io/badge/Gemini-3_Flash-4285F4?logo=google&logoColor=white" />
  <img src="https://img.shields.io/badge/Pinecone-E5_Large-5B2D8E?logo=pinecone&logoColor=white" />
  <img src="https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white" />
</p>

---

## 🧠 Problem Statement

Job applicants must tailor their resumes for *every* role to maximize relevance and **ATS (Applicant Tracking System)** compatibility. This process is time-consuming, repetitive, and error-prone — especially when applicants already have a rich professional background.

**OneResume** solves this by maintaining a **single, structured user profile** and generating **role-specific, ATS-friendly resume drafts** from any Job Description (JD) — no manual rebuilding required.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🧑‍💼 **Centralized Profile** | Store all your professional data once — or import it from a PDF/DOCX resume and correct it before saving |
| 📋 **Reviewed JD Analysis** | Gemini (or labelled basic rules) extracts requirements; you correct them before anything is generated |
| 🔗 **Semantic Matching** | 1024-dimensional multilingual embeddings power cosine-similarity scoring to match your profile against each JD |
| 🏆 **Composite Relevance Scoring** | Multi-factor scoring engine weighing semantic similarity, skill importance, section priority, recency, and ATS keyword overlap |
| ✍️ **Your Wording, Your Approval** | Drafts use your own bullets. Checked suggestions are offered beside them with changes highlighted; you accept, edit, hide, or pin, then approve a specific revision before export |
| 📊 **ATS-Friendly Output** | Single-column template with standard headings and selectable text |
| 📥 **Multi-Format Export** | Download your resume as **PDF** (HTML template rendered with WeasyPrint) or **DOCX** — professionally formatted and ready to submit |
| 🔄 **Resume Versioning** | Each export is a version you can compare, restore as a new draft, and mark as sent; files are read back and checked before they are offered |
| 🛡️ **Evidence Labels** | Every requirement is *supported*, *needs confirmation*, or *not found*; gaps are shown, never filled in, and not-found requirements list what was considered |
| 📅 **Years of Experience** | "3+ years of backend" is counted from your job dates (overlaps once), showing which jobs counted |
| 🔍 **Explained Review** | Each bullet shows which requirements it supports; left-out entries say why; employer, title, and dates are locked |
| 🏢 **Company-aware History** | Versions are numbered per role and company, with download names like `Acme_Backend_Engineer_v2.pdf` |
| 🔐 **Accounts** | Cookie sessions, password reset by email (any SMTP provider), daily limits, account deletion |
| 🐳 **One-command Setup** | `docker compose up --build` runs the database, API, worker, and web app |

---

## 🏗️ Architecture Overview

```mermaid
flowchart LR
    U([Browser]) --> FE[Next.js 16 web app<br/>/api proxy, same-origin cookie]
    FE --> API[FastAPI routers]
    API --> SVC[Services]
    W[Worker] --> SVC
    SVC --> DB[(PostgreSQL)]
    SVC --> FS[(Private file storage)]
    SVC -.-> LLM[[LLM: Groq or Gemini]]
    SVC -.-> PC[[Pinecone embeddings]]
    SVC -.-> SMTP[[SMTP]]
```

The API queues draft generation as a database-backed job; the worker builds the draft; the user reviews and approves a specific revision; the API renders PDF and DOCX from that revision and reads both files back before offering them. Dotted providers are optional.

Detailed diagrams (data flow, sequence, state machines, module table, data model, security): [docs/architecture.md](docs/architecture.md).

---

## 🔬 GenAI Technology Deep Dive

OneResume leverages two distinct generative AI services, each with a clearly defined responsibility boundary — ensuring **no AI overreach** and **full explainability**.

### 1. LLM: Google Gemini or any OpenAI-compatible API (e.g. Groq)

Every call goes through `llm_client.py`: JSON output against a Pydantic schema, a low thinking level to keep cost down, waiting out short rate limits in background jobs, and token usage logged per purpose. `LLM_PROVIDER` picks the backend:

- `gemini` (default): Google's `google-genai` SDK with `gemini-3-flash-preview`. The free tier allows about 20 requests a day, and Google may use free-tier data to improve its products.
- `openai_compatible`: any `/chat/completions` API. The defaults point at the **Groq free plan** (`openai/gpt-oss-120b`, no card needed; about 1,000 requests and 200K tokens a day, 8K tokens a minute). Groq's terms say it does not train on API inputs or outputs. Strict structured outputs (`LLM_STRICT_SCHEMA`) make the model's JSON match the schema exactly. Ollama, LM Studio, and OpenRouter work by changing `LLM_BASE_URL` and `LLM_MODEL` (local servers accept any `LLM_API_KEY`).

| Use Case | Service | Responsibility |
|---|---|---|
| **Resume Import** | `import_service.py` | Maps uploaded resume text into profile sections, copying wording exactly |
| **JD Analysis** | `jd_analyzer.py` | Extracts the role title, required and preferred skills, keywords, level, and category |
| **Suggested Rewording** | `rewrite_service.py` | Proposes clearer wording for included draft bullets |
| **Rewording Check** | `rewrite_service.py` | A second call compares each original and rewrite and flags meaning drift |

**Key Design Principles:**
- The LLM proposes; the user decides. Suggestions never replace your wording until you accept them
- Every suggestion passes deterministic checks first (`claim_checks.py`): it is blocked if it adds a number, a tool or skill, a stronger verb ("helped" → "led"), a seniority word, or a lot of length that the original does not have. Only suggestions that also pass the second Gemini check are offered
- Text from resumes and job descriptions is treated as untrusted data in every prompt
- Without a key, or when a call fails, each feature falls back to labelled basic mode. Background jobs wait out rate limits (HTTP 429); interactive requests fall back at once

### 2. Pinecone Inference API (`multilingual-e5-large`)

| Aspect | Detail |
|---|---|
| **Model** | `multilingual-e5-large` — a state-of-the-art multilingual embedding model |
| **Dimensions** | 1024-dimensional dense vectors |
| **Hosted On** | Pinecone Inference API (cloud-hosted, no local GPU required) |
| **Input Type** | `passage` type with `END` truncation |
| **Batch Support** | Yes — bulk embedding generation for efficiency |

**Embedding Strategy:**
- **Bullet-level embeddings** — each experience/project bullet is individually embedded for fine-grained matching
- **Section-level embeddings** — average of constituent bullet embeddings for fast section ranking
- **JD embeddings** — composite text (`role_title + must_have_skills + keywords`) embedded for comparison
- Embeddings are **stored alongside relational data** and reused unless content changes — minimizing redundant API calls

### 3. Composite Scoring Engine

The scoring engine combines multiple signals into a single relevance score:

```
final_score = semantic_similarity
              × skill_importance_weight    (1.5× for must-have, 1.0× for nice-to-have)
              × section_priority_weight    (1.0× experience → 0.5× certification)
              × recency_weight             (1.0 for current, decays 0.05/year, min 0.6)
              + keyword_bonus              (0.05 per keyword match, capped at 0.3)
```

### 4. Evidence labels (no fabrication)

Each requirement gets a label that describes the evidence in the profile, never the applicant's real ability:

| Label | Meaning |
|---|---|
| **Supported** | An experience, project, education, certification, or achievement entry mentions it |
| **Needs confirmation** | Only the skills list mentions it, the only bullets say "helped with" it, or a years requirement is met by jobs whose relevance word matching cannot judge |
| **Not found** | Nothing mentions it; the review shows what related evidence was considered and why it did not count |

Matching is token-aware: Java never matches JavaScript, C never matches C#, R never matches React. Years requirements ("3+ years of backend") are counted from the dates of jobs that mention the topic, with overlapping months counted once. Gaps are shown to the user and never filled in by the AI.

---

## 🛠️ Technology Stack

### Backend

| Technology | Version | Purpose |
|---|---|---|
| **Python** | 3.12 recommended (≥ 3.10) | Core language |
| **FastAPI** | ≥ 0.104 | Async REST API framework |
| **SQLAlchemy** | ≥ 2.0 | ORM with declarative models |
| **Pydantic** | ≥ 2.5 | Request/response validation & settings management |
| **Alembic** | ≥ 1.13 | Database migration toolkit |
| **PostgreSQL** | 17 | Database (Docker Compose locally); tests use in-memory SQLite |
| **google-genai** | 2.31 | Google Gemini SDK |
| **pinecone** | ≥ 5.0.0 | Pinecone Inference API for embeddings |
| **NumPy** | ≥ 1.24 | Vector math and cosine similarity |
| **python-docx** | ≥ 1.1 | DOCX resume export |
| **Jinja2** | ≥ 3.1 | HTML resume template rendering |
| **WeasyPrint** | ≥ 63 | HTML → PDF rendering |
| **pwdlib (Argon2)** | ≥ 0.2 | Password hashing; sessions are httpOnly cookies |
| **Uvicorn** | ≥ 0.24 | ASGI server |

### Frontend

| Technology | Version | Purpose |
|---|---|---|
| **Next.js** | 16.1.6 | React meta-framework with App Router |
| **React** | 19.2.3 | UI library |
| **TypeScript** | ≥ 5 | Type-safe frontend development |
| **Lucide React** | ≥ 0.575 | Icon library |
| **CSS Modules** | — | Scoped, componentized styling |

### Testing

| Technology | Purpose |
|---|---|
| **pytest** | Test runner |
| **pytest-asyncio** | Async test support |
| **httpx** | Async HTTP client for API testing |
| **pytest-cov** | Code coverage |
| **ruff** | Python linting |
| **vitest** | Frontend unit tests |
| **GitHub Actions** | CI: lint, tests, offline evaluation, frontend build, Docker build and smoke test |

### Delivery

| Technology | Purpose |
|---|---|
| **Docker + Compose** | One-command stack: PostgreSQL, API, worker, web app |
| **Fontsource** | Fonts bundled with the app, so builds need no network |

---

## 📁 Project Structure

```
OneResume/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app, CORS, origin check, routers
│   │   ├── config.py               # Settings from environment / .env
│   │   ├── worker.py               # Background worker (python -m app.worker)
│   │   ├── models/                 # SQLAlchemy models (users, profile, jd, drafts, jobs, resumes, usage)
│   │   ├── schemas/                # Pydantic request/response models
│   │   ├── repositories/           # Small data-access helpers
│   │   ├── routers/                # auth, profiles, jd, drafts, jobs, resumes, system
│   │   ├── services/               # Business logic (see docs/architecture.md for the module table)
│   │   └── templates/resume.html.j2  # Single-column PDF template
│   ├── migrations/                 # Alembic migrations
│   ├── evaluation/                 # Evaluation harness (run_eval.py, scoring.py)
│   ├── tests/                      # pytest suite (offline) + synthetic evaluation fixtures
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
│   ├── src/app/                    # Landing, auth pages, dashboard pages
│   ├── src/components/             # Navbar, notices, coverage detail, cards
│   ├── src/lib/                    # API client, diff, profile field definitions, formatting
│   └── Dockerfile
├── docs/                           # Architecture, installation, user manual, testing, evaluation
├── scripts/smoke_test.py           # End-to-end smoke test against a running app
├── .github/workflows/ci.yml        # CI pipeline
└── docker-compose.yml              # db, backend, worker, frontend
```

---

## 🔄 From Job Description to Resume

Resumes are proposals you review and approve before anything is exported:

```mermaid
graph TD
    A["Paste job description"] --> B["Analysis (Gemini, or labelled basic rules)"]
    B --> C["You review and correct requirements"]
    C --> D["Coverage preview: supported / needs confirmation / not found"]
    D --> E["Draft job queued; worker builds draft"]
    E --> F["You include, hide, pin, or edit bullets"]
    F --> G["Approve this revision"]
    G --> H["Export PDF + DOCX to private storage"]
```

| Step | Service | What Happens |
|---|---|---|
| Analysis | `jd_analyzer.py`, `jd_service.py` | Gemini extracts requirements; without a key (or on failure) a rule-based analysis runs and is labelled basic. Text aimed at AI tools ("ignore previous instructions") is removed and flagged |
| Review | `PUT /api/jd/{id}` | The user's corrected requirements replace the analysis |
| Coverage | `evidence_service.py` | Token-aware matching labels each requirement: *supported* (an experience, project, education, certification, or achievement mentions it), *needs confirmation* (only the skills list does), or *not found*. Java never matches JavaScript; C never matches C#. Years requirements ("3+ years of backend") are counted from the dates of jobs that mention the topic, overlaps once, and are at most *needs confirmation*. Not-found requirements list entries that share a word with them, as what was considered |
| Draft job | `job_service.py`, `app/worker.py` | A database-backed job with an idempotency key; the worker builds the draft and failed jobs can be retried |
| Selection | `relevance_selector.py`, `scoring_engine.py` | Every entry is kept so it can be restored; scores decide what starts included. Entries keep profile order; wording is the user's own. Embeddings are used when Pinecone is configured, otherwise labelled exact-word matching |
| Suggestions | `rewrite_service.py`, `claim_checks.py` | Each included bullet may get a suggestion; rule checks and a second Gemini call decide whether it is offered (safe) or blocked, with reasons |
| Review and approval | `draft_service.py` | Accepting a suggestion or editing creates a new revision and clears approval; accepted and edited bullets are listed at approval |
| Length check | `GET /api/drafts/{id}/layout` | Renders the current revision to count pages; when it overflows, suggests bullets to hide, starting with ones that support no requirement |
| Export | `resume_assembler.py`, `pdf_renderer.py`, `export_service.py`, `output_check.py` | Only the approved revision is exported, once per revision, as a new resume version. Each file is read back and must contain every heading, entry, and bullet in order; a format that fails is not offered. Page overflow is recorded as a warning |
| History | `version_service.py` | Versions are numbered per role and company (the company comes from the posting or the review form). Each version keeps the exact content it was exported from: compare two versions, restore one as a new draft, or record when it was sent. Downloads are checked against the stored checksum |

Without API keys every step still works in a clearly labelled basic mode.

---

## 📚 Documentation

| Document | What it covers |
|---|---|
| [User manual](docs/user_manual.md) | Every step of the app, with screenshots |
| [Installation and deployment](docs/installation.md) | Docker, manual setup, configuration, deploying for other people |
| [Architecture](docs/architecture.md) | System, data flow, sequence, and state diagrams; modules; data model; security |
| [Test plan](docs/testing.md) | Strategy, tools, and 37 test cases mapped to automated tests |
| [Evaluation results](docs/evaluation/results.md) | Live run against the release gates |
| [Evaluation design](docs/evaluation/) | Scope, assumptions, rubric, personas, and journey review |

---

## 🚀 Getting Started

### Quick start with Docker (recommended)

Needs only [Docker](https://docs.docker.com/get-docker/). This runs PostgreSQL, the API, the background worker, and the web app:

```bash
git clone https://github.com/NayanshiSingh/OneResume.git
cd OneResume
cp backend/.env.example backend/.env   # optional: add LLM and Pinecone keys here
docker compose up --build
```

Open `http://localhost:3000`. The API applies database migrations when it starts, and generated files are kept in the `oneresume-storage` volume. Without keys, every feature works in a clearly labelled basic mode. To stop it, run `docker compose down`; add `-v` only if you also want to delete the database and files.

When you deploy behind HTTPS on your own domain, set `COOKIE_SECURE=true`, `ALLOWED_ORIGINS=["https://your-domain"]`, `APP_BASE_URL=https://your-domain`, and the `SMTP_*` settings in `backend/.env`. Full guide: [docs/installation.md](docs/installation.md).

### Manual setup (for development)

#### Prerequisites

- **Python** 3.12 (tested; [uv](https://docs.astral.sh/uv/) installs it in one command)
- **Node.js** ≥ 20.9 (Next.js 16)
- **Docker** (for PostgreSQL)
- **pango** for PDF export (`brew install pango` on macOS, `apt install libpango-1.0-0 libpangoft2-1.0-0` on Debian/Ubuntu)

#### 1. Clone the Repository

```bash
git clone https://github.com/NayanshiSingh/OneResume.git
cd OneResume
```

#### 2. Backend Setup

```bash
cd backend

# Start PostgreSQL (host port 5433)
docker compose up -d --wait db

# Create a Python 3.12 virtual environment and install dependencies
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Configure environment variables (database URL, API keys)
cp .env.example .env

# Create or upgrade the database schema
alembic upgrade head

# Start the backend server
# macOS: WeasyPrint needs Homebrew's libraries on the loader path
DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib uvicorn app.main:app --reload --port 8000

# In a second terminal: the worker that builds drafts
DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python -m app.worker
```

#### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start the development server
npm run dev
```

Open `http://localhost:3000`. Next.js proxies `/api/*` to the backend (`BACKEND_URL`, default `http://localhost:8000`), so the session cookie stays first-party.

Without an LLM key (`GEMINI_API_KEY`, or `LLM_API_KEY` with `LLM_PROVIDER=openai_compatible`), resume import and JD analysis use rule-based parsing and drafts get no suggestions. Without `PINECONE_API_KEY`, drafts use exact-word matching. Both are labelled "basic mode" in the app; nothing is downgraded silently. Drafts always keep your own wording.

Password reset emails are written to the backend log until you set `SMTP_HOST` (any SMTP provider works; see Configuration).

#### 4. API Documentation

With the backend running, visit:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## 🧪 Running Tests

```bash
cd backend
ruff check app tests evaluation migrations
pytest                                   # offline: LLM and Pinecone are faked
pytest --cov=app --cov-report=term-missing
python -m evaluation.run_eval --offline  # evaluation harness without API calls

cd ../frontend
npm run lint && npx tsc --noEmit && npm test && npm run build

# Against a running app (Docker or a deployment)
python3 scripts/smoke_test.py http://localhost:3000
```

macOS: prefix backend commands with `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib` so the PDF tests run instead of skipping.

**Evaluation set (live):** `python -m evaluation.run_eval` loads the 8 synthetic personas into a throwaway in-memory database, checks JD extraction on the 20 job descriptions, builds the 35 task drafts with real embeddings and suggestions, and scores them against the answer key (evidence labels, must-include and should-omit entries, and safe suggestions that introduce forbidden claims). Each draft is also approved and exported, so the report includes generation and export latency (median, p95, max) and how many exports offered both formats within the page target. It stops at `--max-cost` (default $1.50) and writes a JSON report plus a calibration sheet to `backend/evaluation/results/` (gitignored). Use `--rpm` to stay under a per-minute request limit, `--offline` to check the harness without any API calls, and `--no-llm` for real Pinecone matching with the LLM off. Latest results: [docs/evaluation/results.md](docs/evaluation/results.md). Test plan and test cases: [docs/testing.md](docs/testing.md).

**Test suite:**

| Module | Tests |
|---|---|
| `test_auth.py` | Registration, sessions, password reset, origin check, account deletion |
| `test_mailer.py` | SMTP sending (STARTTLS, SSL, login), log-only mode, hidden mail failures |
| `test_ownership.py` | Users cannot read, change, or download each other's data |
| `test_limits.py` | Daily limits, sign-in throttling, reset-email cap |
| `test_profile_api.py` | Profile editing, ordering, and stale-embedding invalidation |
| `test_profile_checks.py` | Profile suggestions and date checks, and that they never block drafts |
| `test_dates.py` | Date parsing, month counting, and display |
| `test_import.py` | Resume import parsing, preview, and apply |
| `test_jd_analyzer.py` | JD analysis (LLM + fallback), injected instructions, company |
| `test_evidence_service.py` | Token-aware evidence labels and related evidence |
| `test_experience_years.py` | Years-of-experience counting, overlaps, topic filtering |
| `test_embedding_service.py` | Embedding generation and cosine similarity |
| `test_scoring_engine.py` | Composite scoring formula |
| `test_jobs.py` | Background jobs: idempotency, failure, retry, stale reclaim |
| `test_drafts.py` | Selection, edits, approval by revision, export, covers map, related evidence needs a shared word |
| `test_rewrites.py` | Claim checks, the two-step suggestion check, accepting suggestions, rate-limit retries |
| `test_llm_client.py` | Provider selection, the OpenAI-compatible adapter, strict schemas, rate limits |
| `test_exports.py` | Private artifact storage, correct download formats, template escaping |
| `test_versions.py` | Read-back checks, page counts, damaged files, compare, restore, sent dates, company numbering |
| `test_resume_assembler.py` | Resume data assembly |
| `test_migrations.py` | Alembic migrations match the models |
| `test_eval_fixtures.py`, `test_eval_scoring.py` | Evaluation data consistency and scoring functions |
| `test_edge_cases.py` | Edge cases and error handling |
| `frontend/src/lib/*.test.ts` | Suggestion diff highlighting, API client error handling |

---

## 🌐 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/auth/register` | Create an account and sign in |
| `POST` | `/api/auth/login` / `/api/auth/logout` | Sign in / out (httpOnly session cookie) |
| `GET` | `/api/auth/me` | Current user |
| `POST` | `/api/auth/password-reset/request` / `confirm` | Password reset by single-use emailed link |
| `DELETE` | `/api/auth/account` | Delete the account, profile, and generated files |
| `GET` | `/api/profile` | The signed-in user's profile with all sections |
| `PUT` | `/api/profile/personal-info` | Save name and contact details |
| `POST` / `PATCH` / `DELETE` | `/api/profile/{section}[/{id}]` | Add, edit, or remove education, skills, experience, projects, certifications, achievements, external-profiles |
| `PUT` | `/api/profile/{section}/order` | Reorder a section |
| `POST` / `PATCH` / `DELETE` / `PUT` | `/api/profile/{experience\|projects}/…/bullets` | Add, edit, remove, and reorder bullets |
| `POST` | `/api/jd/analyze` | Submit and analyze a job description |
| `POST` | `/api/profile/import` → `/api/profile/import/apply` | Preview an uploaded PDF/DOCX, then save the reviewed result |
| `GET` | `/api/profile/checks` | Optional suggestions: vague or short bullets (with questions to answer), missing contact details, dates that end before they start, end in the future, or can't be read (never gaps), missing graduation month, skills listed without evidence |
| `PUT` | `/api/jd/{id}` | Save reviewed requirements |
| `GET` | `/api/jd/{id}/coverage` | Evidence label for each requirement, with counted jobs for years requirements and related evidence for not-found ones |
| `POST` | `/api/drafts` | Queue a draft (returns a job; poll `GET /api/jobs/{id}`) |
| `GET` / `PATCH` / `DELETE` | `/api/drafts/{id}` | Read, edit (include, pin, edit or revert bullets), or delete a draft |
| `POST` | `/api/drafts/{id}/approve` / `export` | Approve the current revision, then export it |
| `GET` | `/api/drafts/{id}/layout` | Page count and suggested cuts |
| `PATCH` | `/api/resumes/{id}` | Record or clear the date a version was sent |
| `GET` | `/api/resumes/{id}/compare/{other}` | Changes between two versions |
| `POST` | `/api/resumes/{id}/restore` | Start a new draft from a version |
| `GET` | `/api/system/ai-status` | Which AI providers are configured |
| `GET` / `POST` | `/api/jobs/{id}` / `/api/jobs/{id}/retry` | Background job status, retry a failed job |
| `GET` | `/api/resumes` / `/api/resumes/{id}` | List / fetch resumes with available formats |
| `GET` | `/api/resumes/{id}/download?format=pdf\|docx` | Download a generated file |
| `DELETE` | `/api/resumes/{id}` | Delete a resume and its files |

Every route except health and account creation/sign-in requires a session, and only returns the signed-in user's data. State-changing requests from origins outside `ALLOWED_ORIGINS` are rejected. `GET /` is the health check.

---

## ⚙️ Configuration

All configuration is managed via environment variables (loaded from `.env`):

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///oneresume.db` | Database connection string (`.env.example` points at Docker Postgres) |
| `LLM_PROVIDER` | `gemini` | `gemini` or `openai_compatible` |
| `GEMINI_API_KEY` | — | Google Gemini API key |
| `GEMINI_MODEL` | `gemini-3-flash-preview` | Gemini model identifier |
| `LLM_API_KEY` | — | Key for the OpenAI-compatible API (Groq: console.groq.com/keys) |
| `LLM_BASE_URL` | `https://api.groq.com/openai/v1` | OpenAI-compatible base URL |
| `LLM_MODEL` | `openai/gpt-oss-120b` | Model for the OpenAI-compatible API |
| `LLM_PROVIDER_NAME` | `Groq` | Name shown to users on the Data & AI page |
| `LLM_REASONING_EFFORT` | `low` | Sent as `reasoning_effort`; empty to omit |
| `LLM_STRICT_SCHEMA` | `true` | Strict structured outputs (needs a model that supports them) |
| `LLM_INPUT_PRICE_PER_M` / `LLM_OUTPUT_PRICE_PER_M` | `0` / `0` | USD per 1M tokens, for cost reporting and `--max-cost` |
| `PINECONE_API_KEY` | — | Pinecone API key for embeddings |
| `EMBEDDING_MODEL` | `multilingual-e5-large` | Embedding model name |
| `EMBEDDING_DIM` | `1024` | Embedding vector dimensions |
| `MAX_EXPERIENCE_SECTIONS` | `3` | Max experience sections in resume |
| `MAX_PROJECT_SECTIONS` | `3` | Max project sections in resume |
| `MAX_BULLETS_PER_SECTION` | `5` | Max bullets per entry (one page) |
| `BULLETS_PER_PAGE` | `14` | Experience and project bullets shared across one page |
| `MAX_SKILLS` | `12` | Max skills listed in resume |
| `STORAGE_DIR` | `backend/storage` | Private directory for generated files |
| `SESSION_TTL_DAYS` | `14` | Session lifetime |
| `COOKIE_SECURE` | `false` | Set `true` behind HTTPS |
| `ALLOWED_ORIGINS` | `["http://localhost:3000"]` | Origins allowed to make state-changing requests |
| `APP_BASE_URL` | `http://localhost:3000` | Used to build password reset links |
| `PASSWORD_RESET_TTL_MINUTES` | `30` | Reset link lifetime |
| `SMTP_HOST` / `SMTP_PORT` | — / `587` | Mail server for password reset emails; empty writes emails to the log |
| `SMTP_USERNAME` / `SMTP_PASSWORD` | — | SMTP login (leave the username empty for servers without login) |
| `SMTP_FROM` | `OneResume <no-reply@oneresume.local>` | Sender address |
| `SMTP_SECURITY` | `starttls` | `starttls` (port 587), `ssl` (port 465), or `none` |
| `DAILY_JD_ANALYSES` / `DAILY_RESUME_IMPORTS` / `DAILY_DRAFTS` | `30` / `10` / `30` | Per-user limits over a rolling 24 hours; over the limit returns 429 with `Retry-After` |
| `LOGIN_FAILURE_LIMIT` / `LOGIN_FAILURE_WINDOW_MINUTES` | `10` / `15` | Failed sign-ins per email before sign-in is paused (applies whether or not the account exists) |
| `RESET_REQUESTS_PER_HOUR` | `3` | Reset emails per address per hour; extra requests get the same response but send nothing |

---

## 📐 Database Schema

22 tables managed by Alembic. The full diagram is in [docs/architecture.md](docs/architecture.md#data-model). The core of it:

```mermaid
erDiagram
    USERS ||--o| PROFILES : owns
    PROFILES ||--o{ EXPERIENCE : has
    EXPERIENCE ||--o{ EXPERIENCE_BULLETS : contains
    PROFILES ||--o{ PROJECTS : has
    USERS ||--o{ JD_ANALYSIS : submits
    USERS ||--o{ GENERATION_JOBS : queues
    JD_ANALYSIS ||--o{ DRAFTS : "built from"
    DRAFTS ||--o{ RESUMES : "exported as"
    RESUMES ||--o{ EXPORT_ARTIFACTS : files
```

Bullet and JD embeddings are stored as JSON next to the rows they describe and reused until the text changes. Drafts store their content and coverage as JSON with a revision number; resumes store the exact snapshot they were exported from.

---

## 📄 License

This project is built as a portfolio project by **Nayanshi Singh**.

