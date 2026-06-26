"use client";

import { useCallback, useRef } from "react";
import ReactPlayer from "react-player";
import {
  Pause,
  Play,
  Volume2,
  VolumeX,
} from "lucide-react";
import { usePlayerStore } from "@/store/playerStore";
import { cn } from "@/lib/utils";

const SPEED_OPTIONS = [0.5, 0.75, 1, 1.25, 1.5] as const;

interface VideoPlayerProps {
  url: string;
  className?: string;
}

export function VideoPlayer({ url, className }: VideoPlayerProps) {
  const playerRef = useRef<ReactPlayer>(null);

  const {
    isPlaying, setIsPlaying,
    currentTime, setCurrentTime,
    duration, setDuration,
    speed, setSpeed,
    volume, setVolume,
    isMuted, setIsMuted,
  } = usePlayerStore();

  const handleProgress = useCallback(
    ({ playedSeconds }: { playedSeconds: number }) => {
      setCurrentTime(playedSeconds);
    },
    [setCurrentTime],
  );

  const handleSeek = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const seconds = parseFloat(e.target.value);
      playerRef.current?.seekTo(seconds, "seconds");
      setCurrentTime(seconds);
    },
    [setCurrentTime],
  );

  const formatTime = (s: number) => {
    const m = Math.floor(s / 60);
    const sec = Math.floor(s % 60);
    return `${m}:${sec.toString().padStart(2, "0")}`;
  };

  return (
    <div className={cn("flex flex-col bg-black", className)}>
      {/* Video */}
      <div className="relative flex-1 min-h-0">
        <ReactPlayer
          ref={playerRef}
          url={url}
          playing={isPlaying}
          playbackRate={speed}
          volume={volume}
          muted={isMuted}
          width="100%"
          height="100%"
          progressInterval={250}
          onProgress={handleProgress}
          onDuration={setDuration}
          onEnded={() => setIsPlaying(false)}
          style={{ position: "absolute", inset: 0 }}
        />
      </div>

      {/* Controls */}
      <div className="flex flex-col gap-1 bg-zinc-900 px-4 py-2">
        {/* Seek bar */}
        <input
          type="range"
          min={0}
          max={duration || 1}
          step={0.1}
          value={currentTime}
          onChange={handleSeek}
          className="w-full h-1 accent-yellow-400 cursor-pointer"
        />

        <div className="flex items-center gap-3">
          {/* Play/pause */}
          <button
            onClick={() => setIsPlaying(!isPlaying)}
            className="text-white hover:text-yellow-400 transition-colors"
            aria-label={isPlaying ? "Pause" : "Play"}
          >
            {isPlaying ? <Pause size={18} /> : <Play size={18} />}
          </button>

          {/* Time */}
          <span className="text-xs text-zinc-400 tabular-nums">
            {formatTime(currentTime)} / {formatTime(duration)}
          </span>

          <div className="flex-1" />

          {/* Speed selector */}
          <select
            value={speed}
            onChange={(e) => setSpeed(parseFloat(e.target.value))}
            className="bg-zinc-800 text-white text-xs rounded px-1 py-0.5 border border-zinc-700"
            aria-label="Playback speed"
          >
            {SPEED_OPTIONS.map((s) => (
              <option key={s} value={s}>
                {s}×
              </option>
            ))}
          </select>

          {/* Volume */}
          <button
            onClick={() => setIsMuted(!isMuted)}
            className="text-white hover:text-yellow-400 transition-colors"
            aria-label={isMuted ? "Unmute" : "Mute"}
          >
            {isMuted ? <VolumeX size={16} /> : <Volume2 size={16} />}
          </button>
          <input
            type="range"
            min={0}
            max={1}
            step={0.05}
            value={isMuted ? 0 : volume}
            onChange={(e) => {
              setVolume(parseFloat(e.target.value));
              if (isMuted) setIsMuted(false);
            }}
            className="w-20 h-1 accent-yellow-400 cursor-pointer"
            aria-label="Volume"
          />
        </div>
      </div>
    </div>
  );
}
