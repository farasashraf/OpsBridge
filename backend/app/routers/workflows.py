"""Workflow intake, PDF/TXT upload, simulation scenarios, and trace inspection endpoints."""

from io import BytesIO

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pypdf import PdfReader
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import ClientTenant, WorkflowRun
from app.schemas import ScenarioTemplateOut, WorkflowIngestRequest, WorkflowRunOut
from app.seed import SCENARIO_TEMPLATES
from app.services.pipeline import run_workflow_pipeline

router = APIRouter(prefix="/api/workflows", tags=["workflows"])


@router.get("", response_model=list[WorkflowRunOut])
def list_workflows(
    tenant_slug: str | None = None,
    limit: int = 40,
    db: Session = Depends(get_db),
) -> list[WorkflowRun]:
    query = (
        db.query(WorkflowRun)
        .options(joinedload(WorkflowRun.trace_steps))
        .order_by(WorkflowRun.id.desc())
    )
    if tenant_slug:
        tenant = db.query(ClientTenant).filter(ClientTenant.slug == tenant_slug).first()
        if not tenant:
            raise HTTPException(status_code=404, detail=f"Tenant '{tenant_slug}' not found")
        query = query.filter(WorkflowRun.tenant_id == tenant.id)
    return query.limit(min(limit, 100)).all()


@router.get("/scenarios", response_model=list[ScenarioTemplateOut])
def list_scenarios(tenant_slug: str | None = None) -> list[dict]:
    if tenant_slug:
        return [s for s in SCENARIO_TEMPLATES if s["tenant_slug"] == tenant_slug]
    return SCENARIO_TEMPLATES


@router.get("/{workflow_id}", response_model=WorkflowRunOut)
def get_workflow(workflow_id: int, db: Session = Depends(get_db)) -> WorkflowRun:
    wf = (
        db.query(WorkflowRun)
        .options(joinedload(WorkflowRun.trace_steps))
        .filter(WorkflowRun.id == workflow_id)
        .first()
    )
    if not wf:
        raise HTTPException(status_code=404, detail=f"Workflow {workflow_id} not found")
    return wf


@router.post("/ingest", response_model=WorkflowRunOut)
def ingest_workflow(
    payload: WorkflowIngestRequest,
    db: Session = Depends(get_db),
) -> WorkflowRun:
    tenant = db.query(ClientTenant).filter(ClientTenant.slug == payload.tenant_slug).first()
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant '{payload.tenant_slug}' not found")

    return run_workflow_pipeline(
        db,
        tenant=tenant,
        source_type=payload.source_type,
        source_label=payload.source_label,
        raw_input=payload.raw_input,
        persist=True,
    )


@router.post("/ingest-file", response_model=WorkflowRunOut)
async def ingest_workflow_file(
    tenant_slug: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> WorkflowRun:
    tenant = db.query(ClientTenant).filter(ClientTenant.slug == tenant_slug).first()
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant '{tenant_slug}' not found")

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    filename = file.filename or "uploaded_document"
    lower_name = filename.lower()

    if lower_name.endswith(".pdf"):
        try:
            reader = PdfReader(BytesIO(raw_bytes))
            extracted_pages = [page.extract_text() or "" for page in reader.pages]
            text_content = "\n".join(extracted_pages).strip()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Failed to parse PDF: {exc}") from exc
        source_type = "pdf"
    else:
        text_content = raw_bytes.decode("utf-8", errors="replace").strip()
        source_type = "email"

    if len(text_content) < 5:
        raise HTTPException(status_code=400, detail="Could not extract readable text from uploaded file")

    return run_workflow_pipeline(
        db,
        tenant=tenant,
        source_type=source_type,
        source_label=filename,
        raw_input=text_content[:25000],
        persist=True,
    )


@router.post("/simulate/{scenario_id}", response_model=WorkflowRunOut)
def simulate_scenario(scenario_id: str, db: Session = Depends(get_db)) -> WorkflowRun:
    scenario = next((s for s in SCENARIO_TEMPLATES if s["id"] == scenario_id), None)
    if not scenario:
        raise HTTPException(status_code=404, detail=f"Scenario '{scenario_id}' not found")

    tenant = db.query(ClientTenant).filter(ClientTenant.slug == scenario["tenant_slug"]).first()
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant '{scenario['tenant_slug']}' not found")

    return run_workflow_pipeline(
        db,
        tenant=tenant,
        source_type=scenario["source_type"],
        source_label=scenario["source_label"],
        raw_input=scenario["raw_input"],
        persist=True,
    )
