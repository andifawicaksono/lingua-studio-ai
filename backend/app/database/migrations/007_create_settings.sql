-- Migration 007: settings key-value table + default values
CREATE TABLE IF NOT EXISTS settings (
    key        TEXT NOT NULL PRIMARY KEY,
    value      TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

INSERT OR IGNORE INTO settings (key, value) VALUES
    ('theme',                    'dark'),
    ('ui_language',              'id'),
    ('default_target_language',  'en'),
    ('playback_speed',           '1.0'),
    ('subtitle_font_size',       '16'),
    ('subtitle_position',        'bottom'),
    ('ai_provider',              'none'),
    ('whisper_model',            'base'),
    ('auto_pause_on_click',      'true'),
    ('daily_goal_minutes',       '30');
