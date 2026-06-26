-- Migration 006: quiz_sessions + quiz_answers tables
CREATE TABLE IF NOT EXISTS quiz_sessions (
    id               TEXT    NOT NULL PRIMARY KEY,
    deck_id          TEXT,
    quiz_type        TEXT    NOT NULL
                             CHECK (quiz_type IN ('multiple_choice', 'fill_blank', 'listening')),
    total_questions  INTEGER NOT NULL DEFAULT 0,
    correct_answers  INTEGER NOT NULL DEFAULT 0,
    score_percent    REAL,
    duration_seconds INTEGER,
    completed_at     TEXT,
    created_at       TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (deck_id) REFERENCES flashcard_decks (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS quiz_answers (
    id             TEXT    NOT NULL PRIMARY KEY,
    session_id     TEXT    NOT NULL,
    flashcard_id   TEXT    NOT NULL,
    user_answer    TEXT,
    correct_answer TEXT    NOT NULL,
    is_correct     INTEGER NOT NULL DEFAULT 0,
    time_taken_ms  INTEGER,
    FOREIGN KEY (session_id)   REFERENCES quiz_sessions (id) ON DELETE CASCADE,
    FOREIGN KEY (flashcard_id) REFERENCES flashcards    (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_quiz_answers_session  ON quiz_answers  (session_id);
CREATE INDEX IF NOT EXISTS idx_quiz_sessions_deck    ON quiz_sessions (deck_id);
CREATE INDEX IF NOT EXISTS idx_quiz_sessions_created ON quiz_sessions (created_at DESC);
