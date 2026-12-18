"use client";

import {
  BarChart3,
  BookOpen,
  GitCompareArrows,
  Home,
  MessageSquareText,
  Microscope,
  PanelLeftClose,
  PanelLeftOpen,
  Settings,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

export interface NavItem {
  label: string;
  href: string;
  icon: typeof Home;
}

export const NAV_ITEMS: NavItem[] = [
  { label: "Home", href: "/", icon: Home },
  { label: "My Library", href: "/library", icon: BookOpen },
  { label: "AI Assistant", href: "/chat", icon: MessageSquareText },
  { label: "Compare Papers", href: "/compare", icon: GitCompareArrows },
  { label: "Settings", href: "/settings", icon: Settings },
];

export const OPTIONAL_NAV_ITEMS: NavItem[] = [
  { label: "Insights", href: "/analytics", icon: BarChart3 },
];

interface SidebarProps {
  mobileOpen: boolean;
  collapsed?: boolean;
  onToggleCollapse?: () => void;
  onClose: () => void;
}

export function Sidebar({
  mobileOpen,
  collapsed = false,
  onToggleCollapse,
  onClose,
}: SidebarProps) {
  const pathname = usePathname();

  const renderNavLink = (item: NavItem, compact: boolean) => {
    const isActive =
      item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
    const Icon = item.icon;
    return (
      <Link
        key={item.href}
        href={item.href}
        onClick={onClose}
        title={compact ? item.label : undefined}
        className={`group flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
          compact ? "justify-center px-2" : ""
        } ${
          isActive
            ? "border border-indigo-200 bg-indigo-50 text-indigo-700"
            : "border border-transparent text-slate-600 hover:bg-slate-100 hover:text-slate-900"
        }`}
      >
        <Icon
          className={`h-4 w-4 shrink-0 ${
            isActive ? "text-indigo-600" : "text-slate-400 group-hover:text-slate-700"
          }`}
        />
        {!compact ? <span className="truncate">{item.label}</span> : null}
      </Link>
    );
  };

  const buildNavContent = (compact: boolean) => (
    <div className="flex h-full flex-col border-r border-slate-200 bg-white">
      <div
        className={`flex h-16 items-center border-b border-slate-200 ${
          compact ? "justify-center px-2" : "justify-between px-4"
        }`}
      >
        <Link href="/" onClick={onClose} className="flex min-w-0 items-center gap-2.5">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-indigo-600 text-white shadow-sm">
            <Microscope className="h-4 w-4" />
          </div>
          {!compact ? (
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold tracking-tight text-slate-900">
                ResearchLens AI
              </p>
              <p className="truncate text-[11px] text-slate-500">
                Your AI Research Assistant
              </p>
            </div>
          ) : null}
        </Link>
        <button
          type="button"
          onClick={onClose}
          className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 lg:hidden"
          aria-label="Close navigation menu"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4" aria-label="Primary">
        {NAV_ITEMS.map((item) => renderNavLink(item, compact))}

        <div className="pt-5">
          {!compact ? (
            <p className="px-3 pb-1.5 text-[11px] font-medium uppercase tracking-wider text-slate-400">
              Optional
            </p>
          ) : (
            <div className="mx-2 mb-2 border-t border-slate-200" />
          )}
          {OPTIONAL_NAV_ITEMS.map((item) => renderNavLink(item, compact))}
        </div>
      </nav>

      {onToggleCollapse ? (
        <div className="hidden border-t border-slate-200 p-3 lg:block">
          <button
            type="button"
            onClick={onToggleCollapse}
            aria-label={compact ? "Expand sidebar" : "Collapse sidebar"}
            className={`flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-xs font-medium text-slate-500 hover:bg-slate-100 hover:text-slate-800 ${
              compact ? "justify-center" : ""
            }`}
          >
            {compact ? (
              <PanelLeftOpen className="h-4 w-4" />
            ) : (
              <>
                <PanelLeftClose className="h-4 w-4" />
                <span>Collapse sidebar</span>
              </>
            )}
          </button>
        </div>
      ) : null}
    </div>
  );

  return (
    <>
      <aside
        className={`hidden shrink-0 transition-[width] duration-150 lg:block ${
          collapsed ? "w-16" : "w-60"
        }`}
      >
        {buildNavContent(collapsed)}
      </aside>

      {mobileOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm"
            onClick={onClose}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-64 max-w-[85vw]">{buildNavContent(false)}</aside>
        </div>
      ) : null}
    </>
  );
}
