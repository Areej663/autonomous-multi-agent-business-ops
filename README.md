# Autonomous Multi-Agent Business Operations System

An advanced Agentic AI application where specialist AI agents work together on a
business goal: planning, delegation, tool calling, agent communication, memory,
execution tracking, and human approval. This is a real coding project — no fake
data, no simulated agent execution. If the LLM is not configured, the system
says so honestly instead of inventing results.

**Current version: Phase 1 foundation v0.1.0**

## Architecture

```
User (React + TypeScript, Vite)
        |  REST API
FastAPI backend (Python)
        |
LangGraph agent graph  --->  LLM provider layer (Gemini | OpenAI | local)
        |
PostgreSQL (goals, tasks, agent_runs, tool_calls, approvals, reports, memories)
```

Agents: Orchestrator, Research, Data Analyst, Planning, Report Writer, QA.
Phase 1 activates the **Planning Agent** for real: submit a goal, the agent
calls the LLM through LangGraph, and the generated tasks are saved with full
execution tracking. Later phases add the remaining agents to the same graph.

## Phase 1 scope (done)

- Backend: FastAPI, env-based config, LLM provider abstraction (Gemini real
  implementation; OpenAI/local via OpenAI-compatible API), SQLAlchemy models
  for goals/tasks/runs/tool calls/approvals/reports/memories, `/health`,
  goals CRUD, `POST /goals/{id}/plan` running the real Planning Agent.
- Frontend: React + TypeScript + Vite, goal creation, goals list, goal detail
  with tasks and agent runs, honest backend/LLM status. No mock data.
- PostgreSQL via Docker Compose; SQLite documented dev fallback.
- Backend tests with mocked LLM.

Later phases: Orchestrator routing + Research/Data Analyst/Report/QA agents,
tool calling (web, files, CSV/SQL), human approval UI, long-term memory use,
live execution streaming.

## Prerequisites (Windows)

- Python 3.11+ (check: `py --version`)
- Node.js LTS (check: `node --version`; if missing, install from nodejs.org)
- Docker Desktop (optional, only for PostgreSQL; SQLite fallback works without it)
- A free Gemini API key from Google AI Studio (never share it in chat or code)

## Run it in VS Code (step by step)

1. Open this project folder in VS Code.
2. Start PostgreSQL (optional but recommended): in a terminal at project root run
   `docker compose up -d`. No Docker? Skip this and use the SQLite line in `.env`.
3. Backend terminal:
   ```
   cd backend
   py -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   copy .env.example .env
   ```
   Open `backend/.env`, paste your Gemini key after `LLM_API_KEY=`.
   If you skipped Docker, comment the PostgreSQL `DATABASE_URL` line and
   uncomment the SQLite line.
4. Start backend: `uvicorn app.main:app --reload --port 8000`
   Check: open http://localhost:8000/health — it should show
   "Phase 1 foundation v0.1.0", database connected, LLM configured true.
5. Frontend terminal (new terminal):
   ```
   cd frontend
   npm install
   npm run dev
   ```
   Open http://localhost:5173
6. Create a goal, then click **Run Planning Agent**. Real tasks from the LLM
   appear under the goal. Without a key you will see an honest
   "LLM not configured" error — that is correct behaviour, not a bug.

## Tests

```
cd backend
venv\Scripts\activate
py -m pytest tests -q
cd ..\frontend
npm run build
```

## Configuration

All settings are environment variables in `backend/.env` (see `.env.example`):
`LLM_PROVIDER` (gemini|openai|local), `LLM_API_KEY`, `LLM_MODEL`,
`LLM_BASE_URL` (OpenAI/local), `DATABASE_URL`, `CORS_ORIGINS`.
Switching provider later = change these values only. Keys are never hardcoded
and `.env` is git-ignored. No paid services are required; Gemini free tier is
enough for development.

## Troubleshooting

- `py` not recognized: install Python and tick "Add python.exe to PATH", reopen VS Code.
- Port already in use: stop the old server (Ctrl+C) or use another `--port`.
- Database connection error: is Docker running and `docker compose up -d` done?
  Or switch `DATABASE_URL` to the SQLite fallback line.
- "LLM not configured": `LLM_API_KEY` is empty in `backend/.env`, or the backend
  was not restarted after editing `.env`.
- Frontend cannot reach backend: backend must be running on port 8000;
  check http://localhost:8000/health in the browser.
