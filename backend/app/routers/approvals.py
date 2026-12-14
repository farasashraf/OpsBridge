"""Human-in-the-Loop (HITL) approval queue and decision execution endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import AuditLog, ClientTenant, WorkflowRun
from app.schemas import ApprovalDecisionRequest, WorkflowRunOut
from app.services.erp_connector import apply_erp_mutation, lookup_erp_record

router = APIRouter(prefix="/api/approvals", tags=["approvals"])


@router.get("", response_model=list[WorkflowRunOut])
def list_approvals(
    tenant_slug: str | None = None,
    status: str = "pending_approval",
    db: Session = Depends(get_db),
) -> list[WorkflowRun]:
    query = (
        db.query(WorkflowRun)
        .options(joinedload(WorkflowRun.trace_steps))
        .order_by(WorkflowRun.id.desc())
    )
    if status != "all":
        query = query.filter(WorkflowRun.status == status)
    if tenant_slug:
        tenant = db.query(ClientTenant).filter(ClientTenant.slug == tenant_slug).first()
        if not tenant:
            raise HTTPException(status_code=404, detail=f"Tenant '{tenant_slug}' not found")
        query = query.filter(WorkflowRun.tenant_id == tenant.id)
    return query.limit(50).all()


@router.post("/{workflow_id}/decision", response_model=WorkflowRunOut)
def decide_approval(
    workflow_id: int,
    payload: ApprovalDecisionRequest,
    db: Session = Depends(get_db),
) -> WorkflowRun:
    wf = (
        db.query(WorkflowRun)
        .options(joinedload(WorkflowRun.trace_steps))
        .filter(WorkflowRun.id == workflow_id)
        .first()
    )
    if not wf:
        raise HTTPException(status_code=404, detail=f"Workflow {workflow_id} not found")
    if wf.status != "pending_approval":
        raise HTTPException(
            status_code=400,
            detail=f"Workflow {workflow_id} is already '{wf.status}', not 'pending_approval'",
        )

    proposed = wf.proposed_action_json or {}
    before_snap = proposed.get("before", {})
    after_snap = proposed.get("after", {})

    if payload.decision == "approve":
        erp_record = lookup_erp_record(
            db,
            tenant_id=wf.tenant_id,
            external_ref=wf.matched_erp_ref,
        )
        before_snap, after_snap = apply_erp_mutation(db, erp_record, proposed)
        wf.status = "approved"
        wf.decision_reason = f"Approved by {payload.reviewer_name}. {payload.note}".strip()
        action_name = f"hitl_approved:{proposed.get('action_type', 'update')}"
    else:
        wf.status = "rejected"
        wf.decision_reason = f"Rejected by {payload.reviewer_name}. {payload.note}".strip()
        after_snap = before_snap
        action_name = f"hitl_rejected:{proposed.get('action_type', 'update')}"

    db.add(wf)
    db.add(
        AuditLog(
            tenant_id=wf.tenant_id,
            workflow_run_id=wf.id,
            actor=f"reviewer:{payload.reviewer_name}",
            action=action_name,
            before_json=before_snap,
            after_json=after_snap,
            note=payload.note or wf.decision_reason,
        )
    )
    db.commit()
    db.refresh(wf)
    return wf
