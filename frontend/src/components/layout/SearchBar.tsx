"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Search, X, BookOpen, Film, AlignLeft } from "lucide-react";
import { useRouter } from "next/navigation";
import { apiGet } from "@/lib/api";
import { cn } from "@/lib/utils";

// ── Types ─────────────────────────────────────────────────────────────────────

interface WordResult {
  id: string;
  word: string;
  language_code: string;
  reading: string | null;
  definition: string | null;
  cefr_level: string | null;
  type: "word";
}

interface VideoResult {
  id: string;
  title: string;
  source_type: string;
  duration_seconds: number | null;
  type: "video";
}

interface SubtitleResult {
  id: string;
  text: string;
  start_time: number;
  video_id: string;
  video_title: string;
  type: "subtitle";
}

type SearchResult = WordResult | VideoResult | SubtitleResult;

interface SearchAll {
  words: WordResult[];
  videos: VideoResult[];
  subtitles: SubtitleResult[];
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function flattenResults(data: SearchAll): SearchResult[] {
  return [
    ...data.words.slice(0, 5),
    ...data.videos.slice(0, 5),
    ...data.subtitles.slice(0, 5),
  ];
}

function fmtTime(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

// ── Result item renderers (avoid nested ternaries) ────────────────────────────

function WordItem({ result }: Readonly<{ result: WordResult }>) {
  return (
    <div className="flex items-start gap-2.5">
      <BookOpen size={13} className="mt-0.5 shrink-0 text-blue-400" />
      <div className="min-w-0">
        <p className="text-sm text-white font-medium">
          {result.word}
          {result.reading && (
            <span className="text-zinc-500 text-xs ml-1.5">[{result.reading}]</span>
          )}
        </p>
        {result.definition && (
          <p className="text-xs text-zinc-400 truncate">{result.definition}</p>
        )}
      </div>
      {result.cefr_level && (
        <span className="ml-auto shrink-0 text-[10px] text-zinc-600 border border-zinc-700 rounded px-1">
          {result.cefr_level}
        </span>
      )}
    </div>
  );
}

function VideoItem({ result }: Readonly<{ result: VideoResult }>) {
  return (
    <div className="flex items-center gap-2.5">
      <Film size={13} className="shrink-0 text-yellow-400" />
      <p className="text-sm text-white truncate flex-1">{result.title}</p>
    </div>
  );
}

function SubtitleItem({ result }: Readonly<{ result: SubtitleResult }>) {
  return (
    <div className="flex items-start gap-2.5">
      <AlignLeft size={13} className="mt-0.5 shrink-0 text-emerald-400" />
      <div className="min-w-0 flex-1">
        <p className="text-xs text-zinc-500 truncate">{result.video_title}</p>
        <p className="text-sm text-white line-clamp-2">{result.text}</p>
      </div>
      <span className="shrink-0 text-xs text-zinc-600 ml-auto">
        {fmtTime(result.start_time)}
      </span>
    </div>
  );
}

function ResultItem({ result }: Readonly<{ result: SearchResult }>) {
  if (result.type === "word") return <WordItem result={result} />;
  if (result.type === "video") return <VideoItem result={result} />;
  return <SubtitleItem result={result} />;
}

function resultKey(r: SearchResult): string {
  return `${r.type}-${r.id}`;
}

// ── Section header ────────────────────────────────────────────────────────────

function SectionHeader({ label }: Readonly<{ label: string }>) {
  return (
    <p className="px-3 pt-2 pb-0.5 text-[10px] font-semibold text-zinc-600 uppercase tracking-wider">
      {label}
    </p>
  );
}

// ── Dropdown ──────────────────────────────────────────────────────────────────

function ResultDropdown({
  data,
  activeIndex,
  flatList,
  onSelect,
}: Readonly<{
  data: SearchAll;
  activeIndex: number;
  flatList: SearchResult[];
  onSelect: (r: SearchResult) => void;
}>) {
  const isEmpty =
    data.words.length === 0 && data.videos.length === 0 && data.subtitles.length === 0;

  if (isEmpty) {
    return (
      <div className="px-4 py-6 text-center text-sm text-zinc-500">Tidak ada hasil</div>
    );
  }

  let cursor = 0;

  return (
    <>
      {data.words.length > 0 && (
        <>
          <SectionHeader label="Kosakata" />
          {data.words.slice(0, 5).map((r) => {
            const idx = cursor++;
            return (
              <button
                key={resultKey(r)}
                type="button"
                onMouseDown={() => onSelect(r)}
                className={cn(
                  "w-full text-left px-3 py-2 transition-colors",
                  activeIndex === idx ? "bg-zinc-700" : "hover:bg-zinc-700/60",
                )}
              >
                <ResultItem result={r} />
              </button>
            );
          })}
        </>
      )}

      {data.videos.length > 0 && (
        <>
          <SectionHeader label="Video" />
          {data.videos.slice(0, 5).map((r) => {
            const idx = cursor++;
            return (
              <button
                key={resultKey(r)}
                type="button"
                onMouseDown={() => onSelect(r)}
                className={cn(
                  "w-full text-left px-3 py-2 transition-colors",
                  activeIndex === idx ? "bg-zinc-700" : "hover:bg-zinc-700/60",
                )}
              >
                <ResultItem result={r} />
              </button>
            );
          })}
        </>
      )}

      {data.subtitles.length > 0 && (
        <>
          <SectionHeader label="Subtitle" />
          {data.subtitles.slice(0, 5).map((r) => {
            const idx = cursor++;
            return (
              <button
                key={resultKey(r)}
                type="button"
                onMouseDown={() => onSelect(r)}
                className={cn(
                  "w-full text-left px-3 py-2 transition-colors",
                  activeIndex === idx ? "bg-zinc-700" : "hover:bg-zinc-700/60",
                )}
              >
                <ResultItem result={r} />
              </button>
            );
          })}
        </>
      )}
    </>
  );
}

// ── Main SearchBar ─────────────────────────────────────────────────────────────

export default function SearchBar() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchAll | null>(null);
  const [loading, setLoading] = useState(false);
  const [open, setOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const inputRef = useRef<HTMLInputElement>(null);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const router = useRouter();

  const flatList: SearchResult[] = results ? flattenResults(results) : [];

  const doSearch = useCallback(async (q: string) => {
    if (!q.trim()) {
      setResults(null);
      return;
    }
    setLoading(true);
    try {
      const data = await apiGet<SearchAll>(`/api/search?q=${encodeURIComponent(q)}&limit=15`);
      setResults(data);
      setOpen(true);
      setActiveIndex(-1);
    } catch {
      setResults(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
    if (!query.trim()) {
      setResults(null);
      setOpen(false);
      return;
    }
    debounceRef.current = setTimeout(() => doSearch(query), 300);
    return () => {
      if (debounceRef.current) clearTimeout(debounceRef.current);
    };
  }, [query, doSearch]);

  const handleSelect = (r: SearchResult) => {
    setOpen(false);
    setQuery("");
    if (r.type === "video") {
      router.push(`/player?id=${r.id}`);
    } else if (r.type === "subtitle") {
      router.push(`/player?id=${r.video_id}&t=${Math.floor(r.start_time)}`);
    }
    // word results: just close dropdown (no dedicated word page)
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (!open || flatList.length === 0) return;

    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActiveIndex((i) => (i + 1) % flatList.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActiveIndex((i) => (i - 1 + flatList.length) % flatList.length);
    } else if (e.key === "Enter" && activeIndex >= 0) {
      e.preventDefault();
      handleSelect(flatList[activeIndex]);
    } else if (e.key === "Escape") {
      setOpen(false);
      inputRef.current?.blur();
    }
  };

  const handleClear = () => {
    setQuery("");
    setResults(null);
    setOpen(false);
    inputRef.current?.focus();
  };

  return (
    <div className="relative w-64">
      {/* Input */}
      <div className="flex items-center gap-2 bg-zinc-800 border border-zinc-700 rounded-lg px-3 py-1.5 focus-within:border-zinc-500 transition-colors">
        <Search size={14} className="shrink-0 text-zinc-500" />
        <input
          ref={inputRef}
          type="search"
          placeholder="Cari kata, video…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onFocus={() => results && setOpen(true)}
          onBlur={() => setTimeout(() => setOpen(false), 150)}
          onKeyDown={handleKeyDown}
          className="flex-1 bg-transparent text-sm text-white placeholder-zinc-500 outline-none"
          aria-label="Cari kata, video, atau subtitle"
          aria-autocomplete="list"
          aria-expanded={open}
        />
        {loading && (
          <span className="w-3 h-3 rounded-full border-2 border-zinc-600 border-t-zinc-300 animate-spin shrink-0" />
        )}
        {query && !loading && (
          <button
            type="button"
            onClick={handleClear}
            aria-label="Hapus pencarian"
            className="text-zinc-500 hover:text-white transition-colors shrink-0"
          >
            <X size={13} />
          </button>
        )}
      </div>

      {/* Dropdown */}
      {open && results && (
        <div className="absolute top-full mt-1.5 left-0 right-0 z-50 bg-zinc-800 border border-zinc-700 rounded-xl shadow-2xl overflow-y-auto max-h-96">
          <ResultDropdown
            data={results}
            activeIndex={activeIndex}
            flatList={flatList}
            onSelect={handleSelect}
          />
        </div>
      )}
    </div>
  );
}
