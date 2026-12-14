import React from "react";

const STATUS_STYLES: Record<string, string> = {
  auto_executed: "bg-emerald-50 text-emerald-700 border-emerald-200",
  approved: "bg-emerald-50 text-emerald-700 border-emerald-200",
  pending_approval: "bg-amber-50 text-amber-800 border-amber-200",
  rejected: "bg-rose-50 text-rose-700 border-rose-200",
  failed: "bg-rose-50 text-rose-700 border-rose-200",
  ok: "bg-emerald-50 text-emerald-700 border-emerald-200",
  warning: "bg-amber-50 text-amber-800 border-amber-200",
  blocked: "bg-rose-50 text-rose-700 border-rose-200",
  low: "bg-zinc-100 text-zinc-700 border-zinc-200",
  medium: "bg-amber-50 text-amber-800 border-amber-200",
  high: "bg-rose-50 text-rose-700 border-rose-200",
};

const LABELS: Record<string, string> = {
  auto_executed: "Auto-Executed",
  approved: "Approved",
  pending_approval: "Pending HITL",
  rejected: "Rejected",
  failed: "Failed",
};

export function StatusBadge({ value }: { value: string }) {
  const style = STATUS_STYLES[value] || "bg-zinc-100 text-zinc-700 border-zinc-200";
  const label = LABELS[value] || value.replace(/_/g, " ");
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium border capitalize ${style}`}
    >
      {label}
    </span>
  );
}
