"use client";

import { Menu, RefreshCw } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { NAV_ITEMS, OPTIONAL_NAV_ITEMS } from "@/components/layout/Sidebar";
import type { UseHealthStatusResult } from "@/hooks/useHealthStatus";
import { deriveConnectionStatus } from "@/lib/healthUtils";

interface TopbarProps {
  onOpenMobileMenu: () => void;
  healthState: UseHealthStatusResult;
}

export function Topbar({ onOpenMobileMenu, healthState }: TopbarProps) {
  const pathname = usePathname();
  const allNav = [...NAV_ITEMS, ...OPTIONAL_NAV_ITEMS];
  const currentNav =
    allNav.find((item) =>
      item.href === "/" ? pathname === "/" : pathname.startsWith(item.href)
    ) ?? NAV_ITEMS[0];

  const connection = deriveConnectionStatus(healthState);
  const statusTooltip =
    connection.kind === "waking"
      ? "Render backend is waking up from sleep. This may take up to a minute."
      : connection.kind === "degraded"
        ? healthState.health?.database.error || "Backend reachable, dependency degraded"
        : connection.kind === "offline"
          ? healthState.error || "Backend server is unreachable"
          : connection.kind === "connecting"
            ? "Checking backend availability"
            : "Backend and cloud database connected";

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200 bg-white/90 px-4 backdrop-blur-md sm:px-6 lg:px-8">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          className="rounded-lg border border-slate-200 bg-white p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-4 w-4" />
        </button>
        <div className="flex min-w-0 items-center gap-2 text-sm">
          <span className="hidden text-slate-400 sm:inline">ResearchLens AI</span>
          <span className="hidden text-slate-300 sm:inline">/</span>
          <span className="truncate font-semibold text-slate-900">{currentNav.label}</span>
        </div>
      </div>

      <div className="flex items-center gap-2">
        <Link
          href="/settings"
          title={statusTooltip}
          className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-600 transition-colors hover:border-slate-300 hover:bg-slate-100"
        >
          <span className={`h-2 w-2 rounded-full ${connection.dotClass}`} />
          <span>{connection.label}</span>
        </Link>
        {connection.kind === "offline" ? (
          <button
            type="button"
            onClick={healthState.refresh}
            title="Retry backend connection"
            className="inline-flex items-center gap-1 rounded-full border border-rose-200 bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700 transition-colors hover:bg-rose-100"
          >
            <RefreshCw className="h-3 w-3" />
            <span className="hidden sm:inline">Retry</span>
          </button>
        ) : null}
      </div>
    </header>
  );
}
