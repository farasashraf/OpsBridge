"""End-to-end OpsBridge orchestration pipeline with trace capture, HITL gating, and audit logging."""

import time
from typing import Any

from sqlalchemy.orm import Session

from app.models import AuditLog, ClientTenant, TraceStep, WorkflowRun
from app.services.erp_connector import apply_erp_mutation, evaluate_erp_action, lookup_erp_record
from app.services.llm_engine import extract_operational_intent
from app.services.vector_store import search_sops


def _evaluate_policy_gate(
    tenant: ClientTenant,
    extracted: dict[str, Any],
    proposed_action: dict[str, Any],
) -> tuple[str, str, str]:
    """Determine (status, risk_level, decision_reason) from tenant thresholds and hard safety flags."""
    flags: list[str] = proposed_action.get("flags", [])
    confidence = float(extracted.get("confidence", 0.0))
    amount = float(extracted.get("requested_amount", 0.0))
    intent = extracted.get("intent", "ambiguous_request")

    if extracted.get("injection_detected") or intent == "prompt_injection":
        return (
            "pending_approval",
            "high",
            "Prompt injection pattern detected; blocked from autonomous execution.",
        )
    if "DUPLICATE_INVOICE" in flags:
        return (
            "pending_approval",
            "high",
            f"Duplicate invoice {extracted.get('invoice_number')} already recorded in ERP; escalated to finance review.",
        )
    if "MISSING_ERP_REF" in flags:
        return (
            "pending_approval",
            "high",
            "No matching reservation or purchase order found in ERP; manual reconciliation required.",
        )
    if "PO_VARIANCE_EXCEEDED" in flags:
        var_pct = proposed_action.get("variance_pct")
        return (
            "pending_approval",
            "high",
            f"Invoice amount deviates by {var_pct}% from PO total (exceeds 5% tolerance); requires human approval.",
        )
    if "REFUND_EXCEEDS_PAID" in flags:
        return (
            "pending_approval",
            "high",
            "Requested refund exceeds reservation paid amount; escalated to duty manager.",
        )
    if "UNAPPROVED_VENDOR" in flags:
        return (
            "pending_approval",
            "high",
            "Vendor is not pre-approved in ERP master list; compliance approval required.",
        )
    if intent == "vip_upgrade":
        return (
            "pending_approval",
            "medium",
            "SOP-HOSP-04 requires Duty Manager sign-off for complimentary suite upgrades.",
        )
    if intent == "ambiguous_request":
        return (
            "pending_approval",
            "medium",
            "Ambiguous operational intent; routed to human operator for clarification.",
        )
    if confidence < tenant.confidence_threshold:
        return (
            "pending_approval",
            "medium",
            f"Extraction confidence ({confidence:.2f}) is below tenant threshold ({tenant.confidence_threshold:.2f}).",
        )
    if amount > tenant.auto_approve_max_amount:
        risk = "high" if amount > tenant.auto_approve_max_amount * 2.0 else "medium"
        return (
            "pending_approval",
            risk,
            f"Amount ({extracted.get('currency', 'USD')} {amount:,.2f}) exceeds tenant auto-approve limit ({tenant.auto_approve_max_amount:,.2f}).",
        )

    return (
        "auto_executed",
        "low",
        f"Passed all policy invariants (confidence {confidence:.2f} >= {tenant.confidence_threshold:.2f}, amount {amount:,.2f} <= {tenant.auto_approve_max_amount:,.2f}).",
    )


def run_workflow_pipeline(
    db: Session,
    tenant: ClientTenant,
    source_type: str,
    source_label: str,
    raw_input: str,
    persist: bool = True,
) -> WorkflowRun:
    """Execute all 6 stages of the OpsBridge pipeline and optionally persist to DB."""
    total_start = time.perf_counter()
    steps_data: list[dict[str, Any]] = []

    # Stage 1: Ingest
    t0 = time.perf_counter()
    normalized_text = " ".join(raw_input.split())
    steps_data.append(
        {
            "step_order": 1,
            "stage": "ingest",
            "status": "ok",
            "summary": f"Ingested {source_type} payload ({len(raw_input)} chars) for {tenant.name}.",
            "detail_json": {"source_type": source_type, "source_label": source_label, "char_count": len(raw_input)},
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
    )

    # Stage 2: Extract
    t0 = time.perf_counter()
    extracted_obj, llm_mode, est_cost = extract_operational_intent(raw_input, tenant.domain)
    extracted = extracted_obj.model_dump()
    steps_data.append(
        {
            "step_order": 2,
            "stage": "extract",
            "status": "warning" if extracted["injection_detected"] or extracted["confidence"] < tenant.confidence_threshold else "ok",
            "summary": f"Extracted '{extracted['intent']}' (confidence {extracted['confidence']:.2f}) via {llm_mode}.",
            "detail_json": extracted,
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
    )

    # Stage 3: ERP Lookup
    t0 = time.perf_counter()
    erp_record = lookup_erp_record(
        db,
        tenant_id=tenant.id,
        external_ref=extracted.get("external_ref"),
        counterparty=extracted.get("counterparty"),
    )
    proposed_action = evaluate_erp_action(tenant, erp_record, extracted)
    steps_data.append(
        {
            "step_order": 3,
            "stage": "erp_lookup",
            "status": "warning" if proposed_action["flags"] else "ok",
            "summary": (
                f"Matched ERP record {erp_record.external_ref} ({erp_record.status}). Flags: {proposed_action['flags'] or 'none'}."
                if erp_record
                else "No matching ERP record found."
            ),
            "detail_json": {
                "matched_ref": erp_record.external_ref if erp_record else None,
                "flags": proposed_action["flags"],
                "variance_pct": proposed_action["variance_pct"],
            },
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
    )

    # Stage 4: SOP RAG
    t0 = time.perf_counter()
    rag_query = f"{extracted['intent']} {extracted['requested_change']} {normalized_text[:200]}"
    citations = search_sops(db, tenant_id=tenant.id, query=rag_query, top_k=3)
    steps_data.append(
        {
            "step_order": 4,
            "stage": "sop_rag",
            "status": "ok" if citations else "warning",
            "summary": f"Retrieved {len(citations)} SOP policy citations (top: {citations[0]['doc_code'] if citations else 'none'}).",
            "detail_json": {"citations": citations},
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
    )

    # Stage 5: Policy Gate
    t0 = time.perf_counter()
    final_status, risk_level, decision_reason = _evaluate_policy_gate(tenant, extracted, proposed_action)
    steps_data.append(
        {
            "step_order": 5,
            "stage": "policy_gate",
            "status": "ok" if final_status == "auto_executed" else ("blocked" if risk_level == "high" else "warning"),
            "summary": decision_reason,
            "detail_json": {
                "decision": final_status,
                "risk_level": risk_level,
                "auto_approve_max_amount": tenant.auto_approve_max_amount,
                "confidence_threshold": tenant.confidence_threshold,
            },
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
    )

    # Stage 6: Execute or Queue
    t0 = time.perf_counter()
    if final_status == "auto_executed" and persist:
        before_snap, after_snap = apply_erp_mutation(db, erp_record, proposed_action)
        exec_summary = f"Auto-executed mutation on {erp_record.external_ref if erp_record else 'N/A'} and recorded audit log."
    elif final_status == "auto_executed":
        before_snap = proposed_action.get("before", {})
        after_snap = proposed_action.get("after", {})
        exec_summary = "Simulated auto-execution (eval mode, DB state preserved)."
    else:
        before_snap, after_snap = proposed_action.get("before", {}), proposed_action.get("after", {})
        exec_summary = "Queued in Human-in-the-Loop Approval Inbox awaiting operator sign-off."

    steps_data.append(
        {
            "step_order": 6,
            "stage": "execute",
            "status": "ok" if final_status == "auto_executed" else "warning",
            "summary": exec_summary,
            "detail_json": {"before": before_snap, "after": after_snap},
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
    )

    total_latency_ms = round((time.perf_counter() - total_start) * 1000.0, 2)

    workflow = WorkflowRun(
        tenant_id=tenant.id,
        source_type=source_type,
        source_label=source_label,
        raw_input=raw_input,
        extracted_json=extracted,
        matched_erp_ref=erp_record.external_ref if erp_record else None,
        proposed_action_json=proposed_action,
        policy_citations_json=citations,
        confidence_score=float(extracted["confidence"]),
        risk_level=risk_level,
        status=final_status,
        decision_reason=decision_reason,
        latency_ms=total_latency_ms,
        estimated_cost_usd=est_cost,
        llm_mode=llm_mode,
    )

    if persist:
        db.add(workflow)
        db.flush()
        for step in steps_data:
            db.add(TraceStep(workflow_run_id=workflow.id, **step))
        if final_status == "auto_executed":
            db.add(
                AuditLog(
                    tenant_id=tenant.id,
                    workflow_run_id=workflow.id,
                    actor="opsbridge-agent",
                    action=f"auto_execute:{proposed_action['action_type']}",
                    before_json=before_snap,
                    after_json=after_snap,
                    note=decision_reason,
                )
            )
        db.commit()
        db.refresh(workflow)

    return workflow
