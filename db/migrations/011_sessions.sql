-- Week 8: the wristbands. One row per signed-in browser: a long random token, whose it is, and when it ends.
CREATE TABLE sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    expires_at REAL NOT NULL
)
