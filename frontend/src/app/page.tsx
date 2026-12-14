"use client";

import React, { useCallback, useEffect, useState } from "react";
import { ApprovalsView } from "@/components/ApprovalsView";
import { ClientConfigView } from "@/components/ClientConfigView";
import { EvalsView } from "@/components/EvalsView";
import { IntakeView } from "@/components/IntakeView";
import { SidebarNav, type NavTab } from "@/components/SidebarNav";
import { api } from "@/lib/api";
import type {
  AuditLog,
  ErpRecord,
  EvalRun,
  HealthResponse,
  ScenarioTemplate,
  SopDocument,
  Tenant,
  WorkflowRun,
} from "@/lib/types";

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<NavTab>("intake");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [tenants, setTenants] = useState<Tenant[]>([]);
  const [selectedSlug, setSelectedSlug] = useState<string>("al-noor-hospitality");

  const [scenarios, setScenarios] = useState<ScenarioTemplate[]>([]);
  const [workflows, setWorkflows] = useState<WorkflowRun[]>([]);
  const [selectedWorkflow, setSelectedWorkflow] = useState<WorkflowRun | null>(null);
  const [approvals, setApprovals] = useState<WorkflowRun[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [sops, setSops] = useState<SopDocument[]>([]);
  const [erpRecords, setErpRecords] = useState<ErpRecord[]>([]);
  const [evalRuns, setEvalRuns] = useState<EvalRun[]>([]);

  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const refreshTenantData = useCallback(async (slug: string) => {
    const [wfList, scList, appList, audList, sopList, erpList] = await Promise.all([
      api.listWorkflows(slug),
      api.listScenarios(slug),
      api.listApprovals(slug),
      api.listAuditLogs(slug),
      api.listSops(slug),
      api.listErpRecords(slug),
    ]);
    setWorkflows(wfList);
    setScenarios(scList);
    setApprovals(appList);
    setAuditLogs(audList);
    setSops(sopList);
    setErpRecords(erpList);
    setSelectedWorkflow((prev) => {
      if (prev && wfList.some((w) => w.id === prev.id)) {
        return wfList.find((w) => w.id === prev.id) || wfList[0] || null;
      }
      return wfList[0] || null;
    });
  }, []);

  const refreshBootstrap = useCallback(async () => {
    try {
      setLoadError(null);
      const [h, tList, eList] = await Promise.all([
        api.health(),
        api.listTenants(),
        api.listEvals(),
      ]);
      setHealth(h);
      setTenants(tList);
      setEvalRuns(eList);
      const activeSlug = tList.some((t) => t.slug === selectedSlug)
        ? selectedSlug
        : tList[0]?.slug || "al-noor-hospitality";
      setSelectedSlug(activeSlug);
      await refreshTenantData(activeSlug);
    } catch (err) {
      setLoadError(
        err instanceof Error
          ? `${err.message}. Ensure the FastAPI backend is running on port 8000.`
          : "Unable to connect to OpsBridge backend."
      );
    } finally {
      setLoading(false);
    }
  }, [refreshTenantData, selectedSlug]);

  useEffect(() => {
    refreshBootstrap();
  }, [refreshBootstrap]);

  const handleTenantChange = async (slug: string) => {
    setSelectedSlug(slug);
    setSelectedWorkflow(null);
    await refreshTenantData(slug);
  };

  const activeTenant = tenants.find((t) => t.slug === selectedSlug) || null;

  return (
    <div className="min-h-screen flex flex-col lg:flex-row">
      <SidebarNav
        activeTab={activeTab}
        onTabChange={setActiveTab}
        tenants={tenants}
        selectedSlug={selectedSlug}
        onTenantChange={handleTenantChange}
        pendingCount={approvals.length}
        health={health}
      />

      <main className="flex-1 p-5 lg:p-8 max-w-7xl w-full mx-auto">
        {loading ? (
          <div className="rounded-xl border border-zinc-200 bg-white p-12 text-center text-sm text-zinc-500">
            Connecting to OpsBridge API...
          </div>
        ) : loadError ? (
          <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 space-y-2">
            <h2 className="text-sm font-semibold text-rose-900">Backend Connection Error</h2>
            <p className="text-sm text-rose-700">{loadError}</p>
            <button
              onClick={() => {
                setLoading(true);
                refreshBootstrap();
              }}
              className="mt-2 rounded-md bg-zinc-950 text-white px-3 py-1.5 text-xs font-medium"
            >
              Retry Connection
            </button>
          </div>
        ) : (
          <>
            {activeTab === "intake" && (
              <IntakeView
                tenantSlug={selectedSlug}
                scenarios={scenarios}
                workflows={workflows}
                selectedWorkflow={selectedWorkflow}
                onSelectWorkflow={setSelectedWorkflow}
                onWorkflowCreated={async (wf) => {
                  await refreshTenantData(selectedSlug);
                  setSelectedWorkflow(wf);
                }}
              />
            )}

            {activeTab === "approvals" && (
              <ApprovalsView
                approvals={approvals}
                auditLogs={auditLogs}
                onDecisionApplied={async () => {
                  await refreshTenantData(selectedSlug);
                }}
              />
            )}

            {activeTab === "config" && activeTenant && (
              <ClientConfigView
                tenant={activeTenant}
                sops={sops}
                erpRecords={erpRecords}
                onTenantUpdated={async () => {
                  const tList = await api.listTenants();
                  setTenants(tList);
                  await refreshTenantData(selectedSlug);
                }}
              />
            )}

            {activeTab === "evals" && (
              <EvalsView
                evalRuns={evalRuns}
                onEvalCompleted={async () => {
                  const eList = await api.listEvals();
                  setEvalRuns(eList);
                }}
              />
            )}
          </>
        )}
      </main>
    </div>
  );
}
