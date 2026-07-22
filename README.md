# Behavioral Health Referral Resource Matcher

Staff-facing operational tool that helps behavioral health staff **find and match treatment programs/resources** to a client's stated needs. It routes to resources only.

**This tool does not diagnose, assess risk, give medical or treatment advice, or make clinical judgments.**

All client identifiers and the program directory in this project are **synthetic**. Never store or enter real PHI.

## Stack

| Layer | Tech |
|--------|------|
| Frontend | React + TypeScript, Tailwind (Vite) |
| Backend | FastAPI (Python) |
| Structured DB | PostgreSQL |
| Vector store | ChromaDB |
| Agent | LangGraph (`parse_needs` → `retrieve` → `rank_and_explain`) |
| LLM + embeddings | OpenAI (API key from environment) |

## Project layout

```
backend/          FastAPI app, models, LangGraph agent, Chroma, seed + eval
frontend/         React staff UI
docker-compose.yml  Postgres only
```

## Prerequisites

- Docker (for Postgres)
- Python 3.11+
- Node.js 20+
- OpenAI API key (recommended for LLM parse/explain + embeddings; heuristic parser still works without it, but retrieval quality is lower)

## Environment variables

Copy `backend/.env.example` to `backend/.env` and set:

| Variable | Purpose |
|----------|---------|
| `OPENAI_API_KEY` | LLM + embeddings |
| `OPENAI_MODEL` | Default `gpt-4o-mini` |
| `OPENAI_EMBEDDING_MODEL` | Default `text-embedding-3-small` |
| `DATABASE_URL` | Postgres SQLAlchemy URL |
| `CHROMA_PERSIST_DIR` | Local Chroma persistence path |
| `CORS_ORIGINS` | Frontend origins |

## Setup & run (local)

### 1. Start Postgres

```bash
docker compose up -d
```

### 2. Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # then edit OPENAI_API_KEY
# macOS/Linux: cp .env.example .env

python -m scripts.seed          # ~50 synthetic programs + Chroma index
uvicorn app.main:app --reload --port 8000
```

API docs: http://127.0.0.1:8000/docs

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

UI: http://127.0.0.1:5173 (proxies `/api` → backend `:8000`)

### 4. Eval (retrieval quality)

With the backend venv active and DB seeded:

```bash
cd backend
python -m scripts.eval
```

Prints recall@1 / recall@3 / recall@k over ~15 synthetic staff queries.

## API overview

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/match` | Free-text (+ optional filters) → ranked matches with explanations |
| `GET` | `/programs` | Browse/filter directory |
| `GET` | `/programs/{id}` | Program detail |
| `POST` | `/referrals` | Save program to synthetic client shortlist |
| `GET` | `/referrals` | List shortlist |
| `DELETE` | `/referrals/{id}` | Remove from shortlist |
| `POST` | `/reindex` | Rebuild Chroma from Postgres |
| `GET` | `/health` | Health + disclaimer |

## Matching pipeline (LangGraph)

1. **`parse_needs`** — Extract location, service type, substances, insurance, language, population. Ask a clarifying question only when a critical field is ambiguous.
2. **`retrieve`** — Hybrid: hard filters on Postgres + semantic search in ChromaDB; combine so hard requirements are respected.
3. **`rank_and_explain`** — Score candidates, explain matched needs and gaps in plain language. Admit weak matches instead of forcing them.

## Safety note

Use this as a **resource routing** aid for staff workflows only. It is not a clinical decision support system. Directory and client data shipped with this repo are fake/synthetic for demo and evaluation.
