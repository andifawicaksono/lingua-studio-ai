import { create } from "zustand";
import apiClient from "@/lib/api";

export interface VocabularyWord {
  id: string;
  word_id: string;
  word: string;
  language_code: string;
  reading: string | null;
  definition: string | null;
  cefr_level: string | null;
  status: "new" | "learning" | "reviewing" | "mastered";
  notes: string | null;
  saved_at: string;
  last_reviewed_at: string | null;
  review_count: number;
  interval_days: number;
  next_review_at: string | null;
}

interface VocabularyListResponse {
  items: VocabularyWord[];
  total: number;
  page: number;
  per_page: number;
}

interface VocabularyState {
  words: VocabularyWord[];
  dueForReview: VocabularyWord[];
  totalCount: number;
  isLoading: boolean;
  error: string | null;

  // Actions
  fetchVocabulary: (params?: { language?: string; status?: string; page?: number }) => Promise<void>;
  fetchDueForReview: (limit?: number) => Promise<void>;
  saveWord: (
    wordId: string,
    videoId?: string | null,
    segmentId?: string | null,
  ) => Promise<VocabularyWord | null>;
  updateStatus: (vocabularyId: string, status: VocabularyWord["status"]) => Promise<void>;
  removeWord: (vocabularyId: string) => Promise<void>;
  updateNotes: (vocabularyId: string, notes: string) => Promise<void>;
}

export const useVocabularyStore = create<VocabularyState>((set, get) => ({
  words: [],
  dueForReview: [],
  totalCount: 0,
  isLoading: false,
  error: null,

  fetchVocabulary: async ({ language, status, page = 1 } = {}) => {
    set({ isLoading: true, error: null });
    try {
      const params = new URLSearchParams({ page: String(page), per_page: "50" });
      if (language) params.set("language", language);
      if (status) params.set("status", status);

      const { data } = await apiClient.get<VocabularyListResponse>(
        `/api/vocabulary?${params}`,
      );
      set({ words: data.items, totalCount: data.total });
    } catch (err) {
      set({ error: err instanceof Error ? err.message : "Gagal memuat kosakata" });
    } finally {
      set({ isLoading: false });
    }
  },

  fetchDueForReview: async (limit = 20) => {
    try {
      const { data } = await apiClient.get<VocabularyListResponse>(
        `/api/vocabulary?due_only=true&per_page=${limit}`,
      );
      set({ dueForReview: data.items });
    } catch {
      // silent
    }
  },

  saveWord: async (wordId, videoId = null, segmentId = null) => {
    try {
      const { data } = await apiClient.post<VocabularyWord>("/api/vocabulary", {
        word_id: wordId,
        video_id: videoId,
        segment_id: segmentId,
      });
      set((s) => ({
        words: [data, ...s.words.filter((w) => w.word_id !== wordId)],
        totalCount: s.totalCount + 1,
      }));
      return data;
    } catch (err) {
      set({ error: err instanceof Error ? err.message : "Gagal menyimpan kata" });
      return null;
    }
  },

  updateStatus: async (vocabularyId, status) => {
    try {
      await apiClient.patch(`/api/vocabulary/${vocabularyId}`, { status });
      set((s) => ({
        words: s.words.map((w) =>
          w.id === vocabularyId ? { ...w, status } : w,
        ),
        dueForReview: s.dueForReview.filter((w) => w.id !== vocabularyId),
      }));
    } catch (err) {
      set({ error: err instanceof Error ? err.message : "Gagal memperbarui status" });
    }
  },

  removeWord: async (vocabularyId) => {
    try {
      await apiClient.delete(`/api/vocabulary/${vocabularyId}`);
      set((s) => ({
        words: s.words.filter((w) => w.id !== vocabularyId),
        dueForReview: s.dueForReview.filter((w) => w.id !== vocabularyId),
        totalCount: Math.max(0, s.totalCount - 1),
      }));
    } catch (err) {
      set({ error: err instanceof Error ? err.message : "Gagal menghapus kata" });
    }
  },

  updateNotes: async (vocabularyId, notes) => {
    try {
      await apiClient.patch(`/api/vocabulary/${vocabularyId}`, { notes });
      set((s) => ({
        words: s.words.map((w) =>
          w.id === vocabularyId ? { ...w, notes } : w,
        ),
      }));
    } catch (err) {
      set({ error: err instanceof Error ? err.message : "Gagal menyimpan catatan" });
    }
  },
}));
