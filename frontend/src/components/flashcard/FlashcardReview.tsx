"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowLeft, RotateCcw, Volume2 } from "lucide-react";
import { apiPost } from "@/lib/api";
import { cn } from "@/lib/utils";

interface Flashcard {
  id: string;
  deck_id: string;
  vocabulary_id: string | null;
  front: string;
  back: string;
  example: string | null;
  cefr_level?: string;
}

interface ReviewResult {
  flashcard_id: string;
  vocabulary_id: string | null;
  user_answer: string;
  correct_answer: string;
  is_correct: boolean;
  quality: number;
  time_taken_ms: number;
}

interface FlashcardReviewProps {
  cards: Flashcard[];
  deckId: string;
  onComplete: () => void;
  onExit: () => void;
}

const RATINGS = [
  { label: "Lagi", quality: 0, color: "bg-red-600 hover:bg-red-500" },
  { label: "Sulit", quality: 1, color: "bg-orange-500 hover:bg-orange-400" },
  { label: "Baik", quality: 3, color: "bg-blue-600 hover:bg-blue-500" },
  { label: "Mudah", quality: 5, color: "bg-emerald-600 hover:bg-emerald-500" },
] as const;

// ── Completion screen ─────────────────────────────────────────────────────────

function CompletionScreen({
  results,
  onRestart,
  onExit,
}: Readonly<{
  results: ReviewResult[];
  onRestart: () => void;
  onExit: () => void;
}>) {
  const correct = results.filter((r) => r.is_correct).length;
  const accuracy = results.length > 0 ? Math.round((correct / results.length) * 100) : 0;
  const avgTime = results.length > 0
    ? Math.round(results.reduce((sum, r) => sum + r.time_taken_ms, 0) / results.length / 1000)
    : 0;

  return (
    <div className="flex flex-col items-center justify-center h-full gap-8 text-center px-6">
      <div>
        <p className="text-5xl font-bold text-white">{accuracy}%</p>
        <p className="text-zinc-400 mt-1">Akurasi</p>
      </div>
      <div className="flex gap-8 text-center">
        <div>
          <p className="text-2xl font-semibold text-emerald-400">{correct}</p>
          <p className="text-xs text-zinc-500 mt-0.5">Benar</p>
        </div>
        <div>
          <p className="text-2xl font-semibold text-red-400">{results.length - correct}</p>
          <p className="text-xs text-zinc-500 mt-0.5">Salah</p>
        </div>
        <div>
          <p className="text-2xl font-semibold text-zinc-300">{avgTime}s</p>
          <p className="text-xs text-zinc-500 mt-0.5">Rata-rata</p>
        </div>
      </div>
      <div className="flex gap-3">
        <button
          onClick={onRestart}
          className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-zinc-700 hover:bg-zinc-600 text-white text-sm font-medium transition-colors"
        >
          <RotateCcw size={14} />
          Ulangi
        </button>
        <button
          onClick={onExit}
          className="px-5 py-2.5 rounded-xl bg-yellow-500 hover:bg-yellow-400 text-zinc-900 text-sm font-medium transition-colors"
        >
          Selesai
        </button>
      </div>
    </div>
  );
}

// ── Main review component ─────────────────────────────────────────────────────

export function FlashcardReview({ cards, deckId, onComplete, onExit }: FlashcardReviewProps) {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isFlipped, setIsFlipped] = useState(false);
  const [results, setResults] = useState<ReviewResult[]>([]);
  const [done, setDone] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [streak, setStreak] = useState(0);
  const cardStartTime = useRef<number>(Date.now());

  // Create quiz session on mount
  useEffect(() => {
    apiPost<{ id: string }>("/api/flashcards/sessions", {
      deck_id: deckId,
      quiz_type: "flashcard",
      total_questions: cards.length,
    })
      .then((s) => setSessionId(s.id))
      .catch(console.error);
  }, [deckId, cards.length]);

  const currentCard = cards[currentIndex];

  const handleFlip = useCallback(() => {
    setIsFlipped((f) => !f);
  }, []);

  const handleRate = useCallback(
    async (quality: number) => {
      if (!currentCard) return;

      const timeTakenMs = Date.now() - cardStartTime.current;
      const isCorrect = quality >= 3;

      const result: ReviewResult = {
        flashcard_id: currentCard.id,
        vocabulary_id: currentCard.vocabulary_id,
        user_answer: isCorrect ? currentCard.back : "",
        correct_answer: currentCard.back,
        is_correct: isCorrect,
        quality,
        time_taken_ms: timeTakenMs,
      };

      const newResults = [...results, result];
      setResults(newResults);
      setStreak(isCorrect ? streak + 1 : 0);

      const nextIndex = currentIndex + 1;
      if (nextIndex >= cards.length) {
        // Submit session results
        if (sessionId) {
          const totalMs = newResults.reduce((s, r) => s + r.time_taken_ms, 0);
          try {
            await apiPost(`/api/flashcards/sessions/${sessionId}/results`, {
              answers: newResults,
              duration_seconds: Math.round(totalMs / 1000),
            });
          } catch {
            // non-fatal
          }
        }
        setDone(true);
      } else {
        setCurrentIndex(nextIndex);
        setIsFlipped(false);
        cardStartTime.current = Date.now();
      }
    },
    [currentCard, currentIndex, cards.length, results, sessionId, streak],
  );

  const handleSpeak = () => {
    if (!currentCard) return;
    const utt = new SpeechSynthesisUtterance(currentCard.front.split("[")[0].trim());
    window.speechSynthesis.speak(utt);
  };

  const handleRestart = () => {
    setCurrentIndex(0);
    setIsFlipped(false);
    setResults([]);
    setStreak(0);
    setDone(false);
    cardStartTime.current = Date.now();
  };

  if (cards.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full gap-4 text-zinc-400">
        <p>Tidak ada kartu dalam deck ini.</p>
        <button onClick={onExit} className="text-yellow-400 hover:underline text-sm">Kembali</button>
      </div>
    );
  }

  if (done) {
    return (
      <CompletionScreen results={results} onRestart={handleRestart} onExit={() => { onComplete(); onExit(); }} />
    );
  }

  const progressPercent = cards.length > 0 ? (currentIndex / cards.length) * 100 : 0;
  const correctSoFar = results.filter((r) => r.is_correct).length;
  const accuracySoFar = results.length > 0 ? Math.round((correctSoFar / results.length) * 100) : 0;

  return (
    <div className="flex flex-col h-full bg-zinc-950 text-white">
      {/* Top bar */}
      <div className="flex items-center gap-4 px-4 py-3 border-b border-zinc-800">
        <button onClick={onExit} className="text-zinc-400 hover:text-white transition-colors" aria-label="Keluar">
          <ArrowLeft size={18} />
        </button>
        <div className="flex-1 h-1.5 bg-zinc-800 rounded-full overflow-hidden">
          <div
            className="h-full bg-yellow-500 transition-all duration-300"
            style={{ width: `${progressPercent}%` }}
          />
        </div>
        <span className="text-xs text-zinc-400 tabular-nums min-w-[60px] text-right">
          {currentIndex + 1} / {cards.length}
        </span>
        {results.length > 0 && (
          <span className="text-xs text-zinc-500">
            {accuracySoFar}% benar
          </span>
        )}
        {streak >= 3 && (
          <span className="text-xs text-yellow-400 font-semibold">{streak}× streak</span>
        )}
      </div>

      {/* Card area */}
      <div className="flex-1 flex flex-col items-center justify-center px-6 py-8">
        {/* 3D flip card */}
        <div
          className="w-full max-w-lg cursor-pointer select-none"
          style={{ perspective: "1200px" }}
          onClick={handleFlip}
        >
          <div
            style={{
              transformStyle: "preserve-3d",
              transform: isFlipped ? "rotateY(180deg)" : "rotateY(0deg)",
              transition: "transform 0.45s cubic-bezier(0.4,0,0.2,1)",
              position: "relative",
              minHeight: "260px",
            }}
          >
            {/* Front */}
            <div
              className="absolute inset-0 flex flex-col items-center justify-center rounded-2xl bg-zinc-800 border border-zinc-700 p-8"
              style={{ backfaceVisibility: "hidden" }}
            >
              <p className="text-3xl font-bold text-white text-center leading-snug">
                {currentCard.front.split("[")[0].trim()}
              </p>
              {currentCard.front.includes("[") && (
                <p className="text-lg text-zinc-400 mt-2">
                  {currentCard.front.match(/\[(.+?)\]/)?.[1]}
                </p>
              )}
              <button
                onClick={(e) => { e.stopPropagation(); handleSpeak(); }}
                className="mt-4 text-zinc-500 hover:text-yellow-400 transition-colors"
                aria-label="Ucapkan"
              >
                <Volume2 size={18} />
              </button>
              <p className="absolute bottom-4 text-xs text-zinc-600">Klik untuk balik</p>
            </div>

            {/* Back */}
            <div
              className="absolute inset-0 flex flex-col items-center justify-center rounded-2xl bg-zinc-800 border border-yellow-500/30 p-8 gap-3"
              style={{ backfaceVisibility: "hidden", transform: "rotateY(180deg)" }}
            >
              {currentCard.cefr_level && (
                <span className="px-2 py-0.5 rounded-full bg-yellow-500/20 text-yellow-300 text-xs font-semibold self-start">
                  {currentCard.cefr_level}
                </span>
              )}
              <p className="text-xl font-semibold text-white text-center leading-snug">
                {currentCard.back.split("\n\nEx:")[0]}
              </p>
              {currentCard.example && (
                <p className="text-sm text-zinc-400 text-center italic border-t border-zinc-700 pt-3 w-full">
                  {currentCard.example}
                </p>
              )}
            </div>
          </div>
        </div>

        {/* Rating buttons — only visible after flip */}
        <div
          className={cn(
            "flex gap-3 mt-8 transition-all duration-300",
            isFlipped ? "opacity-100 translate-y-0" : "opacity-0 translate-y-4 pointer-events-none",
          )}
        >
          {RATINGS.map(({ label, quality, color }) => (
            <button
              key={quality}
              onClick={() => handleRate(quality)}
              className={cn(
                "px-5 py-2.5 rounded-xl text-white text-sm font-medium transition-colors",
                color,
              )}
            >
              {label}
            </button>
          ))}
        </div>

        {!isFlipped && (
          <p className="mt-6 text-xs text-zinc-600">Klik kartu untuk melihat jawaban</p>
        )}
      </div>
    </div>
  );
}
