"use client";

import { useEffect, useState } from "react";
import {
  Bot,
  Subtitles,
  Mic,
  BookOpen,
  HardDrive,
  CheckCircle,
  AlertCircle,
  Trash2,
  RefreshCw,
} from "lucide-react";
import { apiGet, apiPost, apiPut } from "@/lib/api";
import { cn } from "@/lib/utils";

// ── Types ─────────────────────────────────────────────────────────────────────

interface Settings {
  theme: string;
  ui_language: string;
  default_target_language: string;
  playback_speed: string;
  subtitle_font_size: string;
  subtitle_position: string;
  ai_provider: string;
  whisper_model: string;
  auto_pause_on_click: string;
  daily_goal_minutes: string;
  [key: string]: string;
}

interface DirStats {
  size_bytes: number;
  file_count: number;
}

interface StorageStats {
  videos: DirStats;
  audio_cache: DirStats;
  subtitles: DirStats;
  exports: DirStats;
  database: DirStats;
  data_dir: string;
  videos_dir: string;
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function fmtBytes(bytes: number): string {
  if (bytes === 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  return `${(bytes / Math.pow(1024, i)).toFixed(1)} ${units[i]}`;
}

function saveLabel(saving: boolean, saved: boolean): string {
  if (saved) return "Tersimpan";
  if (saving) return "Menyimpan…";
  return "Simpan";
}

// ── Tab list ──────────────────────────────────────────────────────────────────

type TabId = "ai" | "subtitle" | "whisper" | "learning" | "storage";

interface TabDef {
  id: TabId;
  label: string;
  icon: React.ReactNode;
}

const TABS: TabDef[] = [
  { id: "ai",       label: "AI Provider",      icon: <Bot size={15} /> },
  { id: "subtitle", label: "Subtitle & Player", icon: <Subtitles size={15} /> },
  { id: "whisper",  label: "Whisper",           icon: <Mic size={15} /> },
  { id: "learning", label: "Belajar",           icon: <BookOpen size={15} /> },
  { id: "storage",  label: "Storage",           icon: <HardDrive size={15} /> },
];

// ── Section wrapper ───────────────────────────────────────────────────────────

function Section({
  title,
  children,
}: Readonly<{ title: string; children: React.ReactNode }>) {
  return (
    <div className="rounded-xl border border-zinc-700 bg-zinc-800 px-5 py-5 space-y-4">
      <h3 className="text-xs font-semibold text-zinc-400 uppercase tracking-wide">{title}</h3>
      {children}
    </div>
  );
}

// ── Form row ──────────────────────────────────────────────────────────────────

function Row({
  label,
  htmlFor,
  children,
}: Readonly<{ label: string; htmlFor: string; children: React.ReactNode }>) {
  return (
    <div className="flex items-center justify-between gap-4">
      <label htmlFor={htmlFor} className="text-sm text-zinc-300 flex-1">
        {label}
      </label>
      <div className="w-52 shrink-0">{children}</div>
    </div>
  );
}

// ── Select field ──────────────────────────────────────────────────────────────

function Select({
  id,
  value,
  options,
  onChange,
}: Readonly<{
  id: string;
  value: string;
  options: { value: string; label: string }[];
  onChange: (v: string) => void;
}>) {
  return (
    <select
      id={id}
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="w-full bg-zinc-700 border border-zinc-600 text-white text-sm rounded-lg px-3 py-1.5 outline-none focus:border-yellow-500"
    >
      {options.map((o) => (
        <option key={o.value} value={o.value}>
          {o.label}
        </option>
      ))}
    </select>
  );
}

// ── Number slider field ───────────────────────────────────────────────────────

function SliderRow({
  label,
  id,
  value,
  min,
  max,
  step,
  display,
  onChange,
}: Readonly<{
  label: string;
  id: string;
  value: number;
  min: number;
  max: number;
  step: number;
  display?: string;
  onChange: (v: number) => void;
}>) {
  return (
    <div className="flex items-center justify-between gap-4">
      <label htmlFor={id} className="text-sm text-zinc-300 flex-1">
        {label}
      </label>
      <div className="flex items-center gap-3 w-52 shrink-0">
        <input
          type="range"
          id={id}
          min={min}
          max={max}
          step={step}
          value={value}
          onChange={(e) => onChange(Number(e.target.value))}
          className="flex-1 accent-yellow-500"
        />
        <span className="text-sm text-zinc-400 w-10 text-right shrink-0">
          {display ?? value}
        </span>
      </div>
    </div>
  );
}

// ── AI Provider Tab ───────────────────────────────────────────────────────────

const AI_PROVIDERS = [
  { value: "none",      label: "Tidak aktif" },
  { value: "openai",   label: "OpenAI" },
  { value: "anthropic", label: "Anthropic (Claude)" },
  { value: "gemini",   label: "Google Gemini" },
  { value: "ollama",   label: "Ollama (lokal)" },
];

function AiTab({ savedProvider }: Readonly<{ savedProvider: string }>) {
  const [provider, setProvider] = useState(savedProvider);
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("");
  const [status, setStatus] = useState<"idle" | "loading" | "ok" | "error">("idle");
  const [errorMsg, setErrorMsg] = useState("");

  const handleActivate = async () => {
    setStatus("loading");
    setErrorMsg("");
    try {
      await apiPost("/api/ai/configure", { provider, api_key: apiKey || undefined, model: model || undefined });
      setStatus("ok");
    } catch (err) {
      setStatus("error");
      setErrorMsg(err instanceof Error ? err.message : "Gagal mengaktifkan AI");
    }
  };

  return (
    <div className="space-y-4">
      <Section title="Konfigurasi AI">
        <Row label="Provider" htmlFor="ai-provider">
          <Select
            id="ai-provider"
            value={provider}
            options={AI_PROVIDERS}
            onChange={setProvider}
          />
        </Row>

        {provider !== "none" && (
          <>
            <div className="flex items-center justify-between gap-4">
              <label htmlFor="ai-api-key" className="text-sm text-zinc-300 flex-1">
                API Key
              </label>
              <div className="w-52 shrink-0">
                <input
                  type="password"
                  id="ai-api-key"
                  placeholder="sk-…"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  className="w-full bg-zinc-700 border border-zinc-600 text-white placeholder-zinc-500 text-sm rounded-lg px-3 py-1.5 outline-none focus:border-yellow-500"
                />
              </div>
            </div>

            <div className="flex items-center justify-between gap-4">
              <label htmlFor="ai-model" className="text-sm text-zinc-300 flex-1">
                Model (opsional)
              </label>
              <div className="w-52 shrink-0">
                <input
                  type="text"
                  id="ai-model"
                  placeholder="mis. gpt-4o"
                  value={model}
                  onChange={(e) => setModel(e.target.value)}
                  className="w-full bg-zinc-700 border border-zinc-600 text-white placeholder-zinc-500 text-sm rounded-lg px-3 py-1.5 outline-none focus:border-yellow-500"
                />
              </div>
            </div>
          </>
        )}

        <div className="flex items-center justify-between pt-1">
          {status === "ok" && (
            <span className="flex items-center gap-1.5 text-sm text-emerald-400">
              <CheckCircle size={14} /> AI aktif
            </span>
          )}
          {status === "error" && (
            <span className="flex items-center gap-1.5 text-sm text-red-400">
              <AlertCircle size={14} /> {errorMsg}
            </span>
          )}
          {status !== "ok" && status !== "error" && <span />}

          <button
            type="button"
            disabled={status === "loading"}
            onClick={handleActivate}
            className="px-4 py-1.5 rounded-lg bg-yellow-500 hover:bg-yellow-400 text-zinc-900 text-sm font-medium disabled:opacity-50 transition-colors"
          >
            {status === "loading" ? "Mengaktifkan…" : "Test & Aktifkan"}
          </button>
        </div>
      </Section>

      <div className="rounded-xl border border-zinc-700 bg-zinc-900/50 px-5 py-4">
        <p className="text-xs text-zinc-500">
          API key tidak disimpan ke disk — hanya disimpan dalam memori selama sesi berjalan.
          Konfigurasi ulang setiap kali aplikasi dimulai.
        </p>
      </div>
    </div>
  );
}

// ── Subtitle & Player Tab ─────────────────────────────────────────────────────

const SUBTITLE_POSITIONS = [
  { value: "bottom", label: "Bawah" },
  { value: "top",    label: "Atas" },
];

const PLAYBACK_SPEEDS = [
  { value: "0.5",  label: "0.5×" },
  { value: "0.75", label: "0.75×" },
  { value: "1.0",  label: "1.0×" },
  { value: "1.25", label: "1.25×" },
  { value: "1.5",  label: "1.5×" },
  { value: "2.0",  label: "2.0×" },
];

function SubtitleTab({
  settings,
  onSave,
}: Readonly<{ settings: Settings; onSave: (patch: Partial<Settings>) => Promise<void> }>) {
  const [position, setPosition] = useState(settings.subtitle_position);
  const [fontSize, setFontSize] = useState(Number(settings.subtitle_font_size));
  const [speed, setSpeed] = useState(settings.playback_speed);
  const [autoPause, setAutoPause] = useState(settings.auto_pause_on_click === "true");
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const handleSave = async () => {
    setSaving(true);
    await onSave({
      subtitle_position: position,
      subtitle_font_size: String(fontSize),
      playback_speed: speed,
      auto_pause_on_click: autoPause ? "true" : "false",
    });
    setSaving(false);
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <div className="space-y-4">
      <Section title="Subtitle">
        <Row label="Posisi subtitle" htmlFor="subtitle-position">
          <Select id="subtitle-position" value={position} options={SUBTITLE_POSITIONS} onChange={setPosition} />
        </Row>
        <SliderRow
          label="Ukuran font subtitle"
          id="subtitle-font-size"
          value={fontSize}
          min={10}
          max={32}
          step={1}
          display={`${fontSize}px`}
          onChange={setFontSize}
        />
      </Section>

      <Section title="Player">
        <Row label="Kecepatan default" htmlFor="playback-speed">
          <Select id="playback-speed" value={speed} options={PLAYBACK_SPEEDS} onChange={setSpeed} />
        </Row>
        <div className="flex items-center justify-between gap-4">
          <p className="text-sm text-zinc-300 flex-1">Auto-pause saat kata diklik</p>
          <div className="w-52 shrink-0">
            <button
              type="button"
              role="switch"
              aria-checked={autoPause}
              onClick={() => setAutoPause((p) => !p)}
              className={cn(
                "relative inline-flex w-10 h-5 rounded-full transition-colors",
                autoPause ? "bg-yellow-500" : "bg-zinc-600",
              )}
            >
              <span
                className={cn(
                  "absolute top-0.5 left-0.5 w-4 h-4 rounded-full bg-white shadow transition-transform",
                  autoPause ? "translate-x-5" : "translate-x-0",
                )}
              />
            </button>
          </div>
        </div>
      </Section>

      <div className="flex justify-end pt-2">
        <button
          type="button"
          disabled={saving}
          onClick={handleSave}
          className="px-5 py-1.5 rounded-lg bg-yellow-500 hover:bg-yellow-400 text-zinc-900 text-sm font-medium disabled:opacity-50 transition-colors"
        >
          {saveLabel(saving, saved)}
        </button>
      </div>
    </div>
  );
}

// ── Whisper Tab ───────────────────────────────────────────────────────────────

const WHISPER_MODELS = [
  { value: "tiny",   label: "Tiny  (39 MB) — tercepat, kurang akurat" },
  { value: "base",   label: "Base  (74 MB) — seimbang" },
  { value: "small",  label: "Small (244 MB) — lebih akurat" },
  { value: "medium", label: "Medium (769 MB) — sangat akurat" },
  { value: "large",  label: "Large (1550 MB) — paling akurat" },
];

function WhisperTab({
  settings,
  onSave,
}: Readonly<{ settings: Settings; onSave: (patch: Partial<Settings>) => Promise<void> }>) {
  const [model, setModel] = useState(settings.whisper_model);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const handleSave = async () => {
    setSaving(true);
    await onSave({ whisper_model: model });
    setSaving(false);
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <div className="space-y-4">
      <Section title="Model Whisper">
        <Row label="Model transkripsi" htmlFor="whisper-model">
          <Select id="whisper-model" value={model} options={WHISPER_MODELS} onChange={setModel} />
        </Row>
      </Section>

      <div className="rounded-xl border border-zinc-700 bg-zinc-900/50 px-5 py-4">
        <p className="text-xs text-zinc-500">
          Model akan diunduh otomatis saat pertama kali digunakan. Model yang lebih besar
          memberikan transkripsi lebih akurat tetapi membutuhkan lebih banyak RAM dan waktu.
        </p>
      </div>

      <div className="flex justify-end pt-2">
        <button
          type="button"
          disabled={saving}
          onClick={handleSave}
          className="px-5 py-1.5 rounded-lg bg-yellow-500 hover:bg-yellow-400 text-zinc-900 text-sm font-medium disabled:opacity-50 transition-colors"
        >
          {saveLabel(saving, saved)}
        </button>
      </div>
    </div>
  );
}

// ── Learning Tab ──────────────────────────────────────────────────────────────

const TARGET_LANGUAGES = [
  { value: "en", label: "Inggris (English)" },
  { value: "ja", label: "Jepang (日本語)" },
  { value: "ko", label: "Korea (한국어)" },
  { value: "zh", label: "Mandarin (中文)" },
  { value: "fr", label: "Prancis (Français)" },
  { value: "de", label: "Jerman (Deutsch)" },
  { value: "es", label: "Spanyol (Español)" },
];

function LearningTab({
  settings,
  onSave,
}: Readonly<{ settings: Settings; onSave: (patch: Partial<Settings>) => Promise<void> }>) {
  const [targetLang, setTargetLang] = useState(settings.default_target_language);
  const [goalMinutes, setGoalMinutes] = useState(Number(settings.daily_goal_minutes));
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const handleSave = async () => {
    setSaving(true);
    await onSave({
      default_target_language: targetLang,
      daily_goal_minutes: String(goalMinutes),
    });
    setSaving(false);
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <div className="space-y-4">
      <Section title="Preferensi Belajar">
        <Row label="Bahasa target default" htmlFor="target-language">
          <Select id="target-language" value={targetLang} options={TARGET_LANGUAGES} onChange={setTargetLang} />
        </Row>
        <SliderRow
          label="Target harian"
          id="daily-goal"
          value={goalMinutes}
          min={5}
          max={120}
          step={5}
          display={`${goalMinutes} mnt`}
          onChange={setGoalMinutes}
        />
      </Section>

      <div className="flex justify-end pt-2">
        <button
          type="button"
          disabled={saving}
          onClick={handleSave}
          className="px-5 py-1.5 rounded-lg bg-yellow-500 hover:bg-yellow-400 text-zinc-900 text-sm font-medium disabled:opacity-50 transition-colors"
        >
          {saveLabel(saving, saved)}
        </button>
      </div>
    </div>
  );
}

// ── Storage Tab ───────────────────────────────────────────────────────────────

function StorageRow({
  label,
  stats,
}: Readonly<{ label: string; stats: DirStats }>) {
  return (
    <div className="flex items-center justify-between py-1">
      <span className="text-sm text-zinc-300">{label}</span>
      <span className="text-sm text-zinc-400">
        {fmtBytes(stats.size_bytes)}
        {stats.file_count > 0 && (
          <span className="text-zinc-600 text-xs ml-1">({stats.file_count} file)</span>
        )}
      </span>
    </div>
  );
}

const STORAGE_SKELETON_KEYS = ["ss1", "ss2", "ss3", "ss4", "ss5"] as const;

function StorageTab() {
  const [stats, setStats] = useState<StorageStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [clearing, setClearing] = useState(false);
  const [clearResult, setClearResult] = useState<{ deleted_count: number; freed_bytes: number } | null>(null);

  const fetchStats = async () => {
    setLoading(true);
    try {
      const data = await apiGet<StorageStats>("/api/settings/storage");
      setStats(data);
    } catch {
      // silent
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  const handleClearCache = async () => {
    if (!confirm("Hapus semua cache audio? Ini tidak dapat dibatalkan.")) return;
    setClearing(true);
    setClearResult(null);
    try {
      const result = await apiPost<{ deleted_count: number; freed_bytes: number }>("/api/settings/clear-audio-cache");
      setClearResult(result);
      await fetchStats();
    } catch {
      // silent
    } finally {
      setClearing(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-4">
        <div className="rounded-xl border border-zinc-700 bg-zinc-800 px-5 py-5 space-y-3">
          {STORAGE_SKELETON_KEYS.map((k) => (
            <div key={k} className="animate-pulse h-5 bg-zinc-700 rounded" />
          ))}
        </div>
      </div>
    );
  }

  if (!stats) {
    return <p className="text-sm text-zinc-500">Gagal memuat info storage.</p>;
  }

  const total =
    stats.videos.size_bytes +
    stats.audio_cache.size_bytes +
    stats.subtitles.size_bytes +
    stats.exports.size_bytes +
    stats.database.size_bytes;

  return (
    <div className="space-y-4">
      <Section title="Penggunaan Disk">
        <StorageRow label="Video"         stats={stats.videos} />
        <StorageRow label="Cache Audio"   stats={stats.audio_cache} />
        <StorageRow label="Subtitle"      stats={stats.subtitles} />
        <StorageRow label="Ekspor"        stats={stats.exports} />
        <StorageRow label="Database"      stats={stats.database} />
        <div className="border-t border-zinc-700 pt-2 flex items-center justify-between">
          <span className="text-sm font-medium text-zinc-300">Total</span>
          <span className="text-sm font-medium text-white">{fmtBytes(total)}</span>
        </div>
      </Section>

      <Section title="Lokasi Data">
        <p className="text-xs text-zinc-500 break-all">{stats.data_dir}</p>
      </Section>

      <Section title="Manajemen Cache">
        <div className="flex items-center justify-between gap-4">
          <div>
            <p className="text-sm text-zinc-300">Cache Audio TTS</p>
            <p className="text-xs text-zinc-500 mt-0.5">
              {fmtBytes(stats.audio_cache.size_bytes)} · {stats.audio_cache.file_count} file
            </p>
            {clearResult && (
              <p className="text-xs text-emerald-400 mt-1">
                {clearResult.deleted_count} file dihapus, {fmtBytes(clearResult.freed_bytes)} dibebaskan
              </p>
            )}
          </div>
          <button
            type="button"
            disabled={clearing || stats.audio_cache.file_count === 0}
            onClick={handleClearCache}
            className="flex items-center gap-2 px-4 py-1.5 rounded-lg bg-red-600 hover:bg-red-500 text-white text-sm disabled:opacity-50 transition-colors"
          >
            {clearing ? <RefreshCw size={13} className="animate-spin" /> : <Trash2 size={13} />}
            Hapus Cache
          </button>
        </div>
      </Section>
    </div>
  );
}

// ── Skeleton ───────────────────────────────────────────────────────────────────

function SettingsSkeleton() {
  const SKEL_KEYS = ["s1", "s2", "s3"] as const;
  return (
    <div className="space-y-4">
      {SKEL_KEYS.map((k) => (
        <div key={k} className="animate-pulse h-24 rounded-xl bg-zinc-800" />
      ))}
    </div>
  );
}

// ── Active tab content ────────────────────────────────────────────────────────

function TabContent({
  activeTab,
  settings,
  onSave,
}: Readonly<{
  activeTab: TabId;
  settings: Settings;
  onSave: (patch: Partial<Settings>) => Promise<void>;
}>) {
  if (activeTab === "ai") return <AiTab savedProvider={settings.ai_provider} />;
  if (activeTab === "subtitle") return <SubtitleTab settings={settings} onSave={onSave} />;
  if (activeTab === "whisper") return <WhisperTab settings={settings} onSave={onSave} />;
  if (activeTab === "learning") return <LearningTab settings={settings} onSave={onSave} />;
  return <StorageTab />;
}

// ── Main page ──────────────────────────────────────────────────────────────────

export default function SettingsPage() {
  const [activeTab, setActiveTab] = useState<TabId>("ai");
  const [settings, setSettings] = useState<Settings | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiGet<Settings>("/api/settings")
      .then(setSettings)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const saveSettings = async (patch: Partial<Settings>) => {
    const updated = await apiPut<Settings>("/api/settings", { settings: patch });
    setSettings(updated);
  };

  return (
    <main className="flex flex-col h-full bg-zinc-950 text-white overflow-hidden">
      {/* Header */}
      <div className="px-6 pt-5 pb-4 border-b border-zinc-800">
        <h1 className="text-xl font-bold">Pengaturan</h1>
      </div>

      <div className="flex flex-1 overflow-hidden">
        {/* Sidebar tabs */}
        <nav className="flex flex-col w-44 shrink-0 border-r border-zinc-800 py-3 gap-0.5 px-2">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={cn(
                "flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm text-left transition-colors",
                activeTab === tab.id
                  ? "bg-zinc-800 text-white font-medium"
                  : "text-zinc-400 hover:text-white hover:bg-zinc-800/50",
              )}
            >
              {tab.icon}
              {tab.label}
            </button>
          ))}
        </nav>

        {/* Content pane */}
        <div className="flex-1 overflow-y-auto px-6 py-6">
          <div className="max-w-xl space-y-4">
            {loading || !settings ? (
              <SettingsSkeleton />
            ) : (
              <TabContent
                activeTab={activeTab}
                settings={settings}
                onSave={saveSettings}
              />
            )}
          </div>
        </div>
      </div>
    </main>
  );
}
