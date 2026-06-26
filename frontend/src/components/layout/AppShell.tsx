"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Wifi, WifiOff } from "lucide-react";
import { cn } from "@/lib/utils";
import { Sidebar } from "./Sidebar";
import SearchBar from "./SearchBar";
import { usePlayerStore } from "@/store/playerStore";
import { useSettingsStore } from "@/store/settingsStore";
import { useDictionaryStore } from "@/store/dictionaryStore";

// ── Types ─────────────────────────────────────────────────────────────────────

interface AppShellProps {
  children: React.ReactNode;
}

// ── Top bar ────────────────────────────────────────────────────────────────────

function TopBar({
  sidebarCollapsed,
}: Readonly<{ sidebarCollapsed: boolean }>) {
  const currentVideo = usePlayerStore((s) => s.currentVideo);
  const { isAIConfigured, aiProviderName } = useSettingsStore();

  return (
    <header
      className={cn(
        "flex items-center gap-4 h-14 px-4 border-b border-zinc-800 bg-zinc-950 shrink-0",
      )}
    >
      {/* Search bar */}
      <div className="flex-1 max-w-xs">
        <SearchBar />
      </div>

      {/* Current video info */}
      {currentVideo && (
        <div className="hidden md:flex items-center gap-2 text-sm text-zinc-400 flex-1 min-w-0">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 shrink-0" />
          <span className="truncate">{currentVideo.title}</span>
        </div>
      )}

      <div className="ml-auto flex items-center gap-3 shrink-0">
        {/* AI status */}
        <div className="flex items-center gap-1.5">
          {isAIConfigured ? (
            <Wifi size={14} className="text-emerald-400" />
          ) : (
            <WifiOff size={14} className="text-zinc-600" />
          )}
          <span className={cn("text-xs hidden sm:inline", isAIConfigured ? "text-emerald-400" : "text-zinc-600")}>
            {isAIConfigured ? (aiProviderName ?? "AI") : "No AI"}
          </span>
        </div>
      </div>
    </header>
  );
}

// ── Keyboard shortcuts hook ────────────────────────────────────────────────────

function useKeyboardShortcuts() {
  const {
    isPlaying,
    togglePlay,
    currentTime,
    setCurrentTime,
    activePanel,
    closePanel,
    toggleTranslation,
  } = usePlayerStore();
  const { closePanel: closeDictPanel } = useDictionaryStore();

  // Ref to ReactPlayer seekTo — components must set this via playerStore or a ref
  const seekRef = useRef<((t: number) => void) | null>(null);

  const handleKey = useCallback(
    (e: KeyboardEvent) => {
      // Never intercept when typing in an input element
      const tag = (e.target as HTMLElement)?.tagName?.toLowerCase();
      if (tag === "input" || tag === "textarea" || tag === "select") return;
      const el = e.target as HTMLElement;
      if (el.isContentEditable) return;

      switch (e.key) {
        case " ":
          e.preventDefault();
          togglePlay();
          break;

        case "ArrowLeft":
          e.preventDefault();
          setCurrentTime(Math.max(0, currentTime - 5));
          break;

        case "ArrowRight":
          e.preventDefault();
          setCurrentTime(currentTime + 5);
          break;

        case "t":
        case "T":
          e.preventDefault();
          toggleTranslation();
          break;

        case "f":
        case "F":
          e.preventDefault();
          document.fullscreenElement
            ? document.exitFullscreen().catch(() => {})
            : document.documentElement.requestFullscreen().catch(() => {});
          break;

        case "Escape":
          e.preventDefault();
          if (activePanel) closePanel();
          closeDictPanel();
          break;

        default:
          break;
      }
    },
    [
      togglePlay,
      currentTime,
      setCurrentTime,
      toggleTranslation,
      activePanel,
      closePanel,
      closeDictPanel,
    ],
  );

  useEffect(() => {
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [handleKey]);
}

// ── AppShell ──────────────────────────────────────────────────────────────────

export function AppShell({ children }: Readonly<AppShellProps>) {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const { loadSettings } = useSettingsStore();
  const { checkAIStatus } = useDictionaryStore();

  // Register global keyboard shortcuts
  useKeyboardShortcuts();

  // Bootstrap settings and AI status on mount
  useEffect(() => {
    loadSettings();
    checkAIStatus();
  }, [loadSettings, checkAIStatus]);

  const toggleSidebar = useCallback(() => {
    setSidebarCollapsed((c) => !c);
  }, []);

  return (
    <div className="flex h-screen bg-zinc-950 text-white overflow-hidden">
      {/* Sidebar */}
      <Sidebar collapsed={sidebarCollapsed} onToggle={toggleSidebar} />

      {/* Main area */}
      <div className="flex flex-col flex-1 min-w-0 overflow-hidden">
        <TopBar sidebarCollapsed={sidebarCollapsed} />

        {/* Page content */}
        <div className="flex-1 overflow-hidden">
          {children}
        </div>
      </div>
    </div>
  );
}
