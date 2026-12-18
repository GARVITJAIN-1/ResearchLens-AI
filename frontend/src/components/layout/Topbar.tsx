"use client";

import { Menu } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { NAV_ITEMS, OPTIONAL_NAV_ITEMS } from "@/components/layout/Sidebar";
import type { UseHealthStatusResult } from "@/hooks/useHealthStatus";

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

  const { health, loading, error } = healthState;

  const statusDotClass = loading
    ? "bg-slate-400"
    : error || !health
      ? "bg-rose-500"
      : health.status === "ok"
        ? "bg-emerald-500"
        : "bg-amber-500";

  const statusLabel = loading
    ? "Connecting..."
    : error || !health
      ? "Offline"
      : health.status === "ok"
        ? "Connected"
        : "Limited";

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

      <Link
        href="/settings"
        className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-600 transition-colors hover:border-slate-300 hover:bg-slate-100"
      >
        <span className={`h-2 w-2 rounded-full ${statusDotClass}`} />
        <span>{statusLabel}</span>
      </Link>
    </header>
  );
}
