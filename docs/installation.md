# Installation and deployment guide

## Option A: Docker (recommended)

Needs only Docker Desktop (or Docker Engine with Compose v2.24+).

```bash
git clone https://github.com/NayanshiSingh/OneResume.git
cd OneResume
cp backend/.env.example backend/.env    # optional: add API keys (see below)
docker compose up --build
```

Open http://localhost:3000 and create an account.

| Service | What it is | Port |
|---|---|---|
| `db` | PostgreSQL 17 | 5433 on the host |
| `backend` | FastAPI API; applies migrations on start | 8000 (API docs at `/docs`) |
| `worker` | Builds drafts in the background | none |
| `frontend` | Next.js web app; proxies `/api` to the backend | 3000 |

Data lives in two Docker volumes: `oneresume-db` (database) and `oneresume-storage` (generated files). `docker compose down` keeps them; `docker compose down -v` deletes them.

Check that everything works with the smoke test (registers a throwaway account, exports a resume, then deletes the account):

```bash
python3 scripts/smoke_test.py http://localhost:3000
```

## Option B: manual setup (development)

Prerequisites: Python 3.12 ([uv](https://docs.astral.sh/uv/) recommended), Node.js 20.9+, Docker (for PostgreSQL), and Pango for PDF export (`brew install pango` on macOS; `apt install libpango-1.0-0 libpangoft2-1.0-0` on Debian/Ubuntu).

```bash
# Database
docker compose up -d --wait db

# Backend
cd backend
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
source .venv/bin/activate
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000      # terminal 1
python -m app.worker                            # terminal 2
# macOS: prefix both with DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib for PDF export

# Frontend (terminal 3)
cd frontend
npm install
npm run dev
```

## Configuration (`backend/.env`)

Everything is optional except the database URL, which Docker sets for you.

| Setting | Purpose |
|---|---|
| `LLM_PROVIDER` | `openai_compatible` (Groq free plan, Ollama, OpenRouter…) or `gemini` |
| `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` | OpenAI-compatible provider; defaults to Groq `openai/gpt-oss-120b` |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Google Gemini |
| `PINECONE_API_KEY` | Semantic matching with `multilingual-e5-large` embeddings |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_SECURITY` | Password reset emails; without `SMTP_HOST` they are written to the backend log |
| `COOKIE_SECURE`, `ALLOWED_ORIGINS`, `APP_BASE_URL` | Set for HTTPS deployments on your own domain |
| `DAILY_JD_ANALYSES`, `DAILY_RESUME_IMPORTS`, `DAILY_DRAFTS` | Per-user daily limits |

Getting free keys:

- **Groq** (LLM): sign up at console.groq.com, create an API key, set `LLM_PROVIDER=openai_compatible` and `LLM_API_KEY=...`. The free plan is about 1,000 requests and 200K tokens a day; Groq does not train on API data.
- **Pinecone** (embeddings): sign up at pinecone.io and create an API key; the free Starter plan includes the inference API.
- Without keys, import and JD analysis use rules, matching uses exact words, and drafts get no suggestions. The app labels this as basic mode.

## Deploying for other people

Any host that runs Docker Compose works (a small VPS with 2 GB RAM is enough):

1. Install Docker, clone the repository, and create `backend/.env` with your keys.
2. Point a domain at the server and put an HTTPS reverse proxy in front of port 3000 (for example Caddy: `your-domain { reverse_proxy localhost:3000 }`).
3. In `backend/.env` set `COOKIE_SECURE=true`, `ALLOWED_ORIGINS=["https://your-domain"]`, `APP_BASE_URL=https://your-domain`, and the `SMTP_*` settings so password resets reach users.
4. Run `docker compose up --build -d`, then `python3 scripts/smoke_test.py https://your-domain`.
5. Back up the `oneresume-db` volume regularly (`docker compose exec db pg_dump -U oneresume oneresume > backup.sql`).

Only expose port 3000 (through the proxy). Ports 5433 and 8000 are for local use; remove them from `docker-compose.yml` on a public server or block them with a firewall.

## Running the checks

```bash
cd backend && ruff check app tests evaluation migrations && pytest          # 480+ tests, offline
python -m evaluation.run_eval --offline                                     # evaluation harness without API calls
cd frontend && npm run lint && npx tsc --noEmit && npm test && npm run build
```

GitHub Actions runs all of these on every pull request, plus a Docker build and the smoke test.
