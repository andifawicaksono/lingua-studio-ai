"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BookOpen,
  Play,
  Layers,
  Brain,
  BarChart2,
  Settings,
  ChevronLeft,
  ChevronRight,
  Wifi,
  WifiOff,
  Flame,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { usePlayerStore } from "@/store/playerStore";
import { useSettingsStore } from "@/store/settingsStore";
import apiClient from "@/lib/api";

// ── Types ─────────────────────────────────────────────────────────────────────

interface NavItem {
  href: string;
  label: string;
  icon: React.ReactNode;
  alwaysShow: boolean;
}

interface SidebarStats {
  dailyStreak: number;
  wordsToday: number;
}

// ── Nav item component ────────────────────────────────────────────────────────

function NavLink({
  href,
  label,
  icon,
  collapsed,
  active,
}: Readonly<{
  href: string;
  label: string;
  icon: React.ReactNode;
  collapsed: boolean;
  active: boolean;
}>) {
  return (
    <Link
      href={href}
      title={collapsed ? label : undefined}
      className={cn(
        "flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors",
        collapsed ? "justify-center" : "",
        active
          ? "bg-zinc-700 text-white font-medium"
          : "text-zinc-400 hover:text-white hover:bg-zinc-800",
      )}
    >
      <span className="shrink-0">{icon}</span>
      {!collapsed && <span className="truncate">{label}</span>}
    </Link>
  );
}

// ── Bottom AI status ──────────────────────────────────────────────────────────

function AIStatusDot({
  configured,
  providerName,
  collapsed,
}: Readonly<{
  configured: boolean;
  providerName: string | null;
  collapsed: boolean;
}>) {
  const label = configured ? (providerName ?? "AI aktif") : "No AI";
  const dot = configured ? (
    <Wifi size={14} className="text-emerald-400" />
  ) : (
    <WifiOff size={14} className="text-zinc-600" />
  );

  if (collapsed) {
    return (
      <div title={label} className="flex justify-center py-1">
        {dot}
      </div>
    );
  }

  return (
    <div className="flex items-center gap-2 px-3 py-1">
      {dot}
      <span className={cn("text-xs truncate", configured ? "text-emerald-400" : "text-zinc-600")}>
        {label}
      </span>
    </div>
  );
}

// ── Daily stats ───────────────────────────────────────────────────────────────

function DailyStats({
  stats,
  collapsed,
}: Readonly<{
  stats: SidebarStats;
  collapsed: boolean;
}>) {
  if (collapsed) {
    return (
      <div className="flex flex-col items-center gap-1 py-1 text-xs text-zinc-500">
        <span title={`${stats.dailyStreak} hari streak`}>
          <Flame size={14} className={stats.dailyStreak > 0 ? "text-orange-400" : "text-zinc-700"} />
        </span>
      </div>
    );
  }

  return (
    <div className="px-3 py-1 space-y-0.5">
      <p className="text-xs text-zinc-500 flex items-center gap-1.5">
        <Flame size={12} className={stats.dailyStreak > 0 ? "text-orange-400" : "text-zinc-700"} />
        {stats.dailyStreak} hari streak
      </p>
      <p className="text-xs text-zinc-600">
        {stats.wordsToday} kata hari ini
      </p>
    </div>
  );
}

// ── Sidebar ────────────────────────────────────────────────────────────────────

interface SidebarProps {
  collapsed: boolean;
  onToggle: () => void;
}

export function Sidebar({ collapsed, onToggle }: Readonly<SidebarProps>) {
  const pathname = usePathname();
  const currentVideo = usePlayerStore((s) => s.currentVideo);
  const { isAIConfigured, aiProviderName } = useSettingsStore();

  const [stats, setStats] = useState<SidebarStats>({ dailyStreak: 0, wordsToday: 0 });

  // Load quick stats on mount
  useEffect(() => {
    apiClient
      .get<{ daily_streak: number; words_by_status: Record<string, number> }>(
        "/api/progress/dashboard?days=1",
      )
      .then(({ data }) => {
        const today = data.words_by_status
          ? Object.values(data.words_by_status).reduce((a, b) => a + b, 0)
          : 0;
        setStats({ dailyStreak: data.daily_streak ?? 0, wordsToday: today });
      })
      .catch(() => {});
  }, []);

  const NAV_ITEMS: NavItem[] = [
    {
      href: "/library",
      label: "Perpustakaan",
      icon: <BookOpen size={18} />,
      alwaysShow: true,
    },
    {
      href: "/player",
      label: "Player",
      icon: <Play size={18} />,
      alwaysShow: false,
    },
    {
      href: "/flashcards",
      label: "Flashcard",
      icon: <Layers size={18} />,
      alwaysShow: true,
    },
    {
      href: "/quiz",
      label: "Quiz",
      icon: <Brain size={18} />,
      alwaysShow: true,
    },
    {
      href: "/progress",
      label: "Progres",
      icon: <BarChart2 size={18} />,
      alwaysShow: true,
    },
    {
      href: "/settings",
      label: "Pengaturan",
      icon: <Settings size={18} />,
      alwaysShow: true,
    },
  ];

  const visibleItems = NAV_ITEMS.filter(
    (item) => item.alwaysShow || (item.href === "/player" && currentVideo !== null),
  );

  return (
    <aside
      className={cn(
        "flex flex-col h-full bg-zinc-900 border-r border-zinc-800 transition-all duration-200",
        collapsed ? "w-[60px]" : "w-[240px]",
      )}
    >
      {/* Logo / brand */}
      <div
        className={cn(
          "flex items-center h-14 border-b border-zinc-800 px-3 shrink-0",
          collapsed ? "justify-center" : "gap-3",
        )}
      >
        <span className="text-yellow-400 font-bold text-lg shrink-0">L</span>
        {!collapsed && (
          <span className="text-white font-semibold text-sm truncate">Lingua Studio</span>
        )}
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto px-2 py-3 space-y-0.5">
        {visibleItems.map((item) => (
          <NavLink
            key={item.href}
            href={item.href}
            label={item.label}
            icon={item.icon}
            collapsed={collapsed}
            active={pathname === item.href || pathname.startsWith(`${item.href}/`)}
          />
        ))}
      </nav>

      {/* Bottom status area */}
      <div className="border-t border-zinc-800 py-2 space-y-1">
        <AIStatusDot
          configured={isAIConfigured}
          providerName={aiProviderName}
          collapsed={collapsed}
        />
        <DailyStats stats={stats} collapsed={collapsed} />
      </div>

      {/* Collapse toggle */}
      <div className="border-t border-zinc-800 p-2">
        <button
          type="button"
          onClick={onToggle}
          aria-label={collapsed ? "Perluas sidebar" : "Ciutkan sidebar"}
          className={cn(
            "flex items-center justify-center w-full h-8 rounded-lg",
            "text-zinc-500 hover:text-white hover:bg-zinc-800 transition-colors",
          )}
        >
          {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
        </button>
      </div>
    </aside>
  );
}
