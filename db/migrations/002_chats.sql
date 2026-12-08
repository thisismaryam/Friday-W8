-- Migration 2: one row per chat. Its messages get their own table in migration 3 (Week 7, deck 3: one-to-many).
-- CURRENT_TIMESTAMP fills in the date and time the row was saved, as text like 2026-11-16 09:30:00.
CREATE TABLE chats (
    id         INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
