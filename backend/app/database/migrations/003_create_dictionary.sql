-- Migration 003: words table + FTS5 virtual table + sync triggers
CREATE TABLE IF NOT EXISTS words (
    id               TEXT NOT NULL PRIMARY KEY,
    word             TEXT NOT NULL,
    language_code    TEXT NOT NULL,
    reading          TEXT,
    pronunciation_ipa TEXT,
    word_class       TEXT,
    definition       TEXT,
    examples         TEXT,   -- JSON array of strings
    synonyms         TEXT,   -- JSON array of strings
    antonyms         TEXT,   -- JSON array of strings
    cefr_level       TEXT,
    grammar_notes    TEXT,
    usage_context    TEXT,
    ai_provider      TEXT,
    created_at       TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (word, language_code)
);

CREATE INDEX IF NOT EXISTS idx_words_language ON words (language_code);
CREATE INDEX IF NOT EXISTS idx_words_cefr     ON words (cefr_level);

-- FTS5 virtual table backed by the 'words' content table
CREATE VIRTUAL TABLE IF NOT EXISTS words_fts USING fts5 (
    word,
    definition,
    examples,
    content     = 'words',
    content_rowid = 'rowid',
    tokenize    = 'unicode61'
);

-- Keep words_fts in sync with words
CREATE TRIGGER IF NOT EXISTS words_fts_ai
AFTER INSERT ON words BEGIN
    INSERT INTO words_fts (rowid, word, definition, examples)
    VALUES (new.rowid, new.word, new.definition, new.examples);
END;

CREATE TRIGGER IF NOT EXISTS words_fts_au
AFTER UPDATE ON words BEGIN
    INSERT INTO words_fts (words_fts, rowid, word, definition, examples)
    VALUES ('delete', old.rowid, old.word, old.definition, old.examples);
    INSERT INTO words_fts (rowid, word, definition, examples)
    VALUES (new.rowid, new.word, new.definition, new.examples);
END;

CREATE TRIGGER IF NOT EXISTS words_fts_ad
AFTER DELETE ON words BEGIN
    INSERT INTO words_fts (words_fts, rowid, word, definition, examples)
    VALUES ('delete', old.rowid, old.word, old.definition, old.examples);
END;
