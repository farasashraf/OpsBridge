"""Mock ERP / PMS connector for looking up records, checking invariants, and applying mutations."""

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models import ClientTenant, MockErpRecord


def lookup_erp_record(
    db: Session,
    tenant_id: int,
    external_ref: str | None,
    counterparty: str | None = None,
) -> MockErpRecord | None:
    """Find an ERP/PMS record by exact external_ref or partial counterparty match."""
    if external_ref:
        record = (
            db.query(MockErpRecord)
            .filter(
                MockErpRecord.tenant_id == tenant_id,
                MockErpRecord.external_ref == external_ref.upper().strip(),
            )
            .first()
        )
        if record:
            return record

    if counterparty:
        needle = counterparty.strip().lower()
        if len(needle) >= 3:
            candidates = (
                db.query(MockErpRecord)
                .filter(MockErpRecord.tenant_id == tenant_id)
                .all()
            )
            for rec in candidates:
                if needle in rec.counterparty_name.lower():
                    return rec

    return None


def evaluate_erp_action(
    tenant: ClientTenant,
    record: MockErpRecord | None,
    extracted: dict[str, Any],
) -> dict[str, Any]:
    """Validate extracted intent against live ERP state and construct proposed mutation diff."""
    flags: list[str] = []
    intent = extracted.get("intent", "ambiguous_request")
    requested_amount = float(extracted.get("requested_amount") or 0.0)
    invoice_number = extracted.get("invoice_number")
    variance_pct: float | None = None

    if record is None:
        flags.append("MISSING_ERP_REF")
        return {
            "action_type": intent,
            "target_ref": extracted.get("external_ref"),
            "erp_found": False,
            "flags": flags,
            "variance_pct": None,
            "before": {},
            "after": {
                "proposed_status": "manual_reconciliation_required",
                "requested_change": extracted.get("requested_change"),
                "requested_amount": requested_amount,
            },
        }

    payload = deepcopy(record.payload_json or {})
    before_snapshot = {
        "external_ref": record.external_ref,
        "record_type": record.record_type,
        "counterparty_name": record.counterparty_name,
        "amount": record.amount,
        "currency": record.currency,
        "status": record.status,
        "payload": payload,
    }

    after_payload = deepcopy(payload)
    new_status = record.status
    new_amount = record.amount

    # Domain-specific invariant checks
    paid_invoices: list[str] = [str(x).upper() for x in payload.get("paid_invoices", [])]
    if invoice_number and invoice_number.upper() in paid_invoices:
        flags.append("DUPLICATE_INVOICE")

    if payload.get("vendor_approved") is False or intent == "vendor_onboarding":
        flags.append("UNAPPROVED_VENDOR")

    if (
        tenant.domain == "procurement"
        and record.record_type == "purchase_order"
        and intent in {"invoice_approval", "po_amendment"}
        and requested_amount > 0
    ):
        if record.amount > 0:
            variance_pct = round(((requested_amount - record.amount) / record.amount) * 100.0, 2)
            if abs(variance_pct) > 5.0:
                flags.append("PO_VARIANCE_EXCEEDED")

    if tenant.domain == "hospitality" and intent == "refund_request" and requested_amount > record.amount:
        flags.append("REFUND_EXCEEDS_PAID")

    # Build proposed mutation
    if intent == "late_checkout":
        new_status = "late_checkout_approved"
        after_payload["checkout_time"] = extracted.get("requested_time") or "15:00"
        after_payload["fee_added"] = requested_amount
        new_amount = round(record.amount + requested_amount, 2)
    elif intent == "booking_modification":
        new_status = "modified_confirmed"
        after_payload["last_modification"] = extracted.get("requested_change")
        if requested_amount > 0:
            new_amount = round(record.amount + requested_amount, 2)
    elif intent == "refund_request":
        new_status = "refund_processed"
        after_payload["refunded_amount"] = round(
            float(after_payload.get("refunded_amount", 0.0)) + requested_amount, 2
        )
        new_amount = max(0.0, round(record.amount - requested_amount, 2))
    elif intent == "vip_upgrade":
        new_status = "suite_upgrade_assigned"
        after_payload["room_tier"] = "Executive Suite"
        after_payload["upgrade_note"] = extracted.get("requested_change")
    elif intent == "invoice_approval":
        new_status = "invoice_approved_for_payment"
        if invoice_number:
            paid_list = list(after_payload.get("paid_invoices", []))
            if invoice_number.upper() not in [x.upper() for x in paid_list]:
                paid_list.append(invoice_number.upper())
            after_payload["paid_invoices"] = paid_list
        if requested_amount > 0:
            after_payload["last_approved_invoice_amount"] = requested_amount
    elif intent == "po_amendment":
        new_status = "po_amended"
        if requested_amount > 0:
            new_amount = round(requested_amount, 2)
        after_payload["amendment_note"] = extracted.get("requested_change")
    elif intent == "rush_order":
        new_status = "expedited_dispatch"
        after_payload["priority"] = "rush"
        if requested_amount > 0:
            after_payload["expedite_fee"] = requested_amount
            new_amount = round(record.amount + requested_amount, 2)
    else:
        new_status = "flagged_for_review"
        after_payload["review_note"] = extracted.get("requested_change")

    after_snapshot = {
        "external_ref": record.external_ref,
        "record_type": record.record_type,
        "counterparty_name": record.counterparty_name,
        "amount": new_amount,
        "currency": record.currency,
        "status": new_status,
        "payload": after_payload,
    }

    return {
        "action_type": intent,
        "target_ref": record.external_ref,
        "erp_found": True,
        "flags": flags,
        "variance_pct": variance_pct,
        "before": before_snapshot,
        "after": after_snapshot,
    }


def apply_erp_mutation(
    db: Session,
    record: MockErpRecord | None,
    proposed_action: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Persist proposed mutation to MockErpRecord and return (before, after)."""
    before = proposed_action.get("before", {})
    after = proposed_action.get("after", {})

    if record is None or not proposed_action.get("erp_found"):
        return before, after

    record.status = str(after.get("status", record.status))
    record.amount = float(after.get("amount", record.amount))
    record.payload_json = deepcopy(after.get("payload", record.payload_json))
    record.updated_at = datetime.now(timezone.utc)
    db.add(record)
    return before, after
