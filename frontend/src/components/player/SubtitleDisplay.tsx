"use client";

import { useEffect, useState } from "react";
import { apiGet } from "@/lib/api";
import { usePlayerStore } from "@/store/playerStore";
import { WordToken } from "./WordToken";
import { cn } from "@/lib/utils";

interface Segment {
  id: string;
  segment_index: number;
  start_time: number;
  end_time: number;
  text: string;
  translation: string | null;
}

interface SubtitleDisplayProps {
  subtitleId: string;
  className?: string;
}

export function SubtitleDisplay({ subtitleId, className }: SubtitleDisplayProps) {
  const [segments, setSegments] = useState<Segment[]>([]);
  const [showTranslation, setShowTranslation] = useState(false);

  const { currentTime, selectedWord, selectWord, selectSentence } = usePlayerStore();

  useEffect(() => {
    apiGet<Segment[]>(`/api/subtitles/${subtitleId}/segments`)
      .then(setSegments)
      .catch(console.error);
  }, [subtitleId]);

  // Filter active segments client-side from the full loaded list
  const activeSegments = segments.filter(
    (s) => currentTime >= s.start_time && currentTime <= s.end_time,
  );

  if (activeSegments.length === 0) return null;

  return (
    <div
      className={cn(
        "flex flex-col items-center gap-1 px-4 py-2 text-center",
        className,
      )}
    >
      {activeSegments.map((seg) => (
        <div key={seg.id} className="flex flex-col items-center gap-0.5">
          {/* Clickable word tokens */}
          <p className="text-white text-lg font-medium leading-snug drop-shadow-lg">
            {seg.text.split(/(\s+)/).map((token, i) => {
              const trimmed = token.trim();
              if (!trimmed) return <span key={i}>{token}</span>;
              return (
                <WordToken
                  key={i}
                  word={trimmed}
                  sentence={seg.text}
                  segmentId={seg.id}
                  isSelected={selectedWord === trimmed}
                  onClick={selectWord}
                />
              );
            })}
          </p>

          {/* Translation row */}
          {seg.translation && showTranslation && (
            <p className="text-yellow-300 text-sm drop-shadow">{seg.translation}</p>
          )}
        </div>
      ))}

      {/* Sentence-level analysis trigger */}
      {activeSegments[0] && (
        <div className="flex items-center gap-3 mt-1">
          <button
            onClick={() => selectSentence(activeSegments[0].text, activeSegments[0].id)}
            className="text-xs text-zinc-400 hover:text-white transition-colors"
          >
            Analisis kalimat
          </button>
          <button
            onClick={() => setShowTranslation((v) => !v)}
            className="text-xs text-zinc-400 hover:text-white transition-colors"
          >
            {showTranslation ? "Sembunyikan terjemahan" : "Tampilkan terjemahan"}
          </button>
        </div>
      )}
    </div>
  );
}
