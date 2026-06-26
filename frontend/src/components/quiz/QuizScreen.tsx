"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowLeft, Volume2 } from "lucide-react";
import { cn } from "@/lib/utils";

export interface Question {
  id: string;
  quiz_type: string;
  question_type: string;
  prompt: string;
  options: string[];
  correct_answer: string;
  flashcard_id: string;
  vocabulary_id: string | null;
  word: string;
  explanation: string;
}

export interface AnswerRecord {
  flashcard_id: string;
  vocabulary_id: string | null;
  user_answer: string;
  correct_answer: string;
  is_correct: boolean;
  quality: number;
  time_taken_ms: number;
}

interface QuizScreenProps {
  questions: Question[];
  sessionId: string;
  onComplete: (answers: AnswerRecord[], totalMs: number) => void;
  onExit: () => void;
}

const TIMER_SECONDS = 30;

// ── Sub-components ────────────────────────────────────────────────────────────

function OptionButton({
  label,
  state,
  onClick,
  disabled,
}: Readonly<{
  label: string;
  state: "idle" | "correct" | "wrong" | "missed";
  onClick: () => void;
  disabled: boolean;
}>) {
  const colorMap = {
    idle: "bg-zinc-800 border-zinc-700 hover:border-yellow-500 hover:bg-zinc-750 text-white",
    correct: "bg-emerald-600/20 border-emerald-500 text-emerald-300",
    wrong: "bg-red-600/20 border-red-500 text-red-300",
    missed: "bg-emerald-600/10 border-emerald-700 text-emerald-400 opacity-70",
  };

  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={cn(
        "w-full text-left px-4 py-3 rounded-xl border transition-all duration-200 text-sm font-medium",
        colorMap[state],
        disabled && state === "idle" && "cursor-not-allowed opacity-50",
      )}
    >
      {state === "correct" && <span className="mr-2">✓</span>}
      {state === "wrong" && <span className="mr-2">✗</span>}
      {label}
    </button>
  );
}

// ── Main component ─────────────────────────────────────────────────────────────

export function QuizScreen({ questions, sessionId: _sessionId, onComplete, onExit }: QuizScreenProps) {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedAnswer, setSelectedAnswer] = useState<string | null>(null);
  const [textInput, setTextInput] = useState("");
  const [isAnswered, setIsAnswered] = useState(false);
  const [answers, setAnswers] = useState<AnswerRecord[]>([]);
  const [timeLeft, setTimeLeft] = useState(TIMER_SECONDS);
  const startRef = useRef<number>(Date.now());
  const sessionStart = useRef<number>(Date.now());
  const inputRef = useRef<HTMLInputElement>(null);

  const currentQuestion = questions[currentIndex];

  // Reset state when question changes
  useEffect(() => {
    setSelectedAnswer(null);
    setTextInput("");
    setIsAnswered(false);
    setTimeLeft(TIMER_SECONDS);
    startRef.current = Date.now();
    if (currentQuestion?.quiz_type === "fill_blank") {
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  }, [currentIndex, currentQuestion?.quiz_type]);

  // Countdown timer
  useEffect(() => {
    if (isAnswered) return;
    if (timeLeft <= 0) {
      handleAnswer("", false);
      return;
    }
    const t = setTimeout(() => setTimeLeft((n) => n - 1), 1000);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [timeLeft, isAnswered]);

  const handleAnswer = useCallback(
    (userAnswer: string, isCorrect: boolean) => {
      if (isAnswered) return;
      const timeTakenMs = Date.now() - startRef.current;
      const quality = isCorrect ? (timeTakenMs < 5000 ? 5 : timeTakenMs < 15000 ? 4 : 3) : 1;

      setSelectedAnswer(userAnswer);
      setIsAnswered(true);

      setAnswers((prev) => [
        ...prev,
        {
          flashcard_id: currentQuestion.flashcard_id,
          vocabulary_id: currentQuestion.vocabulary_id,
          user_answer: userAnswer,
          correct_answer: currentQuestion.correct_answer,
          is_correct: isCorrect,
          quality,
          time_taken_ms: timeTakenMs,
        },
      ]);
    },
    [isAnswered, currentQuestion],
  );

  const handleMCSelect = useCallback(
    (option: string) => {
      if (isAnswered) return;
      handleAnswer(option, option === currentQuestion.correct_answer);
    },
    [isAnswered, currentQuestion, handleAnswer],
  );

  const handleFillBlankSubmit = useCallback(() => {
    if (isAnswered || !textInput.trim()) return;
    const isCorrect =
      textInput.trim().toLowerCase() === currentQuestion.correct_answer.toLowerCase();
    handleAnswer(textInput.trim(), isCorrect);
  }, [isAnswered, textInput, currentQuestion, handleAnswer]);

  const handleSpeak = useCallback(() => {
    const utt = new SpeechSynthesisUtterance(currentQuestion.word);
    window.speechSynthesis.speak(utt);
  }, [currentQuestion]);

  const handleNext = useCallback(() => {
    const next = currentIndex + 1;
    if (next >= questions.length) {
      const allAnswers = answers;
      onComplete(allAnswers, Date.now() - sessionStart.current);
    } else {
      setCurrentIndex(next);
    }
  }, [currentIndex, questions.length, answers, onComplete]);

  if (!currentQuestion) return null;

  const progressPct = (currentIndex / questions.length) * 100;
  const correctSoFar = answers.filter((a) => a.is_correct).length;
  const timerPct = (timeLeft / TIMER_SECONDS) * 100;

  const optionState = (opt: string): "idle" | "correct" | "wrong" | "missed" => {
    if (!isAnswered) return "idle";
    if (opt === currentQuestion.correct_answer) {
      return selectedAnswer === opt ? "correct" : "missed";
    }
    return selectedAnswer === opt ? "wrong" : "idle";
  };

  return (
    <div className="flex flex-col h-full bg-zinc-950 text-white">
      {/* Top bar */}
      <div className="flex items-center gap-3 px-4 py-3 border-b border-zinc-800">
        <button
          type="button"
          onClick={onExit}
          className="text-zinc-400 hover:text-white transition-colors"
          aria-label="Keluar"
        >
          <ArrowLeft size={18} />
        </button>

        {/* Progress bar */}
        <div className="flex-1 h-1.5 bg-zinc-800 rounded-full overflow-hidden">
          <div
            className="h-full bg-yellow-500 transition-all duration-300"
            style={{ width: `${progressPct}%` }}
          />
        </div>

        <span className="text-xs text-zinc-400 tabular-nums min-w-[52px] text-right">
          {currentIndex + 1}/{questions.length}
        </span>

        {answers.length > 0 && (
          <span className="text-xs text-zinc-500 min-w-[40px] text-right">
            {Math.round((correctSoFar / answers.length) * 100)}%
          </span>
        )}
      </div>

      {/* Timer bar */}
      <div className="h-0.5 w-full bg-zinc-800">
        <div
          className={cn(
            "h-full transition-all duration-1000 ease-linear",
            timerPct > 50 ? "bg-emerald-500" : timerPct > 20 ? "bg-yellow-500" : "bg-red-500",
          )}
          style={{ width: `${timerPct}%` }}
        />
      </div>

      {/* Question area */}
      <div className="flex-1 flex flex-col items-center justify-start px-6 py-8 max-w-xl mx-auto w-full gap-6 overflow-y-auto">
        {/* Quiz type badge */}
        <div className="self-start">
          <span className="px-2 py-0.5 rounded-full bg-zinc-800 text-zinc-400 text-xs">
            {currentQuestion.quiz_type === "multiple_choice" && "Pilihan Ganda"}
            {currentQuestion.quiz_type === "fill_blank" && "Isi Kosong"}
            {currentQuestion.quiz_type === "listening" && "Mendengarkan"}
          </span>
          <span className="ml-2 text-xs text-zinc-600">{timeLeft}s</span>
        </div>

        {/* Prompt */}
        <div className="w-full rounded-2xl bg-zinc-800 border border-zinc-700 p-6 text-center">
          {currentQuestion.quiz_type === "listening" && (
            <button
              type="button"
              onClick={handleSpeak}
              className="mb-4 flex items-center gap-2 mx-auto px-4 py-2 rounded-xl bg-yellow-500 hover:bg-yellow-400 text-zinc-900 text-sm font-medium transition-colors"
            >
              <Volume2 size={16} />
              Putar Audio
            </button>
          )}
          <p className="text-lg font-semibold text-white leading-relaxed whitespace-pre-line">
            {currentQuestion.prompt}
          </p>
        </div>

        {/* Fill blank input */}
        {currentQuestion.quiz_type === "fill_blank" && (
          <div className="w-full flex gap-2">
            <input
              ref={inputRef}
              value={textInput}
              onChange={(e) => setTextInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleFillBlankSubmit()}
              disabled={isAnswered}
              placeholder="Ketik jawaban…"
              className={cn(
                "flex-1 bg-zinc-800 border text-white placeholder-zinc-500 rounded-xl px-4 py-3 text-sm outline-none transition-colors",
                isAnswered
                  ? selectedAnswer?.toLowerCase() === currentQuestion.correct_answer.toLowerCase()
                    ? "border-emerald-500 bg-emerald-600/10"
                    : "border-red-500 bg-red-600/10"
                  : "border-zinc-700 focus:border-yellow-500",
              )}
            />
            {!isAnswered && (
              <button
                type="button"
                onClick={handleFillBlankSubmit}
                disabled={!textInput.trim()}
                className="px-4 py-3 rounded-xl bg-yellow-500 hover:bg-yellow-400 text-zinc-900 text-sm font-semibold disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
              >
                Cek
              </button>
            )}
          </div>
        )}

        {/* Multiple choice / listening options */}
        {currentQuestion.options.length > 0 && (
          <div className="w-full flex flex-col gap-2.5">
            {currentQuestion.options.map((opt) => (
              <OptionButton
                key={opt}
                label={opt}
                state={optionState(opt)}
                onClick={() => handleMCSelect(opt)}
                disabled={isAnswered}
              />
            ))}
          </div>
        )}

        {/* Feedback & explanation */}
        {isAnswered && (
          <div
            className={cn(
              "w-full rounded-xl border p-4 space-y-1",
              answers[answers.length - 1]?.is_correct
                ? "bg-emerald-600/10 border-emerald-700"
                : "bg-red-600/10 border-red-700",
            )}
          >
            <p
              className={cn(
                "text-sm font-semibold",
                answers[answers.length - 1]?.is_correct ? "text-emerald-400" : "text-red-400",
              )}
            >
              {answers[answers.length - 1]?.is_correct ? "Benar!" : "Salah"}
            </p>
            <p className="text-sm text-zinc-300 leading-relaxed">
              {currentQuestion.explanation}
            </p>
            {!answers[answers.length - 1]?.is_correct &&
              currentQuestion.quiz_type === "fill_blank" && (
                <p className="text-xs text-zinc-400">
                  Kamu menulis: <span className="text-red-300">{selectedAnswer || "(kosong)"}</span>
                </p>
              )}
          </div>
        )}

        {/* Next button */}
        {isAnswered && (
          <button
            type="button"
            onClick={handleNext}
            className="w-full py-3 rounded-xl bg-yellow-500 hover:bg-yellow-400 text-zinc-900 font-semibold text-sm transition-colors"
          >
            {currentIndex + 1 >= questions.length ? "Lihat Hasil" : "Lanjut →"}
          </button>
        )}
      </div>
    </div>
  );
}
