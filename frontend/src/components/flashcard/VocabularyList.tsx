"use client";

import { useEffect, useRef, useState } from "react";
import { ChevronDown, ChevronUp, BookmarkPlus, Search } from "lucide-react";
import { apiGet, apiPost } from "@/lib/api";
import { cn, debounce } from "@/lib/utils";

interface WordDetail {
  id: string;
  word: string;
  language_code: string;
  reading: string | null;
  pronunciation_ipa: string | null;
  word_class: string | null;
  definition: string | null;
  examples: string[] | null;
  synonyms: string[] | null;
  antonyms: string[] | null;
  cefr_level: string | null;
  grammar_notes: string | null;
}

interface VocabItem {
  id: string;
  word_id: string;
  status: "new" | "learning" | "reviewing" | "mastered";
  saved_at: string;
  last_reviewed_at: string | null;
  review_count: number;
  ease_factor: number;
  interval_days: number;
  next_review_at: string | null;
  word: WordDetail;
}

interface VocabListResponse {
  items: VocabItem[];
  total: number;
  page: number;
  per_page: number;
}

interface Deck {
  id: string;
  name: string;
}

const STATUS_OPTIONS = ["", "new", "learning", "reviewing", "mastered"] as const;
const STATUS_LABELS: Record<string, string> = {
  "": "Semua",
  new: "Baru",
  learning: "Belajar",
  reviewing: "Review",
  mastered: "Mahir",
};
const STATUS_COLORS: Record<string, string> = {
  new: "bg-zinc-600/50 text-zinc-300",
  learning: "bg-blue-500/20 text-blue-300",
  reviewing: "bg-yellow-500/20 text-yellow-300",
  mastered: "bg-emerald-500/20 text-emerald-300",
};

function masteryPercent(item: VocabItem): number {
  if (item.status === "mastered") return 100;
  return Math.min(95, Math.round((item.interval_days / 21) * 100));
}

// ── Add to deck modal ─────────────────────────────────────────────────────────

function AddToDeckModal({
  vocabularyId,
  decks,
  onClose,
}: Readonly<{ vocabularyId: string; decks: Deck[]; onClose: () => void }>) {
  const [adding, setAdding] = useState<string | null>(null);
  const [done, setDone] = useState<Set<string>>(new Set());

  const handleAdd = async (deckId: string) => {
    setAdding(deckId);
    try {
      await apiPost(`/api/flashcards/decks/${deckId}/cards`, { vocabulary_id: vocabularyId });
      setDone((s) => new Set([...s, deckId]));
    } finally {
      setAdding(null);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-zinc-800 border border-zinc-700 rounded-2xl p-5 w-full max-w-xs shadow-2xl">
        <h3 className="text-sm font-semibold text-white mb-3">Tambah ke Deck</h3>
        {decks.length === 0 ? (
          <p className="text-sm text-zinc-500">Belum ada deck.</p>
        ) : (
          <ul className="space-y-2">
            {decks.map((deck) => (
              <li key={deck.id}>
                <button
                  onClick={() => handleAdd(deck.id)}
                  disabled={!!adding || done.has(deck.id)}
                  className={cn(
                    "w-full text-left px-3 py-2 rounded-lg text-sm transition-colors",
                    done.has(deck.id)
                      ? "bg-emerald-700/30 text-emerald-300 cursor-default"
                      : "bg-zinc-700 hover:bg-zinc-600 text-white",
                  )}
                >
                  {done.has(deck.id) ? `✓ ${deck.name}` : deck.name}
                </button>
              </li>
            ))}
          </ul>
        )}
        <button
          onClick={onClose}
          className="mt-4 w-full py-1.5 rounded-lg text-xs text-zinc-500 hover:text-white transition-colors"
        >
          Tutup
        </button>
      </div>
    </div>
  );
}

// ── Vocabulary item row ───────────────────────────────────────────────────────

function VocabRow({
  item,
  decks,
  expanded,
  onToggle,
}: Readonly<{
  item: VocabItem;
  decks: Deck[];
  expanded: boolean;
  onToggle: () => void;
}>) {
  const [addToDeckId, setAddToDeckId] = useState<string | null>(null);
  const pct = masteryPercent(item);
  let barColor = "bg-blue-500";
  if (pct >= 100) barColor = "bg-emerald-500";
  else if (pct >= 50) barColor = "bg-yellow-500";

  return (
    <div className="border border-zinc-700 rounded-xl overflow-hidden">
      {/* Row header */}
      <button
        type="button"
        onClick={onToggle}
        className="w-full flex items-center gap-3 px-4 py-3 bg-zinc-800 hover:bg-zinc-750 cursor-pointer select-none text-left"
      >
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-base font-semibold text-white">{item.word.word}</span>
            {item.word.reading && (
              <span className="text-sm text-zinc-400">[{item.word.reading}]</span>
            )}
            {item.word.cefr_level && (
              <span className="px-1.5 py-0.5 rounded text-xs font-semibold bg-yellow-500/20 text-yellow-300">
                {item.word.cefr_level}
              </span>
            )}
            <span className={cn("px-2 py-0.5 rounded-full text-xs font-medium", STATUS_COLORS[item.status])}>
              {STATUS_LABELS[item.status]}
            </span>
          </div>
          {/* Mastery progress bar */}
          <div className="mt-1.5 h-1 w-48 max-w-full bg-zinc-700 rounded-full overflow-hidden">
            <div
              className={cn("h-full rounded-full transition-all duration-500", barColor)}
              style={{ width: `${pct}%` }}
            />
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs text-zinc-500">{item.review_count}×</span>
          {expanded ? <ChevronUp size={15} className="text-zinc-500" /> : <ChevronDown size={15} className="text-zinc-500" />}
        </div>
      </button>

      {/* Expanded details */}
      {expanded && (
        <div className="px-4 py-4 bg-zinc-850 border-t border-zinc-700 space-y-3">
          {item.word.definition && (
            <div>
              <p className="text-xs text-zinc-500 uppercase tracking-wide mb-0.5">Definisi</p>
              <p className="text-sm text-zinc-200">{item.word.definition}</p>
            </div>
          )}
          {item.word.examples && item.word.examples.length > 0 && (
            <div>
              <p className="text-xs text-zinc-500 uppercase tracking-wide mb-0.5">Contoh</p>
              <ul className="space-y-0.5">
                {item.word.examples.slice(0, 3).map((ex) => (
                  <li key={ex} className="text-sm text-zinc-300">• {ex}</li>
                ))}
              </ul>
            </div>
          )}
          {item.word.grammar_notes && (
            <div>
              <p className="text-xs text-zinc-500 uppercase tracking-wide mb-0.5">Catatan</p>
              <p className="text-sm text-zinc-300">{item.word.grammar_notes}</p>
            </div>
          )}
          <div className="flex items-center gap-2 text-xs text-zinc-500 pt-1">
            <span>Interval: {item.interval_days} hari</span>
            {item.next_review_at && (
              <span>· Review berikutnya: {new Date(item.next_review_at).toLocaleDateString("id-ID")}</span>
            )}
          </div>

          {/* Add to deck button */}
          <button
            onClick={(e) => { e.stopPropagation(); setAddToDeckId(item.id); }}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-zinc-700 hover:bg-zinc-600 text-zinc-300 text-xs transition-colors"
          >
            <BookmarkPlus size={12} />
            Tambah ke Deck
          </button>
        </div>
      )}

      {addToDeckId && (
        <AddToDeckModal
          vocabularyId={item.id}
          decks={decks}
          onClose={() => setAddToDeckId(null)}
        />
      )}
    </div>
  );
}

// ── List body (extracted to avoid nested ternary) ────────────────────────────

const SKELETON_KEYS = ["vl1", "vl2", "vl3", "vl4", "vl5"] as const;

function VocabListBody({
  loading,
  items,
  decks,
  expandedId,
  onToggle,
}: Readonly<{
  loading: boolean;
  items: VocabItem[];
  decks: Deck[];
  expandedId: string | null;
  onToggle: (id: string) => void;
}>) {
  if (loading) {
    return (
      <div className="space-y-3">
        {SKELETON_KEYS.map((k) => (
          <div key={k} className="animate-pulse h-16 rounded-xl bg-zinc-800" />
        ))}
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16 gap-2 text-zinc-500">
        <p>Tidak ada kata yang ditemukan.</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {items.map((item) => (
        <VocabRow
          key={item.id}
          item={item}
          decks={decks}
          expanded={expandedId === item.id}
          onToggle={() => onToggle(item.id)}
        />
      ))}
    </div>
  );
}

// ── Main component ────────────────────────────────────────────────────────────

export function VocabularyList() {
  const [items, setItems] = useState<VocabItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [langFilter, setLangFilter] = useState<string>("");
  const [search, setSearch] = useState<string>("");
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [decks, setDecks] = useState<Deck[]>([]);
  const PER_PAGE = 20;

  const debouncedSearch = useRef(
    debounce((v: string) => { setSearch(v); setPage(1); }, 350),
  ).current;

  const fetchVocabulary = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({ page: String(page), per_page: String(PER_PAGE) });
      if (statusFilter) params.set("status", statusFilter);
      if (langFilter) params.set("language", langFilter);
      const data = await apiGet<VocabListResponse>(`/api/vocabulary?${params}`);
      setItems(data.items);
      setTotal(data.total);
    } catch {
      // silent
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchVocabulary();
  }, [page, statusFilter, langFilter]);

  useEffect(() => {
    apiGet<Deck[]>("/api/flashcards/decks").then(setDecks).catch(() => {});
  }, []);

  // Client-side search filter (on already-fetched page)
  const displayed = search.trim()
    ? items.filter((v) =>
        v.word.word.toLowerCase().includes(search.toLowerCase()) ||
        (v.word.definition ?? "").toLowerCase().includes(search.toLowerCase()),
      )
    : items;

  const totalPages = Math.ceil(total / PER_PAGE);

  return (
    <div className="flex flex-col gap-4 p-6">
      {/* Filter bar */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-500" />
          <input
            placeholder="Cari kata…"
            onChange={(e) => debouncedSearch(e.target.value)}
            className="w-full bg-zinc-800 border border-zinc-700 text-white placeholder-zinc-500 rounded-lg pl-8 pr-3 py-2 text-sm outline-none focus:border-yellow-500"
          />
        </div>

        <select
          value={statusFilter}
          onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}
          className="bg-zinc-800 border border-zinc-700 text-white rounded-lg px-3 py-2 text-sm outline-none focus:border-yellow-500"
        >
          {STATUS_OPTIONS.map((s) => (
            <option key={s} value={s}>{STATUS_LABELS[s]}</option>
          ))}
        </select>

        <select
          value={langFilter}
          onChange={(e) => { setLangFilter(e.target.value); setPage(1); }}
          className="bg-zinc-800 border border-zinc-700 text-white rounded-lg px-3 py-2 text-sm outline-none focus:border-yellow-500"
        >
          <option value="">Semua Bahasa</option>
          <option value="en">English</option>
          <option value="ja">日本語</option>
          <option value="ko">한국어</option>
          <option value="zh">中文</option>
          <option value="de">Deutsch</option>
          <option value="fr">Français</option>
          <option value="ar">العربية</option>
        </select>

        <span className="text-sm text-zinc-500">{total} kata</span>
      </div>

      {/* List */}
      <VocabListBody
        loading={loading}
        items={displayed}
        decks={decks}
        expandedId={expandedId}
        onToggle={(id) => setExpandedId((prev) => (prev === id ? null : id))}
      />

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2 pt-2">
          <button
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
            className="px-3 py-1.5 rounded-lg bg-zinc-800 text-zinc-300 text-sm disabled:opacity-40 hover:bg-zinc-700 transition-colors"
          >
            ‹
          </button>
          <span className="text-sm text-zinc-400">
            {page} / {totalPages}
          </span>
          <button
            disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}
            className="px-3 py-1.5 rounded-lg bg-zinc-800 text-zinc-300 text-sm disabled:opacity-40 hover:bg-zinc-700 transition-colors"
          >
            ›
          </button>
        </div>
      )}
    </div>
  );
}
