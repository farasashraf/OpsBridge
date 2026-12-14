"""Tenant configuration, SOP policy library, and mock ERP endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ClientTenant, MockErpRecord, SopDocument
from app.schemas import ErpRecordOut, SopDocumentOut, TenantOut, TenantUpdate

router = APIRouter(prefix="/api/tenants", tags=["tenants"])


def _get_tenant_or_404(db: Session, slug: str) -> ClientTenant:
    tenant = db.query(ClientTenant).filter(ClientTenant.slug == slug).first()
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant '{slug}' not found")
    return tenant


@router.get("", response_model=list[TenantOut])
def list_tenants(db: Session = Depends(get_db)) -> list[ClientTenant]:
    return db.query(ClientTenant).order_by(ClientTenant.id).all()


@router.patch("/{slug}", response_model=TenantOut)
def update_tenant(
    slug: str,
    payload: TenantUpdate,
    db: Session = Depends(get_db),
) -> ClientTenant:
    tenant = _get_tenant_or_404(db, slug)
    if payload.auto_approve_max_amount is not None:
        tenant.auto_approve_max_amount = payload.auto_approve_max_amount
    if payload.confidence_threshold is not None:
        tenant.confidence_threshold = payload.confidence_threshold
    if payload.webhook_target_url is not None:
        tenant.webhook_target_url = payload.webhook_target_url
    if payload.config_json is not None:
        tenant.config_json = payload.config_json
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return tenant


@router.get("/{slug}/sops", response_model=list[SopDocumentOut])
def list_tenant_sops(slug: str, db: Session = Depends(get_db)) -> list[SopDocument]:
    tenant = _get_tenant_or_404(db, slug)
    return (
        db.query(SopDocument)
        .filter(SopDocument.tenant_id == tenant.id)
        .order_by(SopDocument.doc_code)
        .all()
    )


@router.get("/{slug}/erp-records", response_model=list[ErpRecordOut])
def list_tenant_erp_records(slug: str, db: Session = Depends(get_db)) -> list[MockErpRecord]:
    tenant = _get_tenant_or_404(db, slug)
    return (
        db.query(MockErpRecord)
        .filter(MockErpRecord.tenant_id == tenant.id)
        .order_by(MockErpRecord.external_ref)
        .all()
    )
