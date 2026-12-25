# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- OSS community health documentation (`CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`).
- GitHub issue templates (`bug_report.md`, `feature_request.md`) and pull request template.
- Weekly Dependabot configuration for `pip` (`/backend`), `npm` (`/frontend`), and `github-actions` (`/`).
- CI status and MIT license badges in `README.md`.

## [0.1.0] - 2026-12-25

### Added
- Multi-tenant AI operations workbench with **Al Noor Hospitality (Abu Dhabi)** and **GulfLine Logistics & Procurement** workspaces configured dynamically (`auto_approve_max_amount`, `confidence_threshold`).
- Six-stage ingestion-to-execution pipeline: ingest (emails, PDFs, webhooks), strict Pydantic-validated structured LLM extraction, live ERP/PMS reconciliation, SOP vector RAG citations, policy & risk gate, and auto-execution with immutable audit logging.
- Human-in-the-Loop (HITL) approval queue with diff view for flagged, high-value, or prompt-injection mutations.
- Deterministic offline demo mode (`LLM_PROVIDER=demo`) and live OpenAI structured JSON mode (`LLM_PROVIDER=openai`).
- Policy invariants detecting PO price mismatches (>5% tolerance), duplicate invoices, unapproved vendors, missing ERP references, and adversarial prompt-injection overrides.
- 32-case automated golden evaluation suite measuring pass rate, extraction accuracy, routing accuracy, SOP citation hit rate, P95 latency, and estimated cost per run.
- Next.js 15 (App Router), TypeScript, Tailwind CSS frontend and FastAPI / Pydantic v2 / SQLAlchemy 2.0 backend with PostgreSQL + `pgvector` Docker Compose setup and local SQLite fallback.
- GitHub Actions CI (`OpsBridge CI`) running `pytest tests -v`, `npx tsc --noEmit`, and `npm run build`.
- MIT License.
