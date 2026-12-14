"""Immutable audit log endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog, ClientTenant
from app.schemas import AuditLogOut

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("", response_model=list[AuditLogOut])
def list_audit_logs(
    tenant_slug: str | None = None,
    limit: int = 50,
    db: Session = Depends(get_db),
) -> list[AuditLog]:
    query = db.query(AuditLog).order_by(AuditLog.id.desc())
    if tenant_slug:
        tenant = db.query(ClientTenant).filter(ClientTenant.slug == tenant_slug).first()
        if not tenant:
            raise HTTPException(status_code=404, detail=f"Tenant '{tenant_slug}' not found")
        query = query.filter(AuditLog.tenant_id == tenant.id)
    return query.limit(min(limit, 100)).all()
