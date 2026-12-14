"""ORM models for OpsBridge multi-tenant operations, RAG SOPs, ERP state, traces, and evals."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ClientTenant(Base):
    """Tenant configuration enabling one engine to serve multiple enterprise clients."""

    __tablename__ = "client_tenants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    domain: Mapped[str] = mapped_column(String(40), index=True)  # hospitality | procurement
    description: Mapped[str] = mapped_column(Text)
    auto_approve_max_amount: Mapped[float] = mapped_column(Float, default=300.0)
    confidence_threshold: Mapped[float] = mapped_column(Float, default=0.85)
    webhook_target_url: Mapped[str] = mapped_column(String(255))
    config_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    sops: Mapped[list["SopDocument"]] = relationship(
        back_populates="tenant", cascade="all, delete-orphan"
    )
    erp_records: Mapped[list["MockErpRecord"]] = relationship(
        back_populates="tenant", cascade="all, delete-orphan"
    )
    workflows: Mapped[list["WorkflowRun"]] = relationship(
        back_populates="tenant", cascade="all, delete-orphan"
    )


class SopDocument(Base):
    """Indexed client SOP / policy document used for semantic RAG citations."""

    __tablename__ = "sop_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("client_tenants.id"), index=True)
    doc_code: Mapped[str] = mapped_column(String(40), index=True)
    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(80))
    content: Mapped[str] = mapped_column(Text)
    embedding_json: Mapped[list[float]] = mapped_column(JSON, default=list)

    tenant: Mapped["ClientTenant"] = relationship(back_populates="sops")


class MockErpRecord(Base):
    """Mock client ERP / PMS system-of-record entry mutated by OpsBridge workflows."""

    __tablename__ = "mock_erp_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("client_tenants.id"), index=True)
    record_type: Mapped[str] = mapped_column(String(40))  # reservation | purchase_order | vendor_invoice
    external_ref: Mapped[str] = mapped_column(String(60), index=True)
    counterparty_name: Mapped[str] = mapped_column(String(160))
    amount: Mapped[float] = mapped_column(Float, default=0.0)
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    status: Mapped[str] = mapped_column(String(60))
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    tenant: Mapped["ClientTenant"] = relationship(back_populates="erp_records")


class WorkflowRun(Base):
    """Single end-to-end execution of OpsBridge intake, extraction, RAG, gating, and execution."""

    __tablename__ = "workflow_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("client_tenants.id"), index=True)
    source_type: Mapped[str] = mapped_column(String(30))  # email | pdf | webhook
    source_label: Mapped[str] = mapped_column(String(160))
    raw_input: Mapped[str] = mapped_column(Text)
    extracted_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    matched_erp_ref: Mapped[str | None] = mapped_column(String(60), nullable=True)
    proposed_action_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    policy_citations_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0)
    risk_level: Mapped[str] = mapped_column(String(20), default="medium")  # low | medium | high
    status: Mapped[str] = mapped_column(String(40), index=True)  # auto_executed | pending_approval | approved | rejected | failed
    decision_reason: Mapped[str] = mapped_column(Text)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    llm_mode: Mapped[str] = mapped_column(String(20), default="demo")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    tenant: Mapped["ClientTenant"] = relationship(back_populates="workflows")
    trace_steps: Mapped[list["TraceStep"]] = relationship(
        back_populates="workflow_run",
        cascade="all, delete-orphan",
        order_by="TraceStep.step_order",
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        back_populates="workflow_run", cascade="all, delete-orphan"
    )


class TraceStep(Base):
    """Individual pipeline stage trace for observability."""

    __tablename__ = "trace_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    workflow_run_id: Mapped[int] = mapped_column(ForeignKey("workflow_runs.id"), index=True)
    step_order: Mapped[int] = mapped_column(Integer)
    stage: Mapped[str] = mapped_column(String(40))  # ingest | extract | erp_lookup | sop_rag | policy_gate | execute
    status: Mapped[str] = mapped_column(String(20))  # ok | warning | blocked
    summary: Mapped[str] = mapped_column(Text)
    detail_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    duration_ms: Mapped[float] = mapped_column(Float, default=0.0)

    workflow_run: Mapped["WorkflowRun"] = relationship(back_populates="trace_steps")


class AuditLog(Base):
    """Immutable audit log of all automated and human-approved ERP mutations."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("client_tenants.id"), index=True)
    workflow_run_id: Mapped[int] = mapped_column(ForeignKey("workflow_runs.id"), index=True)
    actor: Mapped[str] = mapped_column(String(100))
    action: Mapped[str] = mapped_column(String(100))
    before_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    after_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    workflow_run: Mapped["WorkflowRun"] = relationship(back_populates="audit_logs")


class EvalRun(Base):
    """Persisted golden-dataset evaluation metrics and per-case results."""

    __tablename__ = "eval_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    llm_mode: Mapped[str] = mapped_column(String(20))
    total_cases: Mapped[int] = mapped_column(Integer)
    passed_cases: Mapped[int] = mapped_column(Integer)
    pass_rate: Mapped[float] = mapped_column(Float)
    extraction_accuracy: Mapped[float] = mapped_column(Float)
    routing_accuracy: Mapped[float] = mapped_column(Float)
    citation_hit_rate: Mapped[float] = mapped_column(Float)
    p95_latency_ms: Mapped[float] = mapped_column(Float)
    avg_cost_usd: Mapped[float] = mapped_column(Float)
    results_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
