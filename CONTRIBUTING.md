# Contributing to OpsBridge

Thank you for your interest in contributing to **OpsBridge**!

## Prerequisites

- **Python** 3.12+
- **Node.js** 20+ and `npm`
- **Docker** (optional, for running PostgreSQL + `pgvector` via `docker compose up --build`)

## Local Development Setup

### Backend (FastAPI + SQLite fallback)

```bash
cd backend
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# macOS / Linux
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Run the backend API tests and 32-case golden evaluation suite:

```bash
cd backend
pytest tests -v
```

### Frontend (Next.js 15 + TypeScript)

```bash
cd frontend
npm install
npm run dev
```

Verify TypeScript types and the production build before opening a pull request:

```bash
cd frontend
npx tsc --noEmit
npm run build
```

## Pull Request Workflow

1. Fork the repository and create a feature or bugfix branch from `main`.
2. Keep changes focused and well-scoped.
3. Add or update tests and evaluation cases in `backend/tests/` or `backend/evals/` for behavioral changes.
4. Ensure all CI checks pass (`pytest tests -v`, `npx tsc --noEmit`, and `npm run build`).
5. Never commit `.env` files, API keys, or local SQLite `*.db` artifacts.
6. Open a pull request against `main` using the PR template and describe what changed and how you verified it.

## Reporting Bugs & Requesting Features

Please use the GitHub issue templates for bug reports and feature requests. For security vulnerabilities, see [SECURITY.md](SECURITY.md) instead of opening a public issue.
