"""FastAPI application entrypoint for OpsBridge."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import SessionLocal, get_db_dialect, init_db
from app.routers import approvals, audit, evals, tenants, workflows
from app.schemas import HealthResponse
from app.seed import seed_database


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Multi-tenant AI Operations & Integration Workbench with RAG SOP citations, HITL approvals, and evals.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tenants.router)
app.include_router(workflows.router)
app.include_router(approvals.router)
app.include_router(evals.router)
app.include_router(audit.router)


@app.get("/api/health", response_model=HealthResponse, tags=["system"])
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        db_dialect=get_db_dialect(),
        llm_mode=settings.effective_llm_mode,
        version=settings.app_version,
    )
