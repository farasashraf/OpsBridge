"use client";

import React from "react";
import {
  Activity,
  BarChart3,
  Building2,
  CheckSquare,
  Layers,
  Settings2,
} from "lucide-react";
import type { HealthResponse, Tenant } from "@/lib/types";

export type NavTab = "intake" | "approvals" | "config" | "evals";

interface SidebarNavProps {
  activeTab: NavTab;
  onTabChange: (tab: NavTab) => void;
  tenants: Tenant[];
  selectedSlug: string;
  onTenantChange: (slug: string) => void;
  pendingCount: number;
  health: HealthResponse | null;
}

export function SidebarNav({
  activeTab,
  onTabChange,
  tenants,
  selectedSlug,
  onTenantChange,
  pendingCount,
  health,
}: SidebarNavProps) {
  const navItems: { id: NavTab; label: string; icon: React.ReactNode; badge?: number }[] = [
    { id: "intake", label: "Intake & Traces", icon: <Activity className="w-4 h-4" /> },
    {
      id: "approvals",
      label: "Approval Queue",
      icon: <CheckSquare className="w-4 h-4" />,
      badge: pendingCount,
    },
    { id: "config", label: "Client Config & ERP", icon: <Settings2 className="w-4 h-4" /> },
    { id: "evals", label: "Eval & Telemetry", icon: <BarChart3 className="w-4 h-4" /> },
  ];

  const activeTenant = tenants.find((t) => t.slug === selectedSlug);

  return (
    <aside className="w-full lg:w-64 shrink-0 border-b lg:border-b-0 lg:border-r border-zinc-200 bg-white flex flex-col justify-between">
      <div>
        <div className="px-5 py-4 border-b border-zinc-200 flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-zinc-950 text-white flex items-center justify-center">
            <Layers className="w-4 h-4" />
          </div>
          <div>
            <div className="text-sm font-semibold tracking-tight text-zinc-950">OpsBridge</div>
            <div className="text-[11px] text-zinc-500">AI Operations Workbench</div>
          </div>
        </div>

        <div className="p-4 border-b border-zinc-200">
          <label
            htmlFor="tenant-select"
            className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-zinc-500 mb-1.5"
          >
            <Building2 className="w-3.5 h-3.5" />
            Client Workspace
          </label>
          <select
            id="tenant-select"
            value={selectedSlug}
            onChange={(e) => onTenantChange(e.target.value)}
            className="w-full rounded-md border border-zinc-300 bg-white px-2.5 py-1.5 text-sm font-medium text-zinc-900 focus:outline-none focus:ring-2 focus:ring-zinc-900"
          >
            {tenants.map((t) => (
              <option key={t.slug} value={t.slug}>
                {t.name}
              </option>
            ))}
          </select>
          {activeTenant && (
            <div className="mt-2 text-xs text-zinc-500 flex items-center justify-between">
              <span>Cap: ${activeTenant.auto_approve_max_amount}</span>
              <span>Conf: {Math.round(activeTenant.confidence_threshold * 100)}%</span>
            </div>
          )}
        </div>

        <nav className="p-3 space-y-1">
          {navItems.map((item) => {
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => onTabChange(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-zinc-950 text-white"
                    : "text-zinc-600 hover:bg-zinc-100 hover:text-zinc-950"
                }`}
              >
                <span className="flex items-center gap-2.5">
                  {item.icon}
                  {item.label}
                </span>
                {typeof item.badge === "number" && item.badge > 0 && (
                  <span
                    className={`px-1.5 py-0.5 text-[11px] font-semibold rounded-full ${
                      isActive ? "bg-white text-zinc-950" : "bg-amber-100 text-amber-800"
                    }`}
                  >
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      <div className="p-4 border-t border-zinc-200 text-xs text-zinc-500 space-y-1.5">
        <div className="flex items-center justify-between">
          <span>Engine Mode</span>
          <span className="font-mono font-semibold uppercase text-zinc-800 bg-zinc-100 px-1.5 py-0.5 rounded">
            {health ? health.llm_mode : "connecting"}
          </span>
        </div>
        <div className="flex items-center justify-between">
          <span>Storage</span>
          <span className="font-mono text-zinc-700">{health ? health.db_dialect : "—"}</span>
        </div>
      </div>
    </aside>
  );
}
