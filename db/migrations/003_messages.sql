-- Migration 3: one row per message, each pointing at its chat (one chat, many messages).
-- who is who said it, for example me or friday. created_at says when.
CREATE TABLE messages (
    id         INTEGER PRIMARY KEY,
    chat_id    INTEGER NOT NULL REFERENCES chats(id),
    who        TEXT NOT NULL,
    text       TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)