"use client";

import React, { useEffect, useState } from "react";
import { BookOpen, Database, Save, Sliders } from "lucide-react";
import { api } from "@/lib/api";
import type { ErpRecord, SopDocument, Tenant } from "@/lib/types";
import { StatusBadge } from "./StatusBadge";

interface ClientConfigViewProps {
  tenant: Tenant;
  sops: SopDocument[];
  erpRecords: ErpRecord[];
  onTenantUpdated: () => Promise<void>;
}

export function ClientConfigView({
  tenant,
  sops,
  erpRecords,
  onTenantUpdated,
}: ClientConfigViewProps) {
  const [maxAmount, setMaxAmount] = useState(String(tenant.auto_approve_max_amount));
  const [confThreshold, setConfThreshold] = useState(String(tenant.confidence_threshold));
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setMaxAmount(String(tenant.auto_approve_max_amount));
    setConfThreshold(String(tenant.confidence_threshold));
    setSavedMsg(null);
  }, [tenant]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setSavedMsg(null);
    try {
      await api.updateTenant(tenant.slug, {
        auto_approve_max_amount: Number(maxAmount),
        confidence_threshold: Number(confThreshold),
      });
      await onTenantUpdated();
      setSavedMsg("Tenant policy thresholds updated live.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save configuration");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-zinc-950">
          Client Workspace Configuration &amp; Live ERP State
        </h1>
        <p className="text-sm text-zinc-500 mt-0.5">
          Adapt OpsBridge behavior for <strong>{tenant.name}</strong> through live thresholds and indexed SOPs—no code changes required.
        </p>
      </div>

      {/* Policy Threshold Controls */}
      <form
        onSubmit={handleSave}
        className="rounded-xl border border-zinc-200 bg-white p-5 space-y-4"
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-sm font-semibold text-zinc-950">
            <Sliders className="w-4 h-4" />
            Live Policy Gate Parameters ({tenant.domain})
          </div>
          <span className="font-mono text-xs text-zinc-500">{tenant.slug}</span>
        </div>

        <p className="text-xs text-zinc-600">{tenant.description}</p>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-medium text-zinc-700 mb-1">
              Auto-Approve Max Amount (USD)
            </label>
            <input
              type="number"
              step="10"
              min="0"
              value={maxAmount}
              onChange={(e) => setMaxAmount(e.target.value)}
              className="w-full rounded-md border border-zinc-300 px-3 py-1.5 text-sm font-mono"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-zinc-700 mb-1">
              Min Extraction Confidence (0.10 - 0.99)
            </label>
            <input
              type="number"
              step="0.01"
              min="0.1"
              max="0.99"
              value={confThreshold}
              onChange={(e) => setConfThreshold(e.target.value)}
              className="w-full rounded-md border border-zinc-300 px-3 py-1.5 text-sm font-mono"
            />
          </div>
          <div className="flex items-end">
            <button
              type="submit"
              disabled={saving}
              className="w-full inline-flex items-center justify-center gap-2 rounded-md bg-zinc-950 text-white px-4 py-2 text-sm font-medium hover:bg-zinc-800 disabled:opacity-50"
            >
              <Save className="w-4 h-4" />
              {saving ? "Saving..." : "Update Policy Rules"}
            </button>
          </div>
        </div>

        {savedMsg && <p className="text-xs text-emerald-700 font-medium">{savedMsg}</p>}
        {error && <p className="text-xs text-rose-700 font-medium">{error}</p>}
      </form>

      {/* Mock ERP / PMS Live Records */}
      <section className="rounded-xl border border-zinc-200 bg-white p-5">
        <div className="flex items-center gap-2 text-sm font-semibold text-zinc-950 mb-3">
          <Database className="w-4 h-4" />
          Live Client System of Record ({erpRecords.length} Records)
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-zinc-200 text-zinc-500">
                <th className="py-2 pr-4 font-medium">Ref</th>
                <th className="py-2 pr-4 font-medium">Type</th>
                <th className="py-2 pr-4 font-medium">Counterparty</th>
                <th className="py-2 pr-4 font-medium">Amount</th>
                <th className="py-2 pr-4 font-medium">Status</th>
                <th className="py-2 font-medium">Metadata</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-100">
              {erpRecords.map((rec) => (
                <tr key={rec.id}>
                  <td className="py-2.5 pr-4 font-mono font-semibold text-zinc-900">
                    {rec.external_ref}
                  </td>
                  <td className="py-2.5 pr-4 font-mono text-zinc-600">{rec.record_type}</td>
                  <td className="py-2.5 pr-4 text-zinc-900">{rec.counterparty_name}</td>
                  <td className="py-2.5 pr-4 font-mono text-zinc-900">
                    ${rec.amount.toLocaleString()} {rec.currency}
                  </td>
                  <td className="py-2.5 pr-4">
                    <StatusBadge value={rec.status} />
                  </td>
                  <td className="py-2.5 font-mono text-[11px] text-zinc-500 max-w-xs truncate">
                    {JSON.stringify(rec.payload_json)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Indexed SOP Policy Library */}
      <section className="rounded-xl border border-zinc-200 bg-white p-5">
        <div className="flex items-center gap-2 text-sm font-semibold text-zinc-950 mb-3">
          <BookOpen className="w-4 h-4" />
          Indexed SOP Policy Library ({sops.length} Documents)
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {sops.map((doc) => (
            <div key={doc.id} className="rounded-lg border border-zinc-200 p-3.5">
              <div className="flex items-center justify-between gap-2 mb-1">
                <span className="font-mono text-xs font-semibold text-zinc-950">
                  {doc.doc_code}
                </span>
                <span className="text-[11px] text-zinc-500 bg-zinc-100 px-2 py-0.5 rounded">
                  {doc.category}
                </span>
              </div>
              <div className="text-sm font-medium text-zinc-900 mb-1">{doc.title}</div>
              <p className="text-xs text-zinc-600 leading-relaxed">{doc.content}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
