-- Migration 1: FRIDAY's tasks. A worked example: one statement per file, numbered, never edited after it has run
-- (Week 7, deck 3: migrations and migration-files). done is 0 for not done and 1 for done.
CREATE TABLE tasks (
    id         INTEGER PRIMARY KEY,
    title      TEXT NOT NULL,
    done       INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
