-- Migration 008: learning_sessions table
CREATE TABLE IF NOT EXISTS learning_sessions (
    id                      TEXT    NOT NULL PRIMARY KEY,
    video_id                TEXT,
    started_at              TEXT    NOT NULL,
    ended_at                TEXT,
    watch_duration_seconds  INTEGER NOT NULL DEFAULT 0,
    words_clicked           INTEGER NOT NULL DEFAULT 0,
    words_saved             INTEGER NOT NULL DEFAULT 0,
    sentences_analyzed      INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (video_id) REFERENCES videos (id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_learning_sessions_video   ON learning_sessions (video_id);
CREATE INDEX IF NOT EXISTS idx_learning_sessions_started ON learning_sessions (started_at DESC);
