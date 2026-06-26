import { create } from "zustand";

export type PanelType = "dictionary" | "sentence" | null;

export interface CurrentVideo {
  id: string;
  title: string;
  source_type: string;
  duration_seconds: number | null;
}

interface SubtitleSegment {
  id: string;
  segment_index: number;
  start_time: number;
  end_time: number;
  text: string;
  translation: string | null;
}

interface PlayerState {
  // Video context
  currentVideo: CurrentVideo | null;

  // Playback
  currentTime: number;
  duration: number;
  isPlaying: boolean;
  speed: number;
  volume: number;
  isMuted: boolean;

  // Subtitle display
  activeSubtitleId: string | null;
  activeSegment: SubtitleSegment | null;
  showTranslation: boolean;

  // Word / sentence selection
  selectedWord: string | null;
  selectedSentence: string | null;
  selectedSegmentId: string | null;

  // Side panel
  activePanel: PanelType;

  // Actions — video
  setCurrentVideo: (video: CurrentVideo | null) => void;

  // Actions — playback
  setCurrentTime: (t: number) => void;
  setDuration: (d: number) => void;
  setIsPlaying: (p: boolean) => void;
  togglePlay: () => void;
  setSpeed: (s: number) => void;
  setVolume: (v: number) => void;
  setIsMuted: (m: boolean) => void;

  // Actions — subtitles
  setActiveSubtitleId: (id: string | null) => void;
  setActiveSegment: (seg: SubtitleSegment | null) => void;
  toggleTranslation: () => void;

  // Actions — selection
  selectWord: (word: string, sentence: string, segmentId: string) => void;
  selectSentence: (sentence: string, segmentId: string) => void;
  clearSelection: () => void;

  // Actions — panel
  openPanel: (panel: PanelType) => void;
  closePanel: () => void;
}

export const usePlayerStore = create<PlayerState>((set, get) => ({
  currentVideo: null,

  currentTime: 0,
  duration: 0,
  isPlaying: false,
  speed: 1,
  volume: 1,
  isMuted: false,

  activeSubtitleId: null,
  activeSegment: null,
  showTranslation: false,

  selectedWord: null,
  selectedSentence: null,
  selectedSegmentId: null,
  activePanel: null,

  setCurrentVideo: (video) => set({ currentVideo: video }),

  setCurrentTime: (t) => set({ currentTime: t }),
  setDuration: (d) => set({ duration: d }),
  setIsPlaying: (p) => set({ isPlaying: p }),
  togglePlay: () => set((s) => ({ isPlaying: !s.isPlaying })),
  setSpeed: (s) => set({ speed: s }),
  setVolume: (v) => set({ volume: v }),
  setIsMuted: (m) => set({ isMuted: m }),

  setActiveSubtitleId: (id) => set({ activeSubtitleId: id }),
  setActiveSegment: (seg) => set({ activeSegment: seg }),
  toggleTranslation: () => set((s) => ({ showTranslation: !s.showTranslation })),

  selectWord: (word, sentence, segmentId) =>
    set({
      selectedWord: word,
      selectedSentence: sentence,
      selectedSegmentId: segmentId,
      activePanel: "dictionary",
    }),

  selectSentence: (sentence, segmentId) =>
    set({
      selectedSentence: sentence,
      selectedSegmentId: segmentId,
      activePanel: "sentence",
      selectedWord: null,
    }),

  clearSelection: () =>
    set({ selectedWord: null, selectedSentence: null, selectedSegmentId: null }),

  openPanel: (panel) => set({ activePanel: panel }),
  closePanel: () => set({ activePanel: null, selectedWord: null, selectedSentence: null }),
}));
