-- Migration 004: user_vocabulary table
CREATE TABLE IF NOT EXISTS user_vocabulary (
    id               TEXT    NOT NULL PRIMARY KEY,
    word_id          TEXT    NOT NULL,
    video_id         TEXT,
    segment_id       TEXT,
    status           TEXT    NOT NULL DEFAULT 'new'
                             CHECK (status IN ('new', 'learning', 'reviewing', 'mastered')),
    notes            TEXT,
    saved_at         TEXT    NOT NULL DEFAULT (datetime('now')),
    last_reviewed_at TEXT,
    review_count     INTEGER NOT NULL DEFAULT 0,
    ease_factor      REAL    NOT NULL DEFAULT 2.5,
    interval_days    INTEGER NOT NULL DEFAULT 1,
    next_review_at   TEXT,
    FOREIGN KEY (word_id)    REFERENCES words             (id) ON DELETE CASCADE,
    FOREIGN KEY (video_id)   REFERENCES videos            (id) ON DELETE SET NULL,
    FOREIGN KEY (segment_id) REFERENCES subtitle_segments (id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_vocab_word_id     ON user_vocabulary (word_id);
CREATE INDEX IF NOT EXISTS idx_vocab_status      ON user_vocabulary (status);
CREATE INDEX IF NOT EXISTS idx_vocab_next_review ON user_vocabulary (next_review_at);
CREATE INDEX IF NOT EXISTS idx_vocab_video_id    ON user_vocabulary (video_id);
