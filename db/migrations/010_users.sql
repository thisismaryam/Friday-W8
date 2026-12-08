-- Week 8: people who may sign in. Your Week 7 migrations (001_tasks.sql, 002_chats.sql ...) come first;
-- your migrate() runs these after them, in number order, once each. One statement per file.
-- password_hash holds "salt_hex$hash_hex" from server/auth.py, never the password itself.
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
)
