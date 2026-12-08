-- Week 8: every task now belongs to one person. Tasks made before this migration have no owner (NULL),
-- so nobody sees them in /api/tasks. Your Week 7 tasks table needs id, title and done columns.
ALTER TABLE tasks ADD COLUMN user_id INTEGER REFERENCES users(id)
