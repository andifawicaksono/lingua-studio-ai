"use client";

import { RotateCcw, ArrowLeft, CheckCircle2, XCircle } from "lucide-react";
import { cn } from "@/lib/utils";
import type { Question, AnswerRecord } from "./QuizScreen";

interface QuizResultProps {
  correct: number;
  total: number;
  durationMs: number;
  questions: Question[];
  answers: AnswerRecord[];
  onRetry: () => void;
  onExit: () => void;
}

const WORD_KEYS = ["wr0","wr1","wr2","wr3","wr4","wr5","wr6","wr7","wr8","wr9",
                   "wr10","wr11","wr12","wr13","wr14","wr15","wr16","wr17","wr18","wr19",
                   "wr20","wr21","wr22","wr23","wr24","wr25","wr26","wr27","wr28","wr29"] as const;

function formatTime(ms: number): string {
  const totalSec = Math.floor(ms / 1000);
  const m = Math.floor(totalSec / 60);
  const s = totalSec % 60;
  if (m > 0) return `${m}m ${s}s`;
  return `${s}s`;
}

// ── Word result row ───────────────────────────────────────────────────────────

function WordRow({
  question,
  answer,
}: Readonly<{ question: Question; answer: AnswerRecord }>) {
  return (
    <div
      className={cn(
        "flex items-start gap-3 px-4 py-3 rounded-xl border",
        answer.is_correct
          ? "bg-emerald-600/10 border-emerald-800"
          : "bg-red-600/10 border-red-800",
      )}
    >
      {answer.is_correct ? (
        <CheckCircle2 size={16} className="text-emerald-400 mt-0.5 shrink-0" />
      ) : (
        <XCircle size={16} className="text-red-400 mt-0.5 shrink-0" />
      )}
      <div className="min-w-0 flex-1">
        <p className="text-sm font-semibold text-white">{question.word}</p>
        <p className="text-xs text-zinc-400 mt-0.5 leading-snug">{question.explanation}</p>
        {!answer.is_correct && answer.user_answer && (
          <p className="text-xs text-red-400 mt-1">
            Jawaban kamu: {answer.user_answer}
          </p>
        )}
      </div>
      <span className="text-xs text-zinc-600 shrink-0">
        {(answer.time_taken_ms / 1000).toFixed(1)}s
      </span>
    </div>
  );
}

// ── Score ring ─────────────────────────────────────────────────────────────────

function ScoreRing({
  percent,
}: Readonly<{ percent: number }>) {
  const r = 52;
  const circ = 2 * Math.PI * r;
  const dash = circ * (1 - percent / 100);

  let ringColor = "text-red-500";
  if (percent >= 80) ringColor = "text-emerald-500";
  else if (percent >= 60) ringColor = "text-yellow-500";
  else if (percent >= 40) ringColor = "text-orange-500";

  return (
    <div className="relative w-32 h-32 flex items-center justify-center">
      <svg className="absolute inset-0 -rotate-90" width="128" height="128" viewBox="0 0 128 128">
        <circle cx="64" cy="64" r={r} fill="none" stroke="#27272a" strokeWidth="8" />
        <circle
          cx="64"
          cy="64"
          r={r}
          fill="none"
          stroke="currentColor"
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={circ}
          strokeDashoffset={dash}
          className={cn("transition-all duration-700", ringColor)}
        />
      </svg>
      <div className="text-center">
        <p className="text-3xl font-bold text-white">{percent}%</p>
      </div>
    </div>
  );
}

// ── Main component ─────────────────────────────────────────────────────────────

export function QuizResult({
  correct,
  total,
  durationMs,
  questions,
  answers,
  onRetry,
  onExit,
}: QuizResultProps) {
  const percent = total > 0 ? Math.round((correct / total) * 100) : 0;
  const wrong = total - correct;

  const wrongItems = answers
    .map((a, i) => ({ answer: a, question: questions[i] }))
    .filter((x) => x.question && !x.answer.is_correct);

  const correctItems = answers
    .map((a, i) => ({ answer: a, question: questions[i] }))
    .filter((x) => x.question && x.answer.is_correct);

  return (
    <div className="flex flex-col h-full bg-zinc-950 text-white overflow-y-auto">
      {/* Header */}
      <div className="flex items-center gap-3 px-4 py-3 border-b border-zinc-800">
        <button
          type="button"
          onClick={onExit}
          className="text-zinc-400 hover:text-white transition-colors"
          aria-label="Kembali"
        >
          <ArrowLeft size={18} />
        </button>
        <h2 className="text-sm font-semibold text-white">Hasil Quiz</h2>
      </div>

      <div className="flex flex-col items-center gap-6 px-6 py-8 max-w-xl mx-auto w-full">
        {/* Score ring + stats */}
        <div className="flex flex-col items-center gap-4">
          <ScoreRing percent={percent} />

          <div className="flex gap-8 text-center">
            <div>
              <p className="text-2xl font-bold text-emerald-400">{correct}</p>
              <p className="text-xs text-zinc-500 mt-0.5">Benar</p>
            </div>
            <div>
              <p className="text-2xl font-bold text-red-400">{wrong}</p>
              <p className="text-xs text-zinc-500 mt-0.5">Salah</p>
            </div>
            <div>
              <p className="text-2xl font-bold text-zinc-300">{formatTime(durationMs)}</p>
              <p className="text-xs text-zinc-500 mt-0.5">Waktu</p>
            </div>
          </div>

          <p className="text-sm text-zinc-400">
            {percent >= 80
              ? "Luar biasa! Kamu menguasai materi ini."
              : percent >= 60
                ? "Bagus! Terus berlatih untuk hasil lebih baik."
                : "Terus semangat! Ulangi untuk memperkuat ingatan."}
          </p>
        </div>

        {/* Action buttons */}
        <div className="flex gap-3 w-full">
          <button
            type="button"
            onClick={onRetry}
            className="flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl bg-zinc-700 hover:bg-zinc-600 text-white text-sm font-medium transition-colors"
          >
            <RotateCcw size={14} />
            Ulangi Quiz
          </button>
          <button
            type="button"
            onClick={onExit}
            className="flex-1 py-2.5 rounded-xl bg-yellow-500 hover:bg-yellow-400 text-zinc-900 text-sm font-medium transition-colors"
          >
            Kembali ke Deck
          </button>
        </div>

        {/* Words to review (wrong answers first) */}
        {wrongItems.length > 0 && (
          <div className="w-full">
            <p className="text-xs text-zinc-500 uppercase tracking-wide mb-2">
              Perlu diulang ({wrongItems.length})
            </p>
            <div className="space-y-2">
              {wrongItems.map(({ answer, question }, idx) => (
                <WordRow
                  key={WORD_KEYS[idx] ?? `wrong-${idx}`}
                  question={question}
                  answer={answer}
                />
              ))}
            </div>
          </div>
        )}

        {/* Correct answers */}
        {correctItems.length > 0 && (
          <div className="w-full">
            <p className="text-xs text-zinc-500 uppercase tracking-wide mb-2">
              Benar ({correctItems.length})
            </p>
            <div className="space-y-2">
              {correctItems.map(({ answer, question }, idx) => (
                <WordRow
                  key={WORD_KEYS[wrongItems.length + idx] ?? `correct-${idx}`}
                  question={question}
                  answer={answer}
                />
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
