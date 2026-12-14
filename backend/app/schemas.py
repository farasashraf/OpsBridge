"""Pydantic v2 request and response schemas for OpsBridge."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    status: str
    db_dialect: str
    llm_mode: str
    version: str


class TenantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str
    domain: str
    description: str
    auto_approve_max_amount: float
    confidence_threshold: float
    webhook_target_url: str
    config_json: dict[str, Any]
    created_at: datetime


class TenantUpdate(BaseModel):
    auto_approve_max_amount: float | None = Field(default=None, ge=0, le=100000)
    confidence_threshold: float | None = Field(default=None, ge=0.1, le=0.99)
    webhook_target_url: str | None = None
    config_json: dict[str, Any] | None = None


class SopDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: int
    doc_code: str
    title: str
    category: str
    content: str


class ErpRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: int
    record_type: str
    external_ref: str
    counterparty_name: str
    amount: float
    currency: str
    status: str
    payload_json: dict[str, Any]
    updated_at: datetime


class TraceStepOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    step_order: int
    stage: str
    status: str
    summary: str
    detail_json: dict[str, Any]
    duration_ms: float


class PolicyCitation(BaseModel):
    doc_code: str
    title: str
    category: str
    score: float
    excerpt: str


class WorkflowIngestRequest(BaseModel):
    tenant_slug: str
    source_type: Literal["email", "pdf", "webhook"] = "email"
    source_label: str = "Manual Operational Request"
    raw_input: str = Field(min_length=5, max_length=25000)


class WorkflowRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: int
    source_type: str
    source_label: str
    raw_input: str
    extracted_json: dict[str, Any]
    matched_erp_ref: str | None
    proposed_action_json: dict[str, Any]
    policy_citations_json: list[dict[str, Any]]
    confidence_score: float
    risk_level: str
    status: str
    decision_reason: str
    latency_ms: float
    estimated_cost_usd: float
    llm_mode: str
    created_at: datetime
    trace_steps: list[TraceStepOut] = []


class ScenarioTemplateOut(BaseModel):
    id: str
    tenant_slug: str
    title: str
    description: str
    source_type: Literal["email", "pdf", "webhook"]
    source_label: str
    expected_outcome: str
    raw_input: str


class ApprovalDecisionRequest(BaseModel):
    decision: Literal["approve", "reject"]
    reviewer_name: str = Field(default="Farras Ashraf", min_length=2, max_length=100)
    note: str = Field(default="", max_length=1000)


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: int
    workflow_run_id: int
    actor: str
    action: str
    before_json: dict[str, Any]
    after_json: dict[str, Any]
    note: str
    created_at: datetime


class EvalRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    llm_mode: str
    total_cases: int
    passed_cases: int
    pass_rate: float
    extraction_accuracy: float
    routing_accuracy: float
    citation_hit_rate: float
    p95_latency_ms: float
    avg_cost_usd: float
    results_json: list[dict[str, Any]]
    created_at: datetime
