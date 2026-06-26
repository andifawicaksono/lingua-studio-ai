import { create } from "zustand";
import apiClient from "@/lib/api";

export interface AppSettings {
  theme: string;
  ui_language: string;
  default_target_language: string;
  playback_speed: string;
  subtitle_font_size: string;
  subtitle_position: string;
  ai_provider: string;
  whisper_model: string;
  auto_pause_on_click: string;
  daily_goal_minutes: string;
}

const DEFAULT_SETTINGS: AppSettings = {
  theme: "dark",
  ui_language: "id",
  default_target_language: "en",
  playback_speed: "1.0",
  subtitle_font_size: "16",
  subtitle_position: "bottom",
  ai_provider: "none",
  whisper_model: "base",
  auto_pause_on_click: "true",
  daily_goal_minutes: "30",
};

interface SettingsState {
  settings: AppSettings;
  isLoaded: boolean;

  // In-memory only — never serialised to localStorage or sent to DB
  aiProviderName: string | null;
  isAIConfigured: boolean;

  // Actions
  loadSettings: () => Promise<void>;
  updateSetting: (key: keyof AppSettings, value: string) => Promise<void>;
  updateSettings: (patch: Partial<AppSettings>) => Promise<void>;

  // AI — session-only (no persistence)
  setAIConfigured: (provider: string | null) => void;

  // Typed convenience getters
  getPlaybackSpeed: () => number;
  getSubtitleFontSize: () => number;
  getAutoPause: () => boolean;
  getDailyGoalMinutes: () => number;
}

export const useSettingsStore = create<SettingsState>((set, get) => ({
  settings: DEFAULT_SETTINGS,
  isLoaded: false,
  aiProviderName: null,
  isAIConfigured: false,

  loadSettings: async () => {
    try {
      const { data } = await apiClient.get<AppSettings>("/api/settings");
      set({ settings: { ...DEFAULT_SETTINGS, ...data }, isLoaded: true });
    } catch {
      set({ isLoaded: true });
    }
  },

  updateSetting: async (key, value) => {
    set((s) => ({
      settings: { ...s.settings, [key]: value },
    }));
    try {
      await apiClient.put("/api/settings", { settings: { [key]: value } });
    } catch {
      // silent — UI already reflects the change optimistically
    }
  },

  updateSettings: async (patch) => {
    set((s) => ({
      settings: { ...s.settings, ...patch },
    }));
    try {
      await apiClient.put("/api/settings", { settings: patch });
    } catch {
      // silent
    }
  },

  setAIConfigured: (provider) =>
    set({ aiProviderName: provider, isAIConfigured: provider !== null }),

  getPlaybackSpeed: () => parseFloat(get().settings.playback_speed) || 1.0,
  getSubtitleFontSize: () => parseInt(get().settings.subtitle_font_size, 10) || 16,
  getAutoPause: () => get().settings.auto_pause_on_click === "true",
  getDailyGoalMinutes: () => parseInt(get().settings.daily_goal_minutes, 10) || 30,
}));
