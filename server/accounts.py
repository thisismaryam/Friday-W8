"""The SQL for people, wristbands and each person's tasks. Every value goes in through a ? placeholder (Week 7,
deck s2-w7-d4), and every task query names the signed-in person: WHERE user_id = ? (deck s2-w8-d4, recall whose-tasks).

Each function below takes an open connection, db, from open_db(). A connection stays inside the route (or tool)
that opened it, and is closed there: sqlite3 refuses to cross threads, and FastAPI runs routes on other threads
(Week 7, m3).
"""
import os
import sqlite3
import time

import friday_db   # your Week 7 module, copied into the top folder of this repo (README, step 1)


def open_db():
    """A fresh connection to FRIDAY's database, migrated to the newest version. Close it when you're done.

    The file is FRIDAY_DB when that variable is set (the tests use a temporary file), else friday.db.
    """
    db = friday_db.connect(os.environ.get("FRIDAY_DB", "friday.db"))
    friday_db.migrate(db)
    return db


def add_user(db, name, password_hash):
    """The new person's id, or None when someone already has that name."""
    try:
        with db:
            cur = db.execute("INSERT INTO users (name, password_hash) VALUES (?, ?)", (name, password_hash))
    except sqlite3.IntegrityError:  # the UNIQUE rule on users.name said no
        return None
    return cur.lastrowid


def find_user(db, name):
    """(id, name, password_hash), or None when nobody has that name."""
    return db.execute("SELECT id, name, password_hash FROM users WHERE name = ?", (name,)).fetchone()


def add_session(db, token, user_id, days):
    with db:
        db.execute("INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)",
                   (token, user_id, time.time() + days * 86400))


def session_user(db, token):
    """(id, name) of the wristband's owner, or None when the token is unknown or has expired."""
    return db.execute(
        "SELECT users.id, users.name FROM sessions JOIN users ON users.id = sessions.user_id "
        "WHERE sessions.token = ? AND sessions.expires_at > ?", (token, time.time())).fetchone()


def end_session(db, token):
    with db:
        db.execute("DELETE FROM sessions WHERE token = ?", (token,))


def task_dict(row):
    return {"id": row[0], "title": row[1], "done": bool(row[2])}


def add_task(db, user_id, title):
    with db:
        cur = db.execute("INSERT INTO tasks (title, done, user_id) VALUES (?, 0, ?)", (title, user_id))
    return {"id": cur.lastrowid, "title": title, "done": False}


def list_tasks(db, user_id):
    """Only this person's tasks. The worked example for TODO 5 below."""
    rows = db.execute("SELECT id, title, done FROM tasks WHERE user_id = ? ORDER BY id", (user_id,)).fetchall()
    return [task_dict(r) for r in rows]


def finish_task(db, user_id, task_id):
    """Marks one of this person's tasks done and returns it, or returns None when it isn't theirs or doesn't exist."""
    # TODO 5 (deck s2-w8-d4, recall whose-tasks; deck s2-w7-d5, lab double-booking for rowcount):
    #   one UPDATE that names both the task and its owner, so another person's task simply isn't found:
    #       UPDATE tasks SET done = 1 WHERE id = ? AND user_id = ?
    #   Run it inside `with db:`. cur.rowcount is 0 when no row matched: return None then.
    #   Otherwise return {"id": task_id, "done": True}.
    with db:
        cur = db.execute("UPDATE tasks SET done = 1 WHERE id = ? AND user_id = ?", (task_id, user_id))
    if cur.rowcount == 0:
        return None
    return {"id": task_id, "done": True}
