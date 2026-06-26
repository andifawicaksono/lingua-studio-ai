"use client";

import { useEffect, useState } from "react";
import { apiGet } from "@/lib/api";
import { cn } from "@/lib/utils";

// ── Types ─────────────────────────────────────────────────────────────────────

interface WordsByStatus {
  new: number;
  learning: number;
  reviewing: number;
  mastered: number;
}

interface DayActivity {
  date: string;
  words_studied: number;
  minutes_watched: number;
}

interface TopVideo {
  id: string;
  title: string;
  watch_sessions: number;
  total_minutes: number;
}

interface DashboardStats {
  total_words_learned: number;
  total_words_saved: number;
  total_watch_time_minutes: number;
  daily_streak: number;
  words_due_for_review: number;
  quiz_accuracy_percent: number | null;
  words_by_status: WordsByStatus;
  weekly_activity: DayActivity[];
  top_videos: TopVideo[];
}

// ── Stat card ─────────────────────────────────────────────────────────────────

function StatCard({
  label,
  value,
  sub,
  accent,
}: Readonly<{ label: string; value: string | number; sub?: string; accent?: string }>) {
  return (
    <div className="flex flex-col gap-1 rounded-xl border border-zinc-700 bg-zinc-800 px-4 py-4">
      <p className="text-xs text-zinc-500 uppercase tracking-wide">{label}</p>
      <p className={cn("text-2xl font-bold", accent ?? "text-white")}>{value}</p>
      {sub && <p className="text-xs text-zinc-500">{sub}</p>}
    </div>
  );
}

// ── Status bar ────────────────────────────────────────────────────────────────

function StatusBar({
  label,
  count,
  total,
  color,
}: Readonly<{ label: string; count: number; total: number; color: string }>) {
  const pct = total > 0 ? Math.round((count / total) * 100) : 0;
  return (
    <div className="flex items-center gap-3">
      <span className="text-xs text-zinc-400 w-20 shrink-0">{label}</span>
      <div className="flex-1 h-2 bg-zinc-700 rounded-full overflow-hidden">
        <div
          className={cn("h-full rounded-full transition-all duration-700", color)}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="text-xs text-zinc-400 w-8 text-right">{count}</span>
    </div>
  );
}

// ── Heatmap ────────────────────────────────────────────────────────────────────

function heatColor(words: number): string {
  if (words === 0) return "bg-zinc-800";
  if (words <= 2) return "bg-green-900";
  if (words <= 5) return "bg-green-700";
  if (words <= 10) return "bg-green-600";
  return "bg-green-500";
}

const DAY_LABELS = ["Min", "Sen", "Sel", "Rab", "Kam", "Jum", "Sab"] as const;

function ActivityHeatmap({ activity }: Readonly<{ activity: DayActivity[] }>) {
  // Organize 35 days into 5 weeks × 7 days
  const weeks: DayActivity[][] = [];
  for (let w = 0; w < 5; w++) {
    weeks.push(activity.slice(w * 7, w * 7 + 7));
  }

  return (
    <div>
      <div className="flex gap-1.5">
        {/* Day-of-week labels */}
        <div className="flex flex-col gap-1 pt-0 pr-1">
          {DAY_LABELS.map((d) => (
            <span key={d} className="text-[10px] text-zinc-600 h-4 leading-4 w-6 text-right">
              {d}
            </span>
          ))}
        </div>

        {/* Week columns */}
        {weeks.map((week, wi) => (
          <div key={`wk${wi}`} className="flex flex-col gap-1">
            {week.map((day) => (
              <div
                key={day.date}
                title={`${day.date}: ${day.words_studied} kata, ${day.minutes_watched.toFixed(1)} mnt`}
                className={cn(
                  "w-4 h-4 rounded-sm transition-colors",
                  heatColor(day.words_studied),
                )}
              />
            ))}
          </div>
        ))}
      </div>

      {/* Legend */}
      <div className="flex items-center gap-1.5 mt-2">
        <span className="text-[10px] text-zinc-600">Kurang</span>
        {[0, 2, 5, 10, 15].map((n) => (
          <div key={n} className={cn("w-3 h-3 rounded-sm", heatColor(n))} />
        ))}
        <span className="text-[10px] text-zinc-600">Lebih</span>
      </div>
    </div>
  );
}

function quizAccuracyColor(pct: number | null): string {
  if (pct === null) return "bg-zinc-500";
  if (pct >= 80) return "bg-emerald-500";
  if (pct >= 60) return "bg-yellow-500";
  return "bg-red-500";
}

// ── Skeleton ───────────────────────────────────────────────────────────────────

function DashboardSkeleton() {
  const STAT_KEYS = ["st1", "st2", "st3", "st4"] as const;
  return (
    <div className="space-y-6 p-6">
      <div className="grid grid-cols-2 gap-3">
        {STAT_KEYS.map((k) => (
          <div key={k} className="animate-pulse h-20 rounded-xl bg-zinc-800" />
        ))}
      </div>
      <div className="animate-pulse h-48 rounded-xl bg-zinc-800" />
      <div className="animate-pulse h-32 rounded-xl bg-zinc-800" />
    </div>
  );
}

// ── Top videos list ────────────────────────────────────────────────────────────

function TopVideosList({ videos }: Readonly<{ videos: TopVideo[] }>) {
  if (videos.length === 0) {
    return <p className="text-sm text-zinc-500">Belum ada sesi menonton.</p>;
  }
  return (
    <ol className="space-y-2">
      {videos.map((v, idx) => (
        <li key={v.id} className="flex items-center gap-3">
          <span className="text-xs text-zinc-600 w-4 shrink-0">{idx + 1}.</span>
          <p className="text-sm text-white flex-1 truncate">{v.title}</p>
          <span className="text-xs text-zinc-500 shrink-0">
            {v.watch_sessions} sesi · {v.total_minutes.toFixed(0)} mnt
          </span>
        </li>
      ))}
    </ol>
  );
}

// ── Main page ──────────────────────────────────────────────────────────────────

export default function ProgressPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiGet<DashboardStats>("/api/progress/dashboard?days=30")
      .then(setStats)
      .catch(() => setError("Gagal memuat statistik."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <DashboardSkeleton />;

  if (error || !stats) {
    return (
      <main className="flex h-full items-center justify-center bg-zinc-950 text-white">
        <p className="text-sm text-zinc-500">{error ?? "Tidak ada data."}</p>
      </main>
    );
  }

  const totalWords =
    stats.words_by_status.new +
    stats.words_by_status.learning +
    stats.words_by_status.reviewing +
    stats.words_by_status.mastered;

  const streakLabel = stats.daily_streak === 0
    ? "Mulai streak hari ini!"
    : `${stats.daily_streak} hari berturut-turut`;

  return (
    <main className="flex flex-col h-full bg-zinc-950 text-white overflow-y-auto">
      {/* Header */}
      <div className="px-6 pt-5 pb-4 border-b border-zinc-800">
        <h1 className="text-xl font-bold">Progres Belajar</h1>
        <p className="text-sm text-zinc-400 mt-0.5">Statistik 30 hari terakhir</p>
      </div>

      <div className="px-6 py-6 space-y-6 max-w-2xl mx-auto w-full">
        {/* Stats grid */}
        <div className="grid grid-cols-2 gap-3">
          <StatCard
            label="Streak"
            value={`${stats.daily_streak} 🔥`}
            sub={streakLabel}
            accent="text-yellow-400"
          />
          <StatCard
            label="Kata Dipelajari"
            value={stats.total_words_learned}
            sub={`dari ${stats.total_words_saved} total kata`}
            accent="text-emerald-400"
          />
          <StatCard
            label="Waktu Menonton"
            value={`${stats.total_watch_time_minutes.toFixed(0)} mnt`}
            sub="total dari semua video"
          />
          <StatCard
            label="Perlu Review"
            value={stats.words_due_for_review}
            sub="kata menunggu review"
            accent={stats.words_due_for_review > 0 ? "text-orange-400" : "text-white"}
          />
        </div>

        {/* Quiz accuracy */}
        {stats.quiz_accuracy_percent !== null && (
          <div className="rounded-xl border border-zinc-700 bg-zinc-800 px-5 py-4">
            <p className="text-xs text-zinc-500 uppercase tracking-wide mb-2">Akurasi Quiz</p>
            <div className="flex items-center gap-4">
              <p className="text-3xl font-bold text-white">
                {stats.quiz_accuracy_percent.toFixed(0)}%
              </p>
              <div className="flex-1 h-2 bg-zinc-700 rounded-full overflow-hidden">
                <div
                  className={cn(
                    "h-full rounded-full transition-all duration-700",
                    quizAccuracyColor(stats.quiz_accuracy_percent),
                  )}
                  style={{ width: `${stats.quiz_accuracy_percent}%` }}
                />
              </div>
            </div>
          </div>
        )}

        {/* Words by status */}
        <div className="rounded-xl border border-zinc-700 bg-zinc-800 px-5 py-4 space-y-3">
          <p className="text-xs text-zinc-500 uppercase tracking-wide">Kata per Status</p>
          <StatusBar
            label="Baru"
            count={stats.words_by_status.new}
            total={totalWords}
            color="bg-zinc-400"
          />
          <StatusBar
            label="Belajar"
            count={stats.words_by_status.learning}
            total={totalWords}
            color="bg-blue-500"
          />
          <StatusBar
            label="Review"
            count={stats.words_by_status.reviewing}
            total={totalWords}
            color="bg-yellow-500"
          />
          <StatusBar
            label="Mahir"
            count={stats.words_by_status.mastered}
            total={totalWords}
            color="bg-emerald-500"
          />
          <p className="text-xs text-zinc-600 pt-1">{totalWords} kata total</p>
        </div>

        {/* Activity heatmap */}
        <div className="rounded-xl border border-zinc-700 bg-zinc-800 px-5 py-4">
          <p className="text-xs text-zinc-500 uppercase tracking-wide mb-4">
            Aktivitas 5 Minggu Terakhir
          </p>
          <ActivityHeatmap activity={stats.weekly_activity} />
        </div>

        {/* Top videos */}
        <div className="rounded-xl border border-zinc-700 bg-zinc-800 px-5 py-4">
          <p className="text-xs text-zinc-500 uppercase tracking-wide mb-3">Video Teratas</p>
          <TopVideosList videos={stats.top_videos} />
        </div>
      </div>
    </main>
  );
}
