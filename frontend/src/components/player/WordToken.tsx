"use client";

import { cn } from "@/lib/utils";

interface WordTokenProps {
  word: string;
  sentence: string;
  segmentId: string;
  isSaved?: boolean;
  isSelected?: boolean;
  onClick: (word: string, sentence: string, segmentId: string) => void;
}

export function WordToken({
  word,
  sentence,
  segmentId,
  isSaved = false,
  isSelected = false,
  onClick,
}: WordTokenProps) {
  return (
    <span className="relative inline-block">
      <span
        role="button"
        tabIndex={0}
        onClick={() => onClick(word, sentence, segmentId)}
        onKeyDown={(e) => e.key === "Enter" && onClick(word, sentence, segmentId)}
        className={cn(
          "cursor-pointer rounded px-0.5 transition-colors duration-150",
          "hover:bg-white/20 hover:text-white",
          isSelected && "bg-yellow-400/30 text-yellow-200 underline underline-offset-2",
        )}
      >
        {word}
      </span>
      {isSaved && (
        <span
          aria-label="saved"
          className="absolute -top-1 -right-1 h-1.5 w-1.5 rounded-full bg-emerald-400"
        />
      )}
    </span>
  );
}
