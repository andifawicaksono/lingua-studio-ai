"use client";

import { useEffect, useState } from "react";
import { X, Volume2, BookmarkPlus } from "lucide-react";
import { apiPost } from "@/lib/api";
import { usePlayerStore } from "@/store/playerStore";
import { cn } from "@/lib/utils";

interface WordAnalysis {
  word: string;
  reading: string;
  pronunciation_ipa: string;
  word_class: string;
  definition: string;
  examples: string[];
  synonyms: string[];
  antonyms: string[];
  cefr_level: string;
  grammar_notes: string;
  usage_context: string;
}

interface DictionaryPanelProps {
  sourceLang: string;
  targetLang: string;
  className?: string;
}

function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded bg-zinc-700", className)} />;
}

export function DictionaryPanel({ sourceLang, targetLang, className }: DictionaryPanelProps) {
  const { selectedWord, selectedSentence, closePanel } = usePlayerStore();
  const [analysis, setAnalysis] = useState<WordAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (!selectedWord) return;
    setAnalysis(null);
    setError(null);
    setSaved(false);
    setLoading(true);

    apiPost<WordAnalysis>("/api/ai/analyze/word", {
      word: selectedWord,
      context: selectedSentence ?? "",
      source_lang: sourceLang,
      target_lang: targetLang,
    })
      .then(setAnalysis)
      .catch((err) => setError(err?.message ?? "Gagal mengambil analisis"))
      .finally(() => setLoading(false));
  }, [selectedWord, selectedSentence, sourceLang, targetLang]);

  const speak = () => {
    if (!selectedWord) return;
    const utt = new SpeechSynthesisUtterance(selectedWord);
    utt.lang = sourceLang;
    window.speechSynthesis.speak(utt);
  };

  const saveVocabulary = async () => {
    if (!analysis) return;
    try {
      await apiPost("/api/dictionary/save", { word: analysis.word, language_code: sourceLang });
      setSaved(true);
    } catch {
      // non-fatal
    }
  };

  return (
    <aside
      className={cn(
        "flex flex-col bg-zinc-900 border-l border-zinc-700 overflow-y-auto",
        className,
      )}
    >
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-zinc-700 sticky top-0 bg-zinc-900 z-10">
        <h2 className="text-sm font-semibold text-white">Kamus</h2>
        <button onClick={closePanel} className="text-zinc-400 hover:text-white transition-colors" aria-label="Tutup">
          <X size={16} />
        </button>
      </div>

      <div className="flex-1 px-4 py-3 space-y-4">
        {!selectedWord && (
          <p className="text-zinc-500 text-sm text-center mt-8">
            Klik kata pada subtitle untuk analisis.
          </p>
        )}

        {loading && (
          <div className="space-y-3">
            <Skeleton className="h-7 w-1/2" />
            <Skeleton className="h-4 w-1/3" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-3/4" />
          </div>
        )}

        {error && (
          <p className="text-sm text-zinc-400">
            {error.includes("503") || error.includes("configured")
              ? "Konfigurasi AI provider di Settings untuk analisis mendalam."
              : error}
          </p>
        )}

        {analysis && !loading && (
          <div className="space-y-4">
            {/* Word + pronunciation */}
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="text-2xl font-bold text-white">{analysis.word}</p>
                {analysis.reading && (
                  <p className="text-sm text-zinc-400">{analysis.reading}</p>
                )}
                {analysis.pronunciation_ipa && (
                  <p className="text-xs text-zinc-500 font-mono">/{analysis.pronunciation_ipa}/</p>
                )}
              </div>
              <button
                onClick={speak}
                className="mt-1 text-zinc-400 hover:text-yellow-400 transition-colors"
                aria-label="Ucapkan"
              >
                <Volume2 size={18} />
              </button>
            </div>

            {/* Badges */}
            <div className="flex flex-wrap gap-1.5">
              {analysis.word_class && (
                <span className="px-2 py-0.5 rounded-full bg-zinc-700 text-zinc-300 text-xs">
                  {analysis.word_class}
                </span>
              )}
              {analysis.cefr_level && (
                <span className="px-2 py-0.5 rounded-full bg-yellow-500/20 text-yellow-300 text-xs font-semibold">
                  {analysis.cefr_level}
                </span>
              )}
            </div>

            {/* Definition */}
            <div>
              <p className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Definisi</p>
              <p className="text-sm text-zinc-200">{analysis.definition}</p>
            </div>

            {/* Examples */}
            {analysis.examples.length > 0 && (
              <div>
                <p className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Contoh</p>
                <ul className="space-y-1">
                  {analysis.examples.map((ex, i) => (
                    <li key={i} className="text-sm text-zinc-300 before:content-['•'] before:mr-1.5 before:text-zinc-600">
                      {ex}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Synonyms / antonyms */}
            {analysis.synonyms.length > 0 && (
              <div>
                <p className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Sinonim</p>
                <p className="text-sm text-zinc-300">{analysis.synonyms.join(", ")}</p>
              </div>
            )}
            {analysis.antonyms.length > 0 && (
              <div>
                <p className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Antonim</p>
                <p className="text-sm text-zinc-300">{analysis.antonyms.join(", ")}</p>
              </div>
            )}

            {/* Grammar notes */}
            {analysis.grammar_notes && (
              <div>
                <p className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Catatan Tata Bahasa</p>
                <p className="text-sm text-zinc-300">{analysis.grammar_notes}</p>
              </div>
            )}

            {/* Save button */}
            <button
              onClick={saveVocabulary}
              disabled={saved}
              className={cn(
                "w-full flex items-center justify-center gap-2 py-2 rounded-lg text-sm font-medium transition-colors",
                saved
                  ? "bg-emerald-700/40 text-emerald-300 cursor-default"
                  : "bg-yellow-500 text-zinc-900 hover:bg-yellow-400",
              )}
            >
              <BookmarkPlus size={15} />
              {saved ? "Tersimpan" : "Simpan ke Kosakata"}
            </button>
          </div>
        )}
      </div>
    </aside>
  );
}
