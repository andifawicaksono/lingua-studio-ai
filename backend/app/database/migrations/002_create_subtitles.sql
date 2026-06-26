-- Migration 002: subtitles + subtitle_segments tables
CREATE TABLE IF NOT EXISTS subtitles (
    id            TEXT NOT NULL PRIMARY KEY,
    video_id      TEXT NOT NULL,
    language_code TEXT NOT NULL,
    source        TEXT NOT NULL CHECK (source IN ('whisper', 'youtube', 'file', 'manual')),
    file_path     TEXT,
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (video_id) REFERENCES videos (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_subtitles_video_id ON subtitles (video_id);

CREATE TABLE IF NOT EXISTS subtitle_segments (
    id              TEXT    NOT NULL PRIMARY KEY,
    subtitle_id     TEXT    NOT NULL,
    segment_index   INTEGER NOT NULL,
    start_time      REAL    NOT NULL,
    end_time        REAL    NOT NULL,
    text            TEXT    NOT NULL,
    translation     TEXT,
    FOREIGN KEY (subtitle_id) REFERENCES subtitles (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_segments_subtitle_start
    ON subtitle_segments (subtitle_id, start_time);

CREATE INDEX IF NOT EXISTS idx_segments_subtitle_index
    ON subtitle_segments (subtitle_id, segment_index);
