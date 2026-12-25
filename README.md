# OpsBridge — Multi-Tenant AI Operations & Integration Workbench

[![OpsBridge CI](https://github.com/farasashraf/OpsBridge/actions/workflows/ci.yml/badge.svg)](https://github.com/farasashraf/OpsBridge/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**OpsBridge** is a Forward Deployed Engineering (FDE) platform that ingests unstructured operational inputs (emails, PDFs, webhooks), extracts strict Pydantic-validated intent, reconciles against live client ERP/PMS state, retrieves SOP policy citations via vector RAG, gates risky mutations behind a Human-in-the-Loop (HITL) approval queue, and benchmarks reliability with a 32-case automated evaluation suite.

---

## Architecture

```mermaid
flowchart LR
    A[Email / PDF / Webhook] --> B[Stage 1: Ingest]
    B --> C[Stage 2: Structured LLM Extraction]
    C --> D[Stage 3: Client ERP / PMS Lookup]
    D --> E[Stage 4: SOP Vector RAG Citations]
    E --> F{Stage 5: Policy & Risk Gate}
    F -->|Low Risk & Within Cap| G[Stage 6: Auto-Execute + Audit Log]
    F -->|Flagged / High Value / Injection| H[HITL Approval Queue + Diff View]
    H -->|Approve| G
    H -->|Reject| I[Immutable Audit Log]
```

### Key Capabilities
- **Multi-Tenant via Configuration:** Pre-loaded with two distinct enterprise workspaces (**Al Noor Hospitality (Abu Dhabi)** and **GulfLine Logistics & Procurement**). Update `auto_approve_max_amount` and `confidence_threshold` live in the UI without code changes.
- **Zero-Key Demo Mode + Live OpenAI Mode:** Runs deterministically offline with `LLM_PROVIDER=demo` (default) or switches seamlessly to OpenAI structured JSON outputs when `LLM_PROVIDER=openai` and `OPENAI_API_KEY` are set.
- **Policy Invariants & Security Guardrails:** Detects PO price mismatches (>5% tolerance), duplicate invoices, unapproved vendors, missing ERP references, and adversarial prompt-injection overrides.
- **32-Case Automated Eval Suite:** Measures end-to-end pass rate, extraction accuracy, routing accuracy, SOP citation hit rate, P95 latency, and estimated cost per run in CI.

---

## Tech Stack
- **Frontend:** Next.js 15 (App Router), TypeScript, Tailwind CSS, Lucide Icons
- **Backend:** Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0, `pypdf`
- **Database:** PostgreSQL + `pgvector` (Docker) or zero-setup local SQLite fallback
- **CI/CD & Packaging:** Docker Compose, GitHub Actions (`pytest` + `tsc` + `next build`)

---

## Quick Start

### Option 1: Docker Compose (PostgreSQL + pgvector)
```bash
cp .env.example .env
docker compose up --build
```
- Frontend UI: `http://localhost:3000`
- FastAPI Docs: `http://localhost:8000/docs`

### Option 2: Local Development (No Docker Required)

**1. Backend (FastAPI + SQLite)**
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

**2. Frontend (Next.js)**
```bash
cd frontend
npm install
npm run dev
```

**3. Run Tests & 32-Case Evaluation Suite**
```bash
cd backend
.\.venv\Scripts\pytest.exe tests -v
```

---

## Contributing & Security
- See [CONTRIBUTING.md](CONTRIBUTING.md) for local setup, testing commands, and pull request guidelines.
- See [SECURITY.md](SECURITY.md) to privately report security vulnerabilities.
- See [CHANGELOG.md](CHANGELOG.md) for release notes and version history.
