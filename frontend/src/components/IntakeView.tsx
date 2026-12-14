"use client";

import React, { useState } from "react";
import { FileUp, Play, Send, Sparkles, Terminal } from "lucide-react";
import { api } from "@/lib/api";
import type { ScenarioTemplate, WorkflowRun } from "@/lib/types";
import { StatusBadge } from "./StatusBadge";

interface IntakeViewProps {
  tenantSlug: string;
  scenarios: ScenarioTemplate[];
  workflows: WorkflowRun[];
  selectedWorkflow: WorkflowRun | null;
  onSelectWorkflow: (wf: WorkflowRun) => void;
  onWorkflowCreated: (wf: WorkflowRun) => Promise<void>;
}

export function IntakeView({
  tenantSlug,
  scenarios,
  workflows,
  selectedWorkflow,
  onSelectWorkflow,
  onWorkflowCreated,
}: IntakeViewProps) {
  const [sourceType, setSourceType] = useState<"email" | "pdf" | "webhook">("email");
  const [sourceLabel, setSourceLabel] = useState("Manual Operational Intake");
  const [rawInput, setRawInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rawInput.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const wf = await api.ingestWorkflow({
        tenant_slug: tenantSlug,
        source_type: sourceType,
        source_label: sourceLabel.trim() || "Manual Request",
        raw_input: rawInput,
      });
      setRawInput("");
      await onWorkflowCreated(wf);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run pipeline");
    } finally {
      setBusy(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const wf = await api.ingestFile(tenantSlug, file);
      await onWorkflowCreated(wf);
    } catch (err) {
      setError(err instanceof Error ? err.message : "File ingestion failed");
    } finally {
      setBusy(false);
      e.target.value = "";
    }
  };

  const handleSimulate = async (scenarioId: string) => {
    setBusy(true);
    setError(null);
    try {
      const wf = await api.simulateScenario(scenarioId);
      await onWorkflowCreated(wf);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Simulation failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-zinc-950">
          Operational Intake &amp; Live Execution Traces
        </h1>
        <p className="text-sm text-zinc-500 mt-0.5">
          Ingest unstructured emails, PDFs, or webhooks. OpsBridge extracts structured parameters, verifies live ERP state, retrieves SOP citations, and gates execution by risk.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      {/* One-Click Scenarios */}
      <section className="rounded-xl border border-zinc-200 bg-white p-4">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-zinc-500 mb-3">
          <Sparkles className="w-3.5 h-3.5" />
          One-Click Client Scenarios
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {scenarios.map((sc) => (
            <button
              key={sc.id}
              disabled={busy}
              onClick={() => handleSimulate(sc.id)}
              className="text-left rounded-lg border border-zinc-200 p-3 hover:border-zinc-900 hover:bg-zinc-50 transition-all disabled:opacity-50"
            >
              <div className="flex items-center justify-between gap-2 mb-1">
                <span className="text-sm font-medium text-zinc-950">{sc.title}</span>
                <Play className="w-3.5 h-3.5 text-zinc-500 shrink-0" />
              </div>
              <p className="text-xs text-zinc-500 line-clamp-2">{sc.description}</p>
            </button>
          ))}
        </div>
      </section>

      {/* Manual Intake + File Upload */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <form
          onSubmit={handleSubmit}
          className="xl:col-span-5 rounded-xl border border-zinc-200 bg-white p-4 space-y-3"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-zinc-950">Submit Operational Request</h2>
            <label className="inline-flex items-center gap-1.5 text-xs font-medium text-zinc-700 border border-zinc-300 rounded-md px-2.5 py-1 hover:bg-zinc-50 cursor-pointer">
              <FileUp className="w-3.5 h-3.5" />
              Upload PDF / TXT
              <input
                type="file"
                accept=".pdf,.txt,.eml,.json"
                onChange={handleFileUpload}
                className="hidden"
                disabled={busy}
              />
            </label>
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <label className="block text-xs font-medium text-zinc-600 mb-1">Channel</label>
              <select
                value={sourceType}
                onChange={(e) => setSourceType(e.target.value as "email" | "pdf" | "webhook")}
                className="w-full rounded-md border border-zinc-300 px-2.5 py-1.5 text-sm bg-white"
              >
                <option value="email">Email</option>
                <option value="webhook">Webhook</option>
                <option value="pdf">PDF Text</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-zinc-600 mb-1">Source Label</label>
              <input
                type="text"
                value={sourceLabel}
                onChange={(e) => setSourceLabel(e.target.value)}
                className="w-full rounded-md border border-zinc-300 px-2.5 py-1.5 text-sm"
                placeholder="e.g. Guest Email"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-zinc-600 mb-1">
              Raw Payload / Message
            </label>
            <textarea
              rows={5}
              value={rawInput}
              onChange={(e) => setRawInput(e.target.value)}
              placeholder="Paste email, invoice text, or webhook payload (e.g., Reservation RES-4821 requests late checkout at 3:00 PM for $75)..."
              className="w-full rounded-md border border-zinc-300 p-2.5 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-zinc-900"
            />
          </div>

          <button
            type="submit"
            disabled={busy || rawInput.trim().length < 5}
            className="w-full inline-flex items-center justify-center gap-2 rounded-md bg-zinc-950 text-white px-4 py-2 text-sm font-medium hover:bg-zinc-800 disabled:opacity-50"
          >
            <Send className="w-3.5 h-3.5" />
            {busy ? "Running Pipeline..." : "Execute AI Pipeline"}
          </button>

          {/* Recent Runs List */}
          <div className="pt-3 border-t border-zinc-200">
            <div className="text-xs font-semibold uppercase tracking-wider text-zinc-500 mb-2">
              Recent Workflow Runs ({workflows.length})
            </div>
            <div className="space-y-1.5 max-h-64 overflow-y-auto pr-1">
              {workflows.map((wf) => {
                const isSelected = selectedWorkflow?.id === wf.id;
                return (
                  <button
                    key={wf.id}
                    type="button"
                    onClick={() => onSelectWorkflow(wf)}
                    className={`w-full text-left rounded-lg border px-3 py-2 transition-colors ${
                      isSelected
                        ? "border-zinc-950 bg-zinc-50"
                        : "border-zinc-200 hover:border-zinc-400 bg-white"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-medium text-zinc-900 truncate">
                        #{wf.id} {wf.source_label}
                      </span>
                      <StatusBadge value={wf.status} />
                    </div>
                    <div className="mt-1 flex items-center justify-between text-[11px] text-zinc-500 font-mono">
                      <span>{wf.matched_erp_ref || "NO_REF"}</span>
                      <span>
                        conf {Math.round(wf.confidence_score * 100)}% &bull; {wf.latency_ms}ms
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        </form>

        {/* Execution Trace Inspector */}
        <div className="xl:col-span-7 rounded-xl border border-zinc-200 bg-white p-5">
          {!selectedWorkflow ? (
            <div className="h-full flex flex-col items-center justify-center text-zinc-400 py-16">
              <Terminal className="w-8 h-8 mb-2" />
              <p className="text-sm">Select or run a workflow to inspect its live execution trace.</p>
            </div>
          ) : (
            <div className="space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-zinc-200 pb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-base font-semibold text-zinc-950">
                      Run #{selectedWorkflow.id}: {selectedWorkflow.source_label}
                    </span>
                    <StatusBadge value={selectedWorkflow.status} />
                    <StatusBadge value={selectedWorkflow.risk_level} />
                  </div>
                  <p className="text-xs text-zinc-600 mt-1">{selectedWorkflow.decision_reason}</p>
                </div>
                <div className="text-right font-mono text-xs text-zinc-500">
                  <div>Confidence: {Math.round(selectedWorkflow.confidence_score * 100)}%</div>
                  <div>
                    {selectedWorkflow.latency_ms}ms &bull; ${selectedWorkflow.estimated_cost_usd.toFixed(5)}
                  </div>
                </div>
              </div>

              {/* 6-Stage Trace */}
              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-500 mb-2.5">
                  Pipeline Trace ({selectedWorkflow.trace_steps.length} Stages)
                </h3>
                <div className="space-y-2">
                  {selectedWorkflow.trace_steps.map((step) => (
                    <div
                      key={step.id}
                      className="rounded-lg border border-zinc-200 bg-zinc-50/70 px-3 py-2"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-[11px] font-semibold text-zinc-500">
                            0{step.step_order}
                          </span>
                          <span className="text-xs font-semibold uppercase tracking-wide text-zinc-900">
                            {step.stage.replace("_", " ")}
                          </span>
                          <StatusBadge value={step.status} />
                        </div>
                        <span className="font-mono text-[11px] text-zinc-500">
                          {step.duration_ms}ms
                        </span>
                      </div>
                      <p className="text-xs text-zinc-700 mt-1">{step.summary}</p>
                    </div>
                  ))}
                </div>
              </div>

              {/* Extracted Schema & SOP Citations */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-500 mb-2">
                    Extracted Structured JSON
                  </h3>
                  <pre className="rounded-lg border border-zinc-200 bg-zinc-950 text-zinc-100 p-3 text-[11px] font-mono overflow-x-auto max-h-56">
                    {JSON.stringify(selectedWorkflow.extracted_json, null, 2)}
                  </pre>
                </div>

                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-500 mb-2">
                    Retrieved SOP Policy Citations
                  </h3>
                  <div className="space-y-2 max-h-56 overflow-y-auto">
                    {selectedWorkflow.policy_citations_json.map((cit, idx) => (
                      <div
                        key={`${cit.doc_code}-${idx}`}
                        className="rounded-lg border border-zinc-200 p-2.5 text-xs"
                      >
                        <div className="flex items-center justify-between font-medium text-zinc-900">
                          <span>
                            {cit.doc_code} &mdash; {cit.title}
                          </span>
                          <span className="font-mono text-[11px] text-zinc-500">
                            {Math.round(cit.score * 100)}%
                          </span>
                        </div>
                        <p className="text-zinc-600 mt-1 leading-relaxed">{cit.excerpt}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
