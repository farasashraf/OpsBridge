"""End-to-end API, HITL mutation, audit log, and evaluation suite tests for OpsBridge."""

import os
import tempfile

import pytest
from fastapi.testclient import TestClient

# Point tests to an isolated temporary SQLite database before importing app
_TEMP_DB = os.path.join(tempfile.gettempdir(), "opsbridge_test.db")
if os.path.exists(_TEMP_DB):
    os.remove(_TEMP_DB)
os.environ["DATABASE_URL"] = f"sqlite:///{_TEMP_DB}"
os.environ["LLM_PROVIDER"] = "demo"

from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c
    engine.dispose()
    if os.path.exists(_TEMP_DB):
        os.remove(_TEMP_DB)


def test_health_and_seeded_tenants(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["llm_mode"] == "demo"

    tenants_res = client.get("/api/tenants")
    assert tenants_res.status_code == 200
    tenants = tenants_res.json()
    assert len(tenants) == 2
    slugs = {t["slug"] for t in tenants}
    assert slugs == {"al-noor-hospitality", "gulfline-procurement"}


def test_auto_execute_and_hitl_approval_flow(client: TestClient):
    # 1. Simulate standard late checkout -> auto_executed
    sim_ok = client.post("/api/workflows/simulate/hosp-late-checkout")
    assert sim_ok.status_code == 200
    wf_ok = sim_ok.json()
    assert wf_ok["status"] == "auto_executed"
    assert wf_ok["matched_erp_ref"] == "RES-4821"
    assert len(wf_ok["trace_steps"]) == 6
    assert len(wf_ok["policy_citations_json"]) >= 1

    # 2. Simulate high refund -> pending_approval
    sim_hitl = client.post("/api/workflows/simulate/hosp-high-refund")
    assert sim_hitl.status_code == 200
    wf_hitl = sim_hitl.json()
    assert wf_hitl["status"] == "pending_approval"
    assert wf_hitl["risk_level"] in {"medium", "high"}

    # 3. Approve it via HITL endpoint and check ERP mutation + audit log
    approve_res = client.post(
        f"/api/approvals/{wf_hitl['id']}/decision",
        json={"decision": "approve", "reviewer_name": "Farras Ashraf", "note": "Verified HVAC ticket"},
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "approved"

    audit_res = client.get("/api/audit?tenant_slug=al-noor-hospitality")
    assert audit_res.status_code == 200
    logs = audit_res.json()
    assert any(log["workflow_run_id"] == wf_hitl["id"] and "hitl_approved" in log["action"] for log in logs)


def test_file_upload_and_tenant_threshold_update(client: TestClient):
    # Upload plain text invoice
    files = {"file": ("invoice_note.txt", b"Vendor Oasis Hardware Trading PO-9017 invoice INV-2026-777 total $1,105.00 USD", "text/plain")}
    upload_res = client.post(
        "/api/workflows/ingest-file",
        data={"tenant_slug": "gulfline-procurement"},
        files=files,
    )
    assert upload_res.status_code == 200
    assert upload_res.json()["status"] == "auto_executed"

    # Update tenant auto_approve_max_amount to 500 -> same $1,105 should escalate
    patch_res = client.patch(
        "/api/tenants/gulfline-procurement",
        json={"auto_approve_max_amount": 500.0},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["auto_approve_max_amount"] == 500.0

    ingest_res = client.post(
        "/api/workflows/ingest",
        json={
            "tenant_slug": "gulfline-procurement",
            "source_type": "email",
            "source_label": "Threshold Test",
            "raw_input": "Vendor Oasis Hardware Trading PO-9017 invoice INV-2026-778 total $1,105.00 USD",
        },
    )
    assert ingest_res.status_code == 200
    assert ingest_res.json()["status"] == "pending_approval"

    # Restore original threshold so eval suite runs on baseline config
    restore_res = client.patch(
        "/api/tenants/gulfline-procurement",
        json={"auto_approve_max_amount": 1500.0},
    )
    assert restore_res.status_code == 200


def test_golden_evaluation_suite_passes_threshold(client: TestClient):
    eval_res = client.post("/api/evals/run")
    assert eval_res.status_code == 200
    data = eval_res.json()
    assert data["total_cases"] == 32
    assert data["pass_rate"] >= 90.0, f"Eval pass rate too low: {data}"
    assert data["routing_accuracy"] >= 90.0
    assert data["extraction_accuracy"] >= 90.0
