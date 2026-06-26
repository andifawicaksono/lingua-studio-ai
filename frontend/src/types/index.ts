// ─── Media ────────────────────────────────────────────────────────────────────

export interface VideoFile {
  id: number;
  title: string;
  path: string;
  duration_seconds: number;
  language: string;
  added_at: string;
  thumbnail_path?: string;
  size_bytes: number;
}

export interface SubtitleTrack {
  id: number;
  video_id: number;
  language: string;
  path: string;
  format: "srt" | "vtt" | "ass";
  is_primary: boolean;
}

export interface SubtitleCue {
  index: number;
  start_ms: number;
  end_ms: number;
  text: string;
}

// ─── AI Analysis ──────────────────────────────────────────────────────────────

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

export interface GrammarExplanation {
  rule_name: string;
  explanation: string;
  examples: string[];
  related_patterns: string[];
}

export interface QuizItem {
  question: string;
  options: string[];
  correct_answer: string;
  explanation: string;
}

// ─── Flashcards ───────────────────────────────────────────────────────────────

export interface FlashCard {
  id: number;
  word: string;
  reading: string;
  definition: string;
  example_sentence: string;
  source_video_id?: number;
  source_cue_index?: number;
  language: string;
  next_review_at: string;
  interval_days: number;
  ease_factor: number;
  review_count: number;
  created_at: string;
}

// ─── Settings ─────────────────────────────────────────────────────────────────

export type SupportedLanguage =
  | "en"
  | "ja"
  | "ko"
  | "zh"
  | "ar"
  | "de"
  | "fr";

export type AIProviderName = "openai" | "anthropic" | "gemini" | "local";

export interface AppSettings {
  ui_language: SupportedLanguage;
  learning_language: SupportedLanguage;
  native_language: SupportedLanguage;
  ai_provider: AIProviderName;
  ai_api_key: string;
  whisper_model: "tiny" | "base" | "small" | "medium" | "large";
  subtitle_font_size: number;
  subtitle_color: string;
  auto_pause_on_click: boolean;
  daily_review_limit: number;
}

// ─── API Responses ────────────────────────────────────────────────────────────

export interface ApiHealth {
  status: "ok" | "degraded";
  version: string;
  ffmpeg_available: boolean;
}

export interface ApiError {
  detail: string;
  code?: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}
