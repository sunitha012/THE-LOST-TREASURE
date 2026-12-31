-- THE LOST TREASURE — SQLite Schema (Version 1)
-- Enforces foreign keys, clean normalization, and independent save slots.

CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS players (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS save_slots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    player_id INTEGER NOT NULL,
    slot_number INTEGER NOT NULL UNIQUE,
    label TEXT NOT NULL,
    mode TEXT NOT NULL CHECK (mode IN ('learning', 'challenge')),
    current_level_id INTEGER NOT NULL DEFAULT 1,
    total_score INTEGER NOT NULL DEFAULT 0,
    streak INTEGER NOT NULL DEFAULT 0,
    best_streak INTEGER NOT NULL DEFAULT 0,
    total_hints_used INTEGER NOT NULL DEFAULT 0,
    total_time_sec INTEGER NOT NULL DEFAULT 0,
    ending_id TEXT,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (player_id) REFERENCES players(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS level_progress (
    save_id INTEGER NOT NULL,
    level_id INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('locked', 'unlocked', 'in_progress', 'completed')),
    -- JSON dict mapping digit index "0".."4" -> "locked" | "solved" | "bypassed"
    lock_digits_json TEXT NOT NULL DEFAULT '{}',
    -- JSON dict mapping digit index "0".."4" -> actual digit character
    lock_codes_json TEXT NOT NULL DEFAULT '{}',
    -- JSON dict mapping digit index "0".."4" -> failed attempts count
    digit_attempts_json TEXT NOT NULL DEFAULT '{}',
    hints_used INTEGER NOT NULL DEFAULT 0,
    skips_used INTEGER NOT NULL DEFAULT 0,
    completed_at TEXT,
    PRIMARY KEY (save_id, level_id),
    FOREIGN KEY (save_id) REFERENCES save_slots(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS collected_clues (
    save_id INTEGER NOT NULL,
    clue_id TEXT NOT NULL,
    level_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    is_critical INTEGER NOT NULL DEFAULT 0,
    collected_at TEXT NOT NULL,
    PRIMARY KEY (save_id, clue_id),
    FOREIGN KEY (save_id) REFERENCES save_slots(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS inventory_items (
    save_id INTEGER NOT NULL,
    item_id TEXT NOT NULL,
    level_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    icon_key TEXT NOT NULL DEFAULT 'item_default',
    acquired_at TEXT NOT NULL,
    PRIMARY KEY (save_id, item_id),
    FOREIGN KEY (save_id) REFERENCES save_slots(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS player_decisions (
    save_id INTEGER NOT NULL,
    decision_key TEXT NOT NULL,
    decision_value TEXT NOT NULL,
    level_id INTEGER NOT NULL,
    decided_at TEXT NOT NULL,
    PRIMARY KEY (save_id, decision_key),
    FOREIGN KEY (save_id) REFERENCES save_slots(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS questions (
    id TEXT PRIMARY KEY,
    level_id INTEGER,  -- NULL means pooled/reusable across levels
    slot_index INTEGER, -- 0..4 for story/default fixed ordering
    category TEXT NOT NULL,
    format TEXT NOT NULL,
    difficulty INTEGER NOT NULL CHECK (difficulty BETWEEN 1 AND 5),
    is_story_fixed INTEGER NOT NULL DEFAULT 0,
    prompt TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    hint TEXT NOT NULL,
    explanation TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS question_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    save_id INTEGER NOT NULL,
    question_id TEXT NOT NULL,
    level_id INTEGER NOT NULL,
    category TEXT NOT NULL,
    submitted_answer TEXT,
    is_correct INTEGER NOT NULL,
    was_skipped INTEGER NOT NULL DEFAULT 0,
    hints_used INTEGER NOT NULL DEFAULT 0,
    time_spent_sec REAL NOT NULL DEFAULT 0.0,
    points_awarded INTEGER NOT NULL DEFAULT 0,
    attempted_at TEXT NOT NULL,
    FOREIGN KEY (save_id) REFERENCES save_slots(id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS player_achievements (
    save_id INTEGER NOT NULL,
    achievement_id TEXT NOT NULL,
    unlocked_at TEXT NOT NULL,
    PRIMARY KEY (save_id, achievement_id),
    FOREIGN KEY (save_id) REFERENCES save_slots(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_questions_level ON questions(level_id, slot_index);
CREATE INDEX IF NOT EXISTS idx_attempts_save ON question_attempts(save_id, question_id);
CREATE INDEX IF NOT EXISTS idx_attempts_save_level ON question_attempts(save_id, level_id);
