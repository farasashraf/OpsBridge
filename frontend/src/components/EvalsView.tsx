"use client";

import React, { useState } from "react";
import { Play, CheckCircle2, XCircle } from "lucide-react";
import { api } from "@/lib/api";
import type { EvalRun } from "@/lib/types";

interface EvalsViewProps {
  evalRuns: EvalRun[];
  onEvalCompleted: () => Promise<void>;
}

export function EvalsView({ evalRuns, onEvalCompleted }: EvalsViewProps) {
  const [running, setRunning] = useState(false);
  const [filter, setFilter] = useState<"all" | "passed" | "failed">("all");
  const [error, setError] = useState<string | null>(null);

  const latest = evalRuns[0] || null;

  const handleRunEval = async () => {
    setRunning(true);
    setError(null);
    try {
      await api.runEval();
      await onEvalCompleted();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Evaluation run failed");
    } finally {
      setRunning(false);
    }
  };

  const filteredCases = (latest?.results_json || []).filter((c) => {
    if (filter === "passed") return c.passed;
    if (filter === "failed") return !c.passed;
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-zinc-950">
            Automated Evaluation &amp; Telemetry
          </h1>
          <p className="text-sm text-zinc-500 mt-0.5">
            Run 32 curated hospitality and procurement edge cases (thresholds, PO variances, duplicates, prompt injections) against the live pipeline.
          </p>
        </div>
        <button
          onClick={handleRunEval}
          disabled={running}
          className="inline-flex items-center gap-2 rounded-md bg-zinc-950 text-white px-4 py-2 text-sm font-medium hover:bg-zinc-800 disabled:opacity-50"
        >
          <Play className="w-4 h-4" />
          {running ? "Running 32 Cases..." : "Run Eval Suite (32 Cases)"}
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      {!latest ? (
        <div className="rounded-xl border border-zinc-200 bg-white p-12 text-center">
          <p className="text-sm text-zinc-600 mb-3">
            No evaluation runs recorded yet. Click <strong>Run Eval Suite</strong> to benchmark extraction, routing, citations, and latency.
          </p>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
            <div className="rounded-xl border border-zinc-200 bg-white p-4">
              <div className="text-xs text-zinc-500">Overall Pass Rate</div>
              <div className="text-2xl font-semibold text-zinc-950 mt-1">
                {latest.pass_rate}%
              </div>
              <div className="text-[11px] text-zinc-500 mt-0.5">
                {latest.passed_cases} / {latest.total_cases} cases
              </div>
            </div>
            <div className="rounded-xl border border-zinc-200 bg-white p-4">
              <div className="text-xs text-zinc-500">Extraction Accuracy</div>
              <div className="text-2xl font-semibold text-zinc-950 mt-1">
                {latest.extraction_accuracy}%
              </div>
              <div className="text-[11px] text-zinc-500 mt-0.5">Intent + ERP Ref</div>
            </div>
            <div className="rounded-xl border border-zinc-200 bg-white p-4">
              <div className="text-xs text-zinc-500">Routing Accuracy</div>
              <div className="text-2xl font-semibold text-zinc-950 mt-1">
                {latest.routing_accuracy}%
              </div>
              <div className="text-[11px] text-zinc-500 mt-0.5">Auto vs HITL Gate</div>
            </div>
            <div className="rounded-xl border border-zinc-200 bg-white p-4">
              <div className="text-xs text-zinc-500">SOP Citation Hit Rate</div>
              <div className="text-2xl font-semibold text-zinc-950 mt-1">
                {latest.citation_hit_rate}%
              </div>
              <div className="text-[11px] text-zinc-500 mt-0.5">Top-3 RAG Match</div>
            </div>
            <div className="rounded-xl border border-zinc-200 bg-white p-4">
              <div className="text-xs text-zinc-500">P95 Latency / Avg Cost</div>
              <div className="text-2xl font-semibold text-zinc-950 mt-1">
                {latest.p95_latency_ms}ms
              </div>
              <div className="text-[11px] text-zinc-500 mt-0.5 font-mono">
                ${latest.avg_cost_usd.toFixed(5)} / run
              </div>
            </div>
          </div>

          <section className="rounded-xl border border-zinc-200 bg-white p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
              <h2 className="text-sm font-semibold text-zinc-950">
                Case-Level Diagnostics (Run #{latest.id} &bull; {latest.llm_mode})
              </h2>
              <div className="inline-flex rounded-md border border-zinc-200 p-0.5 text-xs">
                {(["all", "passed", "failed"] as const).map((tab) => (
                  <button
                    key={tab}
                    onClick={() => setFilter(tab)}
                    className={`px-2.5 py-1 rounded capitalize ${
                      filter === tab ? "bg-zinc-950 text-white" : "text-zinc-600 hover:text-zinc-950"
                    }`}
                  >
                    {tab}
                  </button>
                ))}
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-zinc-200 text-zinc-500">
                    <th className="py-2 pr-3 font-medium">Case</th>
                    <th className="py-2 pr-3 font-medium">Result</th>
                    <th className="py-2 pr-3 font-medium">Category</th>
                    <th className="py-2 pr-3 font-medium">Intent (Exp / Act)</th>
                    <th className="py-2 pr-3 font-medium">Routing (Exp / Act)</th>
                    <th className="py-2 pr-3 font-medium">Top SOP</th>
                    <th className="py-2 font-medium">Latency</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-100">
                  {filteredCases.map((c) => (
                    <tr key={c.id}>
                      <td className="py-2 pr-3 font-mono font-semibold text-zinc-900">{c.id}</td>
                      <td className="py-2 pr-3">
                        {c.passed ? (
                          <span className="inline-flex items-center gap-1 text-emerald-700 font-medium">
                            <CheckCircle2 className="w-3.5 h-3.5" /> Pass
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-rose-700 font-medium">
                            <XCircle className="w-3.5 h-3.5" /> Fail
                          </span>
                        )}
                      </td>
                      <td className="py-2 pr-3 text-zinc-600">{c.category}</td>
                      <td className="py-2 pr-3 font-mono">
                        {c.expected_intent} / {c.actual_intent}
                      </td>
                      <td className="py-2 pr-3 font-mono">
                        {c.expected_status} / {c.actual_status}
                      </td>
                      <td className="py-2 pr-3 font-mono text-zinc-700">
                        {c.top_citation || "—"}
                      </td>
                      <td className="py-2 font-mono text-zinc-500">{c.latency_ms}ms</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
