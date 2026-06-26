"use client";

import { useEffect, useState } from "react";
import { BookOpen, Layers, Mic, PenLine } from "lucide-react";
import { apiGet, apiPost } from "@/lib/api";
import { cn } from "@/lib/utils";
import { QuizScreen } from "@/components/quiz/QuizScreen";
import { QuizResult } from "@/components/quiz/QuizResult";
import type { Question, AnswerRecord } from "@/components/quiz/QuizScreen";

// ── Types ─────────────────────────────────────────────────────────────────────

type QuizType = "multiple_choice" | "fill_blank" | "listening";
type PagePhase = "setup" | "loading" | "active" | "complete";

interface Deck {
  id: string;
  name: string;
  language_code: string;
  card_count: number;
  due_count: number;
}

interface CompleteResult {
  session_id: string;
  correct_answers: number;
  total_questions: number;
  score_percent: number;
  duration_seconds: number | null;
}

// ── Constants ─────────────────────────────────────────────────────────────────

const QUIZ_TYPES: { value: QuizType; label: string; icon: React.ReactNode; desc: string }[] = [
  {
    value: "multiple_choice",
    label: "Pilihan Ganda",
    icon: <Layers size={16} />,
    desc: "Pilih arti yang benar dari 4 opsi",
  },
  {
    value: "fill_blank",
    label: "Isi Kosong",
    icon: <PenLine size={16} />,
    desc: "Ketik kata yang hilang dalam kalimat",
  },
  {
    value: "listening",
    label: "Mendengarkan",
    icon: <Mic size={16} />,
    desc: "Dengarkan audio lalu pilih kata yang tepat",
  },
];

const COUNT_OPTIONS = [5, 10, 15, 20] as const;
const DECK_SK_KEYS = ["dsk1", "dsk2", "dsk3"] as const;

// ── Deck list (extracted to avoid nested ternary) ────────────────────────────

function DeckContent({
  loadError,
  decks,
  selectedDeck,
  onSelect,
}: Readonly<{
  loadError: string | null;
  decks: Deck[] | null;
  selectedDeck: string;
  onSelect: (id: string) => void;
}>) {
  if (loadError) {
    return <p className="text-sm text-red-400">{loadError}</p>;
  }
  if (decks === null) {
    return (
      <div className="space-y-2">
        {DECK_SK_KEYS.map((k) => (
          <div key={k} className="animate-pulse h-12 rounded-xl bg-zinc-800" />
        ))}
      </div>
    );
  }
  if (decks.length === 0) {
    return (
      <div className="rounded-xl border border-zinc-700 p-4 text-center text-sm text-zinc-500">
        Belum ada deck. Buat deck di halaman Flashcard terlebih dahulu.
      </div>
    );
  }
  return (
    <div className="space-y-2">
      {decks.map((deck) => (
        <button
          key={deck.id}
          type="button"
          onClick={() => onSelect(deck.id)}
          className={cn(
            "w-full text-left px-4 py-3 rounded-xl border transition-all duration-150",
            selectedDeck === deck.id
              ? "border-yellow-500 bg-yellow-500/10"
              : "border-zinc-700 bg-zinc-800 hover:border-zinc-500",
          )}
        >
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-white">{deck.name}</p>
              <p className="text-xs text-zinc-500 mt-0.5">
                {deck.card_count} kartu
                {deck.due_count > 0 && (
                  <span className="ml-2 text-yellow-400">{deck.due_count} perlu review</span>
                )}
              </p>
            </div>
            <span className="text-xs bg-zinc-700 text-zinc-400 px-2 py-0.5 rounded-full">
              {deck.language_code.toUpperCase()}
            </span>
          </div>
        </button>
      ))}
    </div>
  );
}

// ── Setup screen ──────────────────────────────────────────────────────────────

function SetupScreen({
  onStart,
}: Readonly<{ onStart: (deckId: string, quizType: QuizType, count: number) => void }>) {
  const [decks, setDecks] = useState<Deck[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [selectedDeck, setSelectedDeck] = useState<string>("");
  const [quizType, setQuizType] = useState<QuizType>("multiple_choice");
  const [count, setCount] = useState<number>(10);

  useEffect(() => {
    apiGet<Deck[]>("/api/flashcards/decks")
      .then((data) => {
        setDecks(data);
        if (data.length > 0) setSelectedDeck(data[0].id);
      })
      .catch(() => setLoadError("Gagal memuat daftar deck."));
  }, []);

  const currentDeck = decks?.find((d) => d.id === selectedDeck);
  const canStart = !!selectedDeck && (currentDeck?.card_count ?? 0) > 0;

  return (
    <main className="flex flex-col h-full bg-zinc-950 text-white">
      <div className="px-6 pt-6 pb-0 border-b border-zinc-800">
        <h1 className="text-xl font-bold mb-1">Quiz</h1>
        <p className="text-sm text-zinc-400 mb-4">Uji kemampuan kosakatamu</p>
      </div>

      <div className="flex-1 overflow-y-auto px-6 py-6 max-w-lg mx-auto w-full space-y-6">
        {/* Deck selector */}
        <div>
          <p className="block text-xs text-zinc-500 uppercase tracking-wide mb-2">Pilih Deck</p>
          <DeckContent
            loadError={loadError}
            decks={decks}
            selectedDeck={selectedDeck}
            onSelect={setSelectedDeck}
          />
        </div>

        {/* Quiz type selector */}
        <div>
          <p className="text-xs text-zinc-500 uppercase tracking-wide mb-2">Jenis Quiz</p>
          <div className="grid grid-cols-1 gap-2">
            {QUIZ_TYPES.map(({ value, label, icon, desc }) => (
              <button
                key={value}
                type="button"
                onClick={() => setQuizType(value)}
                className={cn(
                  "flex items-center gap-3 px-4 py-3 rounded-xl border transition-all duration-150 text-left",
                  quizType === value
                    ? "border-yellow-500 bg-yellow-500/10"
                    : "border-zinc-700 bg-zinc-800 hover:border-zinc-500",
                )}
              >
                <span className={quizType === value ? "text-yellow-400" : "text-zinc-500"}>
                  {icon}
                </span>
                <div>
                  <p className="text-sm font-medium text-white">{label}</p>
                  <p className="text-xs text-zinc-500">{desc}</p>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Question count */}
        <div>
          <p className="text-xs text-zinc-500 uppercase tracking-wide mb-2">Jumlah Soal</p>
          <div className="flex gap-2">
            {COUNT_OPTIONS.map((n) => (
              <button
                key={n}
                type="button"
                onClick={() => setCount(n)}
                className={cn(
                  "flex-1 py-2 rounded-xl border text-sm font-medium transition-all duration-150",
                  count === n
                    ? "border-yellow-500 bg-yellow-500/10 text-yellow-400"
                    : "border-zinc-700 bg-zinc-800 text-zinc-400 hover:border-zinc-500",
                )}
              >
                {n}
              </button>
            ))}
          </div>
          {currentDeck && count > currentDeck.card_count && (
            <p className="text-xs text-zinc-500 mt-1.5">
              Deck hanya memiliki {currentDeck.card_count} kartu — quiz akan menggunakan semua kartu.
            </p>
          )}
        </div>

        {/* Start button */}
        <button
          type="button"
          disabled={!canStart}
          onClick={() => onStart(selectedDeck, quizType, count)}
          className={cn(
            "w-full py-3.5 rounded-xl text-sm font-semibold flex items-center justify-center gap-2 transition-colors",
            canStart
              ? "bg-yellow-500 hover:bg-yellow-400 text-zinc-900"
              : "bg-zinc-800 text-zinc-600 cursor-not-allowed",
          )}
        >
          <BookOpen size={16} />
          Mulai Quiz
        </button>
      </div>
    </main>
  );
}

// ── Main page ──────────────────────────────────────────────────────────────────

export default function QuizPage() {
  const [phase, setPhase] = useState<PagePhase>("setup");
  const [sessionId, setSessionId] = useState<string>("");
  const [questions, setQuestions] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<AnswerRecord[]>([]);
  const [result, setResult] = useState<CompleteResult | null>(null);
  const [startParams, setStartParams] = useState<{
    deckId: string;
    quizType: QuizType;
    count: number;
  } | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleStart = async (deckId: string, quizType: QuizType, count: number) => {
    setStartParams({ deckId, quizType, count });
    setPhase("loading");
    setErrorMsg(null);
    try {
      const data = await apiPost<{ session_id: string; questions: Question[] }>(
        "/api/quiz/generate",
        { deck_id: deckId, quiz_type: quizType, count },
      );
      setSessionId(data.session_id);
      setQuestions(data.questions);
      setPhase("active");
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Gagal membuat quiz.");
      setPhase("setup");
    }
  };

  const handleComplete = async (completedAnswers: AnswerRecord[], totalMs: number) => {
    setAnswers(completedAnswers);
    try {
      const data = await apiPost<CompleteResult>(
        `/api/quiz/sessions/${sessionId}/complete`,
        {
          answers: completedAnswers,
          duration_seconds: Math.round(totalMs / 1000),
        },
      );
      setResult(data);
    } catch {
      setResult({
        session_id: sessionId,
        correct_answers: completedAnswers.filter((a) => a.is_correct).length,
        total_questions: completedAnswers.length,
        score_percent: Math.round(
          (completedAnswers.filter((a) => a.is_correct).length / completedAnswers.length) * 100,
        ),
        duration_seconds: Math.round(totalMs / 1000),
      });
    }
    setPhase("complete");
  };

  const handleRetry = () => {
    if (startParams) {
      handleStart(startParams.deckId, startParams.quizType, startParams.count);
    }
  };

  const handleExit = () => {
    setPhase("setup");
    setQuestions([]);
    setAnswers([]);
    setResult(null);
    setSessionId("");
  };

  if (phase === "loading") {
    return (
      <main className="flex h-full items-center justify-center bg-zinc-950 text-white">
        <div className="flex flex-col items-center gap-3">
          <div className="w-8 h-8 rounded-full border-2 border-yellow-500 border-t-transparent animate-spin" />
          <p className="text-sm text-zinc-400">Membuat soal quiz…</p>
        </div>
      </main>
    );
  }

  if (phase === "active") {
    return (
      <div className="h-full">
        <QuizScreen
          questions={questions}
          sessionId={sessionId}
          onComplete={(ans, ms) => handleComplete(ans, ms)}
          onExit={handleExit}
        />
      </div>
    );
  }

  if (phase === "complete" && result) {
    return (
      <div className="h-full">
        <QuizResult
          correct={result.correct_answers}
          total={result.total_questions}
          durationMs={(result.duration_seconds ?? 0) * 1000}
          questions={questions}
          answers={answers}
          onRetry={handleRetry}
          onExit={handleExit}
        />
      </div>
    );
  }

  return (
    <>
      {errorMsg && (
        <div className="fixed top-4 left-1/2 -translate-x-1/2 z-50 px-4 py-2.5 rounded-xl bg-red-600/90 text-white text-sm shadow-xl">
          {errorMsg}
        </div>
      )}
      <SetupScreen onStart={handleStart} />
    </>
  );
}
