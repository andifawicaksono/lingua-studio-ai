import { create } from "zustand";
import apiClient from "@/lib/api";

export interface WordAnalysis {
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

export interface SentenceAnalysis {
  sentence: string;
  translation: string;
  grammar_structure: string;
  sentence_pattern: string;
  context_explanation: string;
  usage_variations: string[];
}

interface DictionaryState {
  // Selection state
  selectedWord: string | null;
  selectedSentence: string | null;

  // Analysis results
  wordAnalysis: WordAnalysis | null;
  sentenceAnalysis: SentenceAnalysis | null;

  // UI state
  isLoading: boolean;
  isPanelOpen: boolean;
  isAIConfigured: boolean;
  error: string | null;

  // Actions
  analyzeWord: (
    word: string,
    context: string,
    sourceLang: string,
    targetLang: string,
  ) => Promise<void>;
  analyzeSentence: (
    sentence: string,
    sourceLang: string,
    targetLang: string,
  ) => Promise<void>;
  saveWord: (
    wordId: string,
    videoId?: string,
    segmentId?: string,
  ) => Promise<void>;
  checkAIStatus: () => Promise<void>;
  openPanel: (word: string, sentence: string) => void;
  closePanel: () => void;
  clearError: () => void;
}

export const useDictionaryStore = create<DictionaryState>((set, get) => ({
  selectedWord: null,
  selectedSentence: null,
  wordAnalysis: null,
  sentenceAnalysis: null,
  isLoading: false,
  isPanelOpen: false,
  isAIConfigured: false,
  error: null,

  analyzeWord: async (word, context, sourceLang, targetLang) => {
    set({ isLoading: true, error: null, wordAnalysis: null, selectedWord: word });
    try {
      const { data } = await apiClient.post<WordAnalysis>("/api/ai/analyze/word", {
        word,
        context,
        source_lang: sourceLang,
        target_lang: targetLang,
      });
      set({ wordAnalysis: data, isPanelOpen: true });
    } catch (err) {
      set({
        error: err instanceof Error ? err.message : "Analisis kata gagal",
      });
    } finally {
      set({ isLoading: false });
    }
  },

  analyzeSentence: async (sentence, sourceLang, targetLang) => {
    set({ isLoading: true, error: null, sentenceAnalysis: null, selectedSentence: sentence });
    try {
      const { data } = await apiClient.post<SentenceAnalysis>("/api/ai/analyze/sentence", {
        sentence,
        source_lang: sourceLang,
        target_lang: targetLang,
      });
      set({ sentenceAnalysis: data, isPanelOpen: true });
    } catch (err) {
      set({
        error: err instanceof Error ? err.message : "Analisis kalimat gagal",
      });
    } finally {
      set({ isLoading: false });
    }
  },

  saveWord: async (wordId, videoId, segmentId) => {
    try {
      await apiClient.post("/api/vocabulary", {
        word_id: wordId,
        video_id: videoId ?? null,
        segment_id: segmentId ?? null,
      });
    } catch (err) {
      set({ error: err instanceof Error ? err.message : "Gagal menyimpan kata" });
    }
  },

  checkAIStatus: async () => {
    try {
      const { data } = await apiClient.get<{ configured: boolean; provider_name: string | null }>(
        "/api/ai/status",
      );
      set({ isAIConfigured: data.configured });
    } catch {
      set({ isAIConfigured: false });
    }
  },

  openPanel: (word, sentence) =>
    set({ selectedWord: word, selectedSentence: sentence, isPanelOpen: true }),

  closePanel: () =>
    set({
      isPanelOpen: false,
      selectedWord: null,
      selectedSentence: null,
      wordAnalysis: null,
      sentenceAnalysis: null,
      error: null,
    }),

  clearError: () => set({ error: null }),
}));
