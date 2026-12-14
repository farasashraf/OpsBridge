import type {
  AuditLog,
  ErpRecord,
  EvalRun,
  HealthResponse,
  ScenarioTemplate,
  SopDocument,
  Tenant,
  WorkflowRun,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) detail = String(err.detail);
    } catch {
      // ignore non-JSON error
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => apiFetch<HealthResponse>("/api/health"),

  listTenants: () => apiFetch<Tenant[]>("/api/tenants"),
  updateTenant: (
    slug: string,
    body: { auto_approve_max_amount?: number; confidence_threshold?: number }
  ) =>
    apiFetch<Tenant>(`/api/tenants/${slug}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  listSops: (slug: string) => apiFetch<SopDocument[]>(`/api/tenants/${slug}/sops`),
  listErpRecords: (slug: string) => apiFetch<ErpRecord[]>(`/api/tenants/${slug}/erp-records`),

  listWorkflows: (tenantSlug?: string) =>
    apiFetch<WorkflowRun[]>(
      tenantSlug ? `/api/workflows?tenant_slug=${encodeURIComponent(tenantSlug)}` : "/api/workflows"
    ),
  listScenarios: (tenantSlug?: string) =>
    apiFetch<ScenarioTemplate[]>(
      tenantSlug
        ? `/api/workflows/scenarios?tenant_slug=${encodeURIComponent(tenantSlug)}`
        : "/api/workflows/scenarios"
    ),
  ingestWorkflow: (body: {
    tenant_slug: string;
    source_type: "email" | "pdf" | "webhook";
    source_label: string;
    raw_input: string;
  }) =>
    apiFetch<WorkflowRun>("/api/workflows/ingest", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  ingestFile: (tenantSlug: string, file: File) => {
    const form = new FormData();
    form.append("tenant_slug", tenantSlug);
    form.append("file", file);
    return apiFetch<WorkflowRun>("/api/workflows/ingest-file", {
      method: "POST",
      body: form,
    });
  },
  simulateScenario: (scenarioId: string) =>
    apiFetch<WorkflowRun>(`/api/workflows/simulate/${encodeURIComponent(scenarioId)}`, {
      method: "POST",
    }),

  listApprovals: (tenantSlug?: string) =>
    apiFetch<WorkflowRun[]>(
      tenantSlug
        ? `/api/approvals?tenant_slug=${encodeURIComponent(tenantSlug)}`
        : "/api/approvals"
    ),
  decideApproval: (
    workflowId: number,
    body: { decision: "approve" | "reject"; reviewer_name: string; note: string }
  ) =>
    apiFetch<WorkflowRun>(`/api/approvals/${workflowId}/decision`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  listAuditLogs: (tenantSlug?: string) =>
    apiFetch<AuditLog[]>(
      tenantSlug ? `/api/audit?tenant_slug=${encodeURIComponent(tenantSlug)}` : "/api/audit"
    ),

  listEvals: () => apiFetch<EvalRun[]>("/api/evals"),
  runEval: () => apiFetch<EvalRun>("/api/evals/run", { method: "POST" }),
};
