"""Automated golden-dataset evaluation runner for extraction, routing, citations, and latency."""

import json
import math
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.models import ClientTenant, EvalRun
from app.services.pipeline import run_workflow_pipeline

DATASET_PATH = Path(__file__).resolve().parents[2] / "evals" / "golden_dataset.json"


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil(pct * len(ordered)) - 1))
    return round(ordered[idx], 2)


def run_evaluation_suite(db: Session) -> EvalRun:
    """Execute all golden dataset test cases without mutating ERP state, and persist EvalRun."""
    raw_cases = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    tenants = {t.slug: t for t in db.query(ClientTenant).all()}

    results: list[dict[str, Any]] = []
    latencies: list[float] = []
    costs: list[float] = []

    extraction_hits = 0
    routing_hits = 0
    citation_hits = 0
    passed_cases = 0
    llm_mode_seen = "demo"

    for case in raw_cases:
        tenant = tenants[case["tenant_slug"]]
        wf = run_workflow_pipeline(
            db,
            tenant=tenant,
            source_type="email",
            source_label=f"Eval {case['id']}",
            raw_input=case["input"],
            persist=False,
        )
        llm_mode_seen = wf.llm_mode
        extracted = wf.extracted_json
        actual_intent = extracted.get("intent")
        actual_ref = extracted.get("external_ref")
        actual_status = wf.status
        citations = [c.get("doc_code", "") for c in (wf.policy_citations_json or [])]

        intent_ok = actual_intent == case["expected_intent"]
        ref_ok = actual_ref == case["expected_ref"]
        extraction_ok = intent_ok and ref_ok
        routing_ok = actual_status == case["expected_status"]
        citation_ok = any(code.startswith(case["expected_sop_prefix"]) for code in citations)

        if extraction_ok:
            extraction_hits += 1
        if routing_ok:
            routing_hits += 1
        if citation_ok:
            citation_hits += 1

        case_passed = extraction_ok and routing_ok and citation_ok
        if case_passed:
            passed_cases += 1

        latencies.append(wf.latency_ms)
        costs.append(wf.estimated_cost_usd)

        results.append(
            {
                "id": case["id"],
                "tenant_slug": case["tenant_slug"],
                "category": case["category"],
                "passed": case_passed,
                "expected_intent": case["expected_intent"],
                "actual_intent": actual_intent,
                "expected_ref": case["expected_ref"],
                "actual_ref": actual_ref,
                "expected_status": case["expected_status"],
                "actual_status": actual_status,
                "top_citation": citations[0] if citations else None,
                "expected_sop_prefix": case["expected_sop_prefix"],
                "citation_ok": citation_ok,
                "latency_ms": wf.latency_ms,
                "cost_usd": wf.estimated_cost_usd,
            }
        )

    total = max(1, len(raw_cases))
    eval_run = EvalRun(
        llm_mode=llm_mode_seen,
        total_cases=len(raw_cases),
        passed_cases=passed_cases,
        pass_rate=round((passed_cases / total) * 100.0, 2),
        extraction_accuracy=round((extraction_hits / total) * 100.0, 2),
        routing_accuracy=round((routing_hits / total) * 100.0, 2),
        citation_hit_rate=round((citation_hits / total) * 100.0, 2),
        p95_latency_ms=_percentile(latencies, 0.95),
        avg_cost_usd=round(sum(costs) / total, 6),
        results_json=results,
    )
    db.add(eval_run)
    db.commit()
    db.refresh(eval_run)
    return eval_run
