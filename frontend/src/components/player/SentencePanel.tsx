"use client";

import { useEffect, useState } from "react";
import { X } from "lucide-react";
import { apiPost } from "@/lib/api";
import { usePlayerStore } from "@/store/playerStore";
import { cn } from "@/lib/utils";

interface SentenceAnalysis {
  original: string;
  translation: string;
  grammar_structure: string;
  sentence_pattern: string;
  context_explanation: string;
  usage_variations: string[];
}

interface SentencePanelProps {
  sourceLang: string;
  targetLang: string;
  className?: string;
}

function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded bg-zinc-700", className)} />;
}

export function SentencePanel({ sourceLang, targetLang, className }: SentencePanelProps) {
  const { selectedSentence, closePanel } = usePlayerStore();
  const [analysis, setAnalysis] = useState<SentenceAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!selectedSentence) return;
    setAnalysis(null);
    setError(null);
    setLoading(true);

    apiPost<SentenceAnalysis>("/api/ai/analyze/sentence", {
      sentence: selectedSentence,
      source_lang: sourceLang,
      target_lang: targetLang,
    })
      .then(setAnalysis)
      .catch((err) => setError(err?.message ?? "Gagal mengambil analisis"))
      .finally(() => setLoading(false));
  }, [selectedSentence, sourceLang, targetLang]);

  return (
    <aside
      className={cn(
        "flex flex-col bg-zinc-900 border-l border-zinc-700 overflow-y-auto",
        className,
      )}
    >
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-zinc-700 sticky top-0 bg-zinc-900 z-10">
        <h2 className="text-sm font-semibold text-white">Analisis Kalimat</h2>
        <button onClick={closePanel} className="text-zinc-400 hover:text-white transition-colors" aria-label="Tutup">
          <X size={16} />
        </button>
      </div>

      <div className="flex-1 px-4 py-3 space-y-4">
        {!selectedSentence && (
          <p className="text-zinc-500 text-sm text-center mt-8">
            Klik "Analisis kalimat" pada subtitle.
          </p>
        )}

        {loading && (
          <div className="space-y-3">
            <Skeleton className="h-5 w-full" />
            <Skeleton className="h-5 w-3/4" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-2/3" />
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
            {/* Original */}
            <div>
              <p className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Kalimat Asli</p>
              <p className="text-sm text-white font-medium leading-relaxed">{analysis.original}</p>
            </div>

            {/* Translation */}
            <div>
              <p className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Terjemahan</p>
              <p className="text-sm text-yellow-300">{analysis.translation}</p>
            </div>

            {/* Grammar structure */}
            {analysis.grammar_structure && (
              <div>
                <p className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Struktur Tata Bahasa</p>
                <p className="text-sm text-zinc-300">{analysis.grammar_structure}</p>
              </div>
            )}

            {/* Sentence pattern */}
            {analysis.sentence_pattern && (
              <div>
                <p className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Pola Kalimat</p>
                <p className="text-sm text-zinc-300 font-mono bg-zinc-800 rounded px-2 py-1">
                  {analysis.sentence_pattern}
                </p>
              </div>
            )}

            {/* Context explanation */}
            {analysis.context_explanation && (
              <div>
                <p className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Konteks</p>
                <p className="text-sm text-zinc-300">{analysis.context_explanation}</p>
              </div>
            )}

            {/* Usage variations */}
            {analysis.usage_variations?.length > 0 && (
              <div>
                <p className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Variasi Penggunaan</p>
                <ul className="space-y-1">
                  {analysis.usage_variations.map((v, i) => (
                    <li key={i} className="text-sm text-zinc-300 before:content-['•'] before:mr-1.5 before:text-zinc-600">
                      {v}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>
    </aside>
  );
}
