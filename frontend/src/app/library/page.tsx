"use client";

import { useEffect, useRef, useState } from "react";
import { Film, Download, FolderOpen, Clock, Trash2, AlertCircle } from "lucide-react";
import { apiGet, apiPost, apiDelete } from "@/lib/api";
import { openVideoFile } from "@/lib/fileInput";
import { cn, formatDuration, formatFileSize } from "@/lib/utils";

interface Video {
  id: string;
  title: string;
  source_type: string;
  thumbnail_path: string | null;
  duration_seconds: number | null;
  file_size_bytes: number | null;
  status: "pending" | "downloading" | "processing" | "ready" | "error";
  error_message: string | null;
  created_at: string;
  subtitle_count: number;
}

interface VideoListResponse {
  items: Video[];
  total: number;
  page: number;
  per_page: number;
}

// ── Circular progress indicator ───────────────────────────────────────────────

function CircleProgress({ percent }: Readonly<{ percent: number }>) {
  const r = 36;
  const circ = 2 * Math.PI * r;
  const offset = circ * (1 - Math.min(Math.max(percent, 0), 100) / 100);
  return (
    <div className="relative w-20 h-20">
      <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
        {/* Track */}
        <circle cx="50" cy="50" r={r} fill="none" stroke="#3f3f46" strokeWidth="7" />
        {/* Fill */}
        <circle
          cx="50"
          cy="50"
          r={r}
          fill="none"
          stroke="#3b82f6"
          strokeWidth="7"
          strokeLinecap="round"
          strokeDasharray={circ}
          strokeDashoffset={offset}
          style={{ transition: "stroke-dashoffset 0.5s ease" }}
        />
      </svg>
      <span className="absolute inset-0 flex items-center justify-center text-sm font-bold text-white tabular-nums">
        {Math.round(percent)}%
      </span>
    </div>
  );
}

// ── Status badge ──────────────────────────────────────────────────────────────

function StatusBadge({ status }: Readonly<{ status: string }>) {
  const map: Record<string, string> = {
    ready: "bg-emerald-500/20 text-emerald-300",
    downloading: "bg-blue-500/20 text-blue-300",
    processing: "bg-yellow-500/20 text-yellow-300",
    pending: "bg-zinc-600/40 text-zinc-400",
    error: "bg-red-500/20 text-red-300",
  };
  return (
    <span className={cn("text-xs font-medium px-2 py-0.5 rounded-full", map[status] ?? map.pending)}>
      {status}
    </span>
  );
}

// ── Video card ────────────────────────────────────────────────────────────────

function VideoCard({
  video,
  progress,
  onDelete,
}: Readonly<{
  video: Video;
  progress?: { percent: number; speed: string; eta: string };
  onDelete: (id: string) => void;
}>) {
  const thumbUrl = video.thumbnail_path
    ? `http://127.0.0.1:8000/api/videos/${video.id}/thumbnail`
    : null;

  const isActive = video.status === "downloading" || video.status === "pending";

  return (
    <div className="group relative flex flex-col rounded-xl overflow-hidden border border-zinc-700 bg-zinc-800 hover:border-zinc-500 transition-colors">
      {/* Thumbnail */}
      <div className="relative aspect-video bg-zinc-900 flex items-center justify-center">
        {thumbUrl ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={thumbUrl}
            alt={video.title}
            className={cn("w-full h-full object-cover", isActive && "opacity-30")}
          />
        ) : (
          <Film size={32} className="text-zinc-600" />
        )}

        {/* Download overlay — circle progress + speed/ETA */}
        {isActive && (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-2">
            <CircleProgress percent={progress?.percent ?? 0} />
            {progress && (progress.speed !== "—" || progress.eta !== "—") && (
              <p className="text-xs text-zinc-400 tabular-nums">
                {progress.speed} · ETA {progress.eta}
              </p>
            )}
          </div>
        )}

        {!isActive && video.duration_seconds != null && (
          <span className="absolute bottom-1 right-1 bg-black/70 text-white text-xs px-1.5 rounded">
            {formatDuration(video.duration_seconds)}
          </span>
        )}
      </div>

      {/* Info */}
      <div className="flex flex-col gap-1 p-3 flex-1">
        <p className="text-sm font-medium text-white line-clamp-2">{video.title}</p>

        <div className="flex items-center justify-between mt-auto pt-2">
          <StatusBadge status={video.status} />
          {video.file_size_bytes != null && (
            <span className="text-xs text-zinc-500">{formatFileSize(video.file_size_bytes)}</span>
          )}
        </div>

        {video.status === "error" && video.error_message && (
          <p className="text-xs text-red-400 mt-1 flex items-start gap-1">
            <AlertCircle size={12} className="shrink-0 mt-0.5" />
            {video.error_message}
          </p>
        )}
      </div>

      {/* Delete button */}
      <button
        onClick={() => onDelete(video.id)}
        className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 bg-black/60 hover:bg-red-600 text-white rounded-full p-1 transition-all"
        aria-label="Hapus video"
      >
        <Trash2 size={13} />
      </button>
    </div>
  );
}

// ── YouTube URL modal ─────────────────────────────────────────────────────────

function YoutubeModal({
  onClose,
  onSubmit,
}: Readonly<{
  onClose: () => void;
  onSubmit: (url: string) => void;
}>) {
  const [url, setUrl] = useState("");
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-zinc-800 border border-zinc-700 rounded-2xl p-6 w-full max-w-md shadow-2xl">
        <h2 className="text-lg font-semibold text-white mb-4">Download dari YouTube</h2>
        <input
          autoFocus
          type="url"
          placeholder="https://www.youtube.com/watch?v=..."
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && url && onSubmit(url)}
          className="w-full bg-zinc-700 border border-zinc-600 text-white placeholder-zinc-500 rounded-lg px-3 py-2 text-sm outline-none focus:border-yellow-500"
        />
        <div className="flex justify-end gap-2 mt-4">
          <button
            onClick={onClose}
            className="px-4 py-1.5 rounded-lg text-sm text-zinc-400 hover:text-white transition-colors"
          >
            Batal
          </button>
          <button
            disabled={!url}
            onClick={() => onSubmit(url)}
            className="px-4 py-1.5 rounded-lg bg-yellow-500 text-zinc-900 text-sm font-medium hover:bg-yellow-400 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            Download
          </button>
        </div>
      </div>
    </div>
  );
}

// ── Library grid (extracted to avoid nested ternary) ─────────────────────────

const SKELETON_KEYS = ["sk1", "sk2", "sk3", "sk4", "sk5", "sk6", "sk7", "sk8"] as const;

function LibraryGrid({
  loading,
  videos,
  progress,
  onDelete,
}: Readonly<{
  loading: boolean;
  videos: Video[];
  progress: Record<string, { percent: number; speed: string; eta: string }>;
  onDelete: (id: string) => void;
}>) {
  if (loading) {
    return (
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
        {SKELETON_KEYS.map((k) => (
          <div key={k} className="animate-pulse rounded-xl bg-zinc-800 aspect-video" />
        ))}
      </div>
    );
  }

  if (videos.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full gap-3 text-zinc-500">
        <Clock size={40} />
        <p className="text-base">Belum ada video. Import atau download untuk mulai belajar.</p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
      {videos.map((video) => (
        <VideoCard
          key={video.id}
          video={video}
          progress={progress[video.id]}
          onDelete={onDelete}
        />
      ))}
    </div>
  );
}

// ── Page ──────────────────────────────────────────────────────────────────────

export default function LibraryPage() {
  const [videos, setVideos] = useState<Video[]>([]);
  const [loading, setLoading] = useState(true);
  const [showYoutubeModal, setShowYoutubeModal] = useState(false);
  const [progress, setProgress] = useState<
    Record<string, { percent: number; speed: string; eta: string }>
  >({});
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const fetchVideos = async () => {
    try {
      const data = await apiGet<VideoListResponse>("/api/videos");
      setVideos(data.items);
    } catch {
      // silent
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchVideos();
  }, []);

  // Poll downloading videos every 2 seconds
  useEffect(() => {
    const active = videos.filter((v) => v.status === "downloading" || v.status === "pending");
    if (active.length === 0) {
      if (pollRef.current) clearInterval(pollRef.current);
      return;
    }

    pollRef.current = setInterval(async () => {
      const updates: Record<string, { percent: number; speed: string; eta: string }> = {};
      let anyFinished = false;

      await Promise.all(
        active.map(async (v) => {
          try {
            const d = await apiGet<{
              status: string;
              percent?: number;
              speed?: string;
              eta?: string;
            }>(`/api/videos/${v.id}/status`);
            if (d.status === "ready" || d.status === "error") anyFinished = true;
            if (d.percent != null) {
              updates[v.id] = {
                percent: d.percent,
                speed: d.speed ?? "—",
                eta: d.eta ?? "—",
              };
            }
          } catch {
            // ignore
          }
        }),
      );

      setProgress((p) => ({ ...p, ...updates }));
      if (anyFinished) fetchVideos();
    }, 2000);

    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, [videos]);

  const handleImportLocal = async () => {
    try {
      const filePath = await openVideoFile();
      if (!filePath) return;
      await apiPost("/api/videos/import", { file_path: filePath });
      await fetchVideos();
    } catch {
      // user cancelled or error
    }
  };

  const handleYoutubeSubmit = async (url: string) => {
    setShowYoutubeModal(false);
    try {
      const data = await apiPost<{ video_id: string }>("/api/videos/download", { url });
      const placeholder: Video = {
        id: data.video_id,
        title: "Mengunduh…",
        source_type: "youtube",
        thumbnail_path: null,
        duration_seconds: null,
        file_size_bytes: null,
        status: "pending",
        error_message: null,
        created_at: new Date().toISOString(),
        subtitle_count: 0,
      };
      setVideos((vs) => [placeholder, ...vs]);
    } catch {
      // silent
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Hapus video ini?")) return;
    try {
      await apiDelete(`/api/videos/${id}`);
      setVideos((vs) => vs.filter((v) => v.id !== id));
      setProgress((p) => {
        const copy = { ...p };
        delete copy[id];
        return copy;
      });
    } catch {
      // silent
    }
  };

  return (
    <main className="flex flex-col h-full bg-zinc-950 text-white">
      {/* Toolbar */}
      <div className="flex items-center gap-3 px-6 py-4 border-b border-zinc-800">
        <h1 className="text-xl font-bold flex-1">Perpustakaan Video</h1>
        <button
          onClick={handleImportLocal}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-sm transition-colors"
        >
          <FolderOpen size={15} />
          Import Video Lokal
        </button>
        <button
          onClick={() => setShowYoutubeModal(true)}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-yellow-500 hover:bg-yellow-400 text-zinc-900 text-sm font-medium transition-colors"
        >
          <Download size={15} />
          Download dari YouTube
        </button>
      </div>

      {/* Grid */}
      <div className="flex-1 overflow-y-auto px-6 py-5">
        <LibraryGrid
          loading={loading}
          videos={videos}
          progress={progress}
          onDelete={handleDelete}
        />
      </div>

      {showYoutubeModal && (
        <YoutubeModal
          onClose={() => setShowYoutubeModal(false)}
          onSubmit={handleYoutubeSubmit}
        />
      )}
    </main>
  );
}
