"use client";

import React, { useState } from "react";
import { Check, ShieldAlert, X } from "lucide-react";
import { api } from "@/lib/api";
import type { AuditLog, WorkflowRun } from "@/lib/types";
import { StatusBadge } from "./StatusBadge";

interface ApprovalsViewProps {
  approvals: WorkflowRun[];
  auditLogs: AuditLog[];
  onDecisionApplied: () => Promise<void>;
}

export function ApprovalsView({
  approvals,
  auditLogs,
  onDecisionApplied,
}: ApprovalsViewProps) {
  const [selectedId, setSelectedId] = useState<number | null>(approvals[0]?.id ?? null);
  const [reviewer, setReviewer] = useState("Farras Ashraf");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const selected =
    approvals.find((a) => a.id === selectedId) || approvals[0] || null;

  const handleDecision = async (decision: "approve" | "reject") => {
    if (!selected) return;
    setBusy(true);
    setError(null);
    try {
      await api.decideApproval(selected.id, {
        decision,
        reviewer_name: reviewer.trim() || "Operator",
        note: note.trim(),
      });
      setNote("");
      await onDecisionApplied();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit decision");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-zinc-950">
          Human-in-the-Loop (HITL) Approval Queue
        </h1>
        <p className="text-sm text-zinc-500 mt-0.5">
          Review high-value, low-confidence, or policy-flagged actions with full ERP payload diffs and SOP citations before mutating client systems.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Pending Inbox */}
        <div className="xl:col-span-4 rounded-xl border border-zinc-200 bg-white p-4">
          <div className="text-xs font-semibold uppercase tracking-wider text-zinc-500 mb-3">
            Pending Review ({approvals.length})
          </div>
          {approvals.length === 0 ? (
            <div className="py-10 text-center text-sm text-zinc-500">
              All clear! No pending approvals in this workspace.
            </div>
          ) : (
            <div className="space-y-2">
              {approvals.map((item) => {
                const isActive = selected?.id === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => setSelectedId(item.id)}
                    className={`w-full text-left rounded-lg border p-3 transition-colors ${
                      isActive
                        ? "border-zinc-950 bg-zinc-50"
                        : "border-zinc-200 hover:border-zinc-400"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-zinc-900 truncate">
                        #{item.id} {item.source_label}
                      </span>
                      <StatusBadge value={item.risk_level} />
                    </div>
                    <p className="text-xs text-zinc-600 mt-1 line-clamp-2">
                      {item.decision_reason}
                    </p>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Review Workbench */}
        <div className="xl:col-span-8 rounded-xl border border-zinc-200 bg-white p-5">
          {!selected ? (
            <div className="py-16 text-center text-sm text-zinc-400">
              Select a flagged workflow on the left to inspect its payload diff and approve or reject.
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-zinc-200 pb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <ShieldAlert className="w-4 h-4 text-amber-600" />
                    <h2 className="text-base font-semibold text-zinc-950">
                      #{selected.id} &mdash; {selected.source_label}
                    </h2>
                    <StatusBadge value={selected.risk_level} />
                  </div>
                  <p className="text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-md px-2.5 py-1.5 mt-2">
                    {selected.decision_reason}
                  </p>
                </div>
                <div className="font-mono text-xs text-zinc-500">
                  ERP Ref: {selected.matched_erp_ref || "UNMATCHED"}
                </div>
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-500 mb-1.5">
                  Source Request
                </h3>
                <pre className="rounded-lg border border-zinc-200 bg-zinc-50 p-3 text-xs font-mono whitespace-pre-wrap text-zinc-800">
                  {selected.raw_input}
                </pre>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-500 mb-1.5">
                    Current ERP State (Before)
                  </h3>
                  <pre className="rounded-lg border border-zinc-200 bg-zinc-950 text-zinc-200 p-3 text-[11px] font-mono overflow-x-auto max-h-52">
                    {JSON.stringify(selected.proposed_action_json?.before || {}, null, 2)}
                  </pre>
                </div>
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-500 mb-1.5">
                    Proposed ERP Mutation (After)
                  </h3>
                  <pre className="rounded-lg border border-emerald-200 bg-zinc-950 text-emerald-300 p-3 text-[11px] font-mono overflow-x-auto max-h-52">
                    {JSON.stringify(selected.proposed_action_json?.after || {}, null, 2)}
                  </pre>
                </div>
              </div>

              <div className="pt-3 border-t border-zinc-200 flex flex-col sm:flex-row gap-3 items-stretch sm:items-end">
                <div className="sm:w-44">
                  <label className="block text-xs font-medium text-zinc-600 mb-1">Reviewer</label>
                  <input
                    type="text"
                    value={reviewer}
                    onChange={(e) => setReviewer(e.target.value)}
                    className="w-full rounded-md border border-zinc-300 px-2.5 py-1.5 text-sm"
                  />
                </div>
                <div className="flex-1">
                  <label className="block text-xs font-medium text-zinc-600 mb-1">
                    Audit Note (Optional)
                  </label>
                  <input
                    type="text"
                    value={note}
                    onChange={(e) => setNote(e.target.value)}
                    placeholder="Reason for approval or rejection..."
                    className="w-full rounded-md border border-zinc-300 px-2.5 py-1.5 text-sm"
                  />
                </div>
                <div className="flex gap-2">
                  <button
                    disabled={busy}
                    onClick={() => handleDecision("reject")}
                    className="inline-flex items-center gap-1.5 rounded-md border border-rose-300 bg-white text-rose-700 px-3.5 py-1.5 text-sm font-medium hover:bg-rose-50 disabled:opacity-50"
                  >
                    <X className="w-4 h-4" />
                    Reject
                  </button>
                  <button
                    disabled={busy}
                    onClick={() => handleDecision("approve")}
                    className="inline-flex items-center gap-1.5 rounded-md bg-zinc-950 text-white px-4 py-1.5 text-sm font-medium hover:bg-zinc-800 disabled:opacity-50"
                  >
                    <Check className="w-4 h-4" />
                    Approve &amp; Execute
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Immutable Audit Log */}
      <section className="rounded-xl border border-zinc-200 bg-white p-5">
        <h2 className="text-sm font-semibold text-zinc-950 mb-3">
          Immutable Audit Log ({auditLogs.length})
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-zinc-200 text-zinc-500">
                <th className="py-2 pr-4 font-medium">Run</th>
                <th className="py-2 pr-4 font-medium">Actor</th>
                <th className="py-2 pr-4 font-medium">Action</th>
                <th className="py-2 pr-4 font-medium">Note</th>
                <th className="py-2 font-medium">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-100">
              {auditLogs.map((log) => (
                <tr key={log.id}>
                  <td className="py-2.5 pr-4 font-mono text-zinc-900">#{log.workflow_run_id}</td>
                  <td className="py-2.5 pr-4 font-mono text-zinc-700">{log.actor}</td>
                  <td className="py-2.5 pr-4 font-mono text-zinc-900">{log.action}</td>
                  <td className="py-2.5 pr-4 text-zinc-600">{log.note}</td>
                  <td className="py-2.5 text-zinc-400 font-mono whitespace-nowrap">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
