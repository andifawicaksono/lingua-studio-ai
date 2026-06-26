-- Migration 005: flashcard_decks + flashcards tables
CREATE TABLE IF NOT EXISTS flashcard_decks (
    id            TEXT    NOT NULL PRIMARY KEY,
    name          TEXT    NOT NULL,
    description   TEXT,
    language_code TEXT    NOT NULL,
    card_count    INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS flashcards (
    id            TEXT NOT NULL PRIMARY KEY,
    deck_id       TEXT NOT NULL,
    vocabulary_id TEXT,
    front         TEXT NOT NULL,
    back          TEXT NOT NULL,
    example       TEXT,
    audio_path    TEXT,
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (deck_id)       REFERENCES flashcard_decks (id) ON DELETE CASCADE,
    FOREIGN KEY (vocabulary_id) REFERENCES user_vocabulary (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_flashcards_deck_id       ON flashcards (deck_id);
CREATE INDEX IF NOT EXISTS idx_flashcards_vocabulary_id ON flashcards (vocabulary_id);
