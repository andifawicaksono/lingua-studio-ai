"use client";

import { useEffect, useState } from "react";
import { BookOpen, Plus, Trash2, GraduationCap, BookmarkPlus } from "lucide-react";
import { apiDelete, apiGet, apiPost } from "@/lib/api";
import { cn } from "@/lib/utils";

interface Deck {
  id: string;
  name: string;
  description: string | null;
  language_code: string;
  card_count: number;
  due_count: number;
  created_at: string;
}

interface Flashcard {
  id: string;
  deck_id: string;
  vocabulary_id: string | null;
  front: string;
  back: string;
  example: string | null;
}

interface DeckManagerProps {
  onStudy: (deck: Deck, cards: Flashcard[]) => void;
}

// ── Create deck modal ─────────────────────────────────────────────────────────

function CreateDeckModal({
  onClose,
  onCreated,
}: Readonly<{ onClose: () => void; onCreated: (deck: Deck) => void }>) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [language, setLanguage] = useState("en");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    if (!name.trim()) return;
    setLoading(true);
    try {
      const deck = await apiPost<Deck>("/api/flashcards/decks", {
        name: name.trim(),
        description: description.trim() || null,
        language_code: language,
      });
      onCreated(deck);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-zinc-800 border border-zinc-700 rounded-2xl p-6 w-full max-w-md shadow-2xl">
        <h2 className="text-lg font-semibold text-white mb-4">Buat Deck Baru</h2>
        <div className="space-y-3">
          <input
            autoFocus
            placeholder="Nama deck *"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full bg-zinc-700 border border-zinc-600 text-white placeholder-zinc-500 rounded-lg px-3 py-2 text-sm outline-none focus:border-yellow-500"
          />
          <input
            placeholder="Deskripsi (opsional)"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full bg-zinc-700 border border-zinc-600 text-white placeholder-zinc-500 rounded-lg px-3 py-2 text-sm outline-none focus:border-yellow-500"
          />
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="w-full bg-zinc-700 border border-zinc-600 text-white rounded-lg px-3 py-2 text-sm outline-none focus:border-yellow-500"
          >
            <option value="en">English</option>
            <option value="ja">日本語</option>
            <option value="ko">한국어</option>
            <option value="zh">中文</option>
            <option value="de">Deutsch</option>
            <option value="fr">Français</option>
            <option value="ar">العربية</option>
          </select>
        </div>
        <div className="flex justify-end gap-2 mt-5">
          <button onClick={onClose} className="px-4 py-1.5 text-sm text-zinc-400 hover:text-white transition-colors">
            Batal
          </button>
          <button
            disabled={!name.trim() || loading}
            onClick={handleSubmit}
            className="px-4 py-1.5 rounded-lg bg-yellow-500 hover:bg-yellow-400 text-zinc-900 text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {loading ? "Membuat…" : "Buat"}
          </button>
        </div>
      </div>
    </div>
  );
}

// ── Deck card ─────────────────────────────────────────────────────────────────

function DeckCard({
  deck,
  onStudy,
  onDelete,
}: Readonly<{
  deck: Deck;
  onStudy: () => void;
  onDelete: () => void;
}>) {
  return (
    <div className="flex flex-col gap-3 rounded-xl border border-zinc-700 bg-zinc-800 p-5 hover:border-zinc-500 transition-colors">
      <div className="flex items-start justify-between gap-2">
        <div className="flex-1 min-w-0">
          <p className="font-semibold text-white truncate">{deck.name}</p>
          {deck.description && (
            <p className="text-sm text-zinc-400 mt-0.5 line-clamp-2">{deck.description}</p>
          )}
        </div>
        <span className="px-2 py-0.5 rounded-full bg-zinc-700 text-zinc-300 text-xs shrink-0">
          {deck.language_code.toUpperCase()}
        </span>
      </div>

      <div className="flex items-center gap-4 text-sm">
        <span className="flex items-center gap-1.5 text-zinc-400">
          <BookOpen size={13} />
          {deck.card_count} kartu
        </span>
        {deck.due_count > 0 && (
          <span className="px-2 py-0.5 rounded-full bg-yellow-500/15 text-yellow-300 text-xs font-medium">
            {deck.due_count} perlu review
          </span>
        )}
      </div>

      <div className="flex gap-2 mt-1">
        <button
          onClick={onStudy}
          disabled={deck.card_count === 0}
          className={cn(
            "flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-sm font-medium transition-colors",
            deck.card_count === 0
              ? "bg-zinc-700 text-zinc-500 cursor-not-allowed"
              : "bg-yellow-500 hover:bg-yellow-400 text-zinc-900",
          )}
        >
          <GraduationCap size={14} />
          Mulai Belajar
        </button>
        <button
          onClick={onDelete}
          className="p-2 rounded-lg text-zinc-500 hover:text-red-400 hover:bg-red-500/10 transition-colors"
          aria-label="Hapus deck"
        >
          <Trash2 size={15} />
        </button>
      </div>
    </div>
  );
}

// ── Main component ────────────────────────────────────────────────────────────

export function DeckManager({ onStudy }: Readonly<DeckManagerProps>) {
  const [decks, setDecks] = useState<Deck[]>([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);

  const fetchDecks = async () => {
    try {
      const data = await apiGet<Deck[]>("/api/flashcards/decks");
      setDecks(data);
    } catch {
      // silent
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDecks();
  }, []);

  const handleCreated = (deck: Deck) => {
    setDecks((prev) => [{ ...deck, due_count: 0 }, ...prev]);
    setShowModal(false);
  };

  const handleStudy = async (deck: Deck) => {
    try {
      const cards = await apiGet<Flashcard[]>(
        `/api/flashcards/decks/${deck.id}/cards?shuffled=true`,
      );
      onStudy(deck, cards);
    } catch {
      // silent
    }
  };

  const handleDelete = async (deck: Deck) => {
    if (!confirm(`Hapus deck "${deck.name}"?`)) return;
    await apiDelete(`/api/flashcards/decks/${deck.id}`);
    setDecks((prev) => prev.filter((d) => d.id !== deck.id));
  };

  return (
    <div className="flex flex-col gap-4 p-6">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-white">Deck Saya</h2>
        <button
          onClick={() => setShowModal(true)}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-yellow-500 hover:bg-yellow-400 text-zinc-900 text-sm font-medium transition-colors"
        >
          <Plus size={14} />
          Deck Baru
        </button>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {["dk1", "dk2", "dk3"].map((k) => (
            <div key={k} className="animate-pulse rounded-xl bg-zinc-800 h-40" />
          ))}
        </div>
      ) : decks.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16 gap-3 text-zinc-500">
          <BookmarkPlus size={36} />
          <p>Belum ada deck. Buat deck pertama Anda!</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {decks.map((deck) => (
            <DeckCard
              key={deck.id}
              deck={deck}
              onStudy={() => handleStudy(deck)}
              onDelete={() => handleDelete(deck)}
            />
          ))}
        </div>
      )}

      {showModal && (
        <CreateDeckModal onClose={() => setShowModal(false)} onCreated={handleCreated} />
      )}
    </div>
  );
}
