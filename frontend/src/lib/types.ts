export interface HealthResponse {
  status: string;
  db_dialect: string;
  llm_mode: string;
  version: string;
}

export interface Tenant {
  id: number;
  slug: string;
  name: string;
  domain: string;
  description: string;
  auto_approve_max_amount: number;
  confidence_threshold: number;
  webhook_target_url: string;
  config_json: Record<string, unknown>;
  created_at: string;
}

export interface SopDocument {
  id: number;
  tenant_id: number;
  doc_code: string;
  title: string;
  category: string;
  content: string;
}

export interface ErpRecord {
  id: number;
  tenant_id: number;
  record_type: string;
  external_ref: string;
  counterparty_name: string;
  amount: number;
  currency: string;
  status: string;
  payload_json: Record<string, unknown>;
  updated_at: string;
}

export interface TraceStep {
  id: number;
  step_order: number;
  stage: string;
  status: "ok" | "warning" | "blocked";
  summary: string;
  detail_json: Record<string, unknown>;
  duration_ms: number;
}

export interface PolicyCitation {
  doc_code: string;
  title: string;
  category: string;
  score: number;
  excerpt: string;
}

export interface WorkflowRun {
  id: number;
  tenant_id: number;
  source_type: string;
  source_label: string;
  raw_input: string;
  extracted_json: Record<string, unknown>;
  matched_erp_ref: string | null;
  proposed_action_json: {
    action_type?: string;
    target_ref?: string | null;
    erp_found?: boolean;
    flags?: string[];
    variance_pct?: number | null;
    before?: Record<string, unknown>;
    after?: Record<string, unknown>;
  };
  policy_citations_json: PolicyCitation[];
  confidence_score: number;
  risk_level: "low" | "medium" | "high";
  status: "auto_executed" | "pending_approval" | "approved" | "rejected" | "failed";
  decision_reason: string;
  latency_ms: number;
  estimated_cost_usd: number;
  llm_mode: string;
  created_at: string;
  trace_steps: TraceStep[];
}

export interface ScenarioTemplate {
  id: string;
  tenant_slug: string;
  title: string;
  description: string;
  source_type: "email" | "pdf" | "webhook";
  source_label: string;
  expected_outcome: string;
  raw_input: string;
}

export interface AuditLog {
  id: number;
  tenant_id: number;
  workflow_run_id: number;
  actor: string;
  action: string;
  before_json: Record<string, unknown>;
  after_json: Record<string, unknown>;
  note: string;
  created_at: string;
}

export interface EvalCaseResult {
  id: string;
  tenant_slug: string;
  category: string;
  passed: boolean;
  expected_intent: string;
  actual_intent: string;
  expected_ref: string | null;
  actual_ref: string | null;
  expected_status: string;
  actual_status: string;
  top_citation: string | null;
  expected_sop_prefix: string;
  citation_ok: boolean;
  latency_ms: number;
  cost_usd: number;
}

export interface EvalRun {
  id: number;
  llm_mode: string;
  total_cases: number;
  passed_cases: number;
  pass_rate: number;
  extraction_accuracy: number;
  routing_accuracy: number;
  citation_hit_rate: number;
  p95_latency_ms: number;
  avg_cost_usd: number;
  results_json: EvalCaseResult[];
  created_at: string;
}
