-- Migration 001: videos table
CREATE TABLE IF NOT EXISTS videos (
    id               TEXT    PRIMARY KEY,
    title            TEXT    NOT NULL,
    source_type      TEXT    NOT NULL CHECK (source_type IN ('local', 'youtube')),
    source_url       TEXT,
    local_path       TEXT,
    thumbnail_path   TEXT,
    duration_seconds REAL,
    file_size_bytes  INTEGER,
    language_code    TEXT,
    target_language  TEXT,
    status           TEXT    NOT NULL DEFAULT 'pending'
                             CHECK (status IN ('pending', 'downloading', 'processing', 'ready', 'error')),
    error_message    TEXT,
    created_at       TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at       TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_videos_status       ON videos (status);
CREATE INDEX IF NOT EXISTS idx_videos_language     ON videos (language_code);
CREATE INDEX IF NOT EXISTS idx_videos_created_at   ON videos (created_at DESC);
