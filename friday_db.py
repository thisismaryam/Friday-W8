"""FRIDAY's memory: tasks and chats in one SQLite file, friday.db, that survives a restart.

Run the tests:   python -m pytest      (python3 -m pytest on a Mac or Linux)

Our checker calls these functions by name, on a database file of its own, so keep their names and inputs:
connect(path), migrate(db), add_task(db, title), list_tasks(db, done=None), add_chat(db),
add_message(db, chat_id, who, text), last_messages(db, chat_id, n=20). start_chat is a helper for your server.

Every value from a user travels through a ? placeholder, never glued in with an f-string, + or %.
The one exception is the PRAGMA user_version line: SQLite's PRAGMA can't take a ?, so migrate writes
it with an f-string, using a number taken from our own migration file name, never from a user.
"""
import sqlite3
from pathlib import Path

# The migrations folder, next to this file, so it works from any folder and in our checker's.
MIGRATIONS = Path(__file__).parent / "db" / "migrations"


def connect(path):
    """Opens (or creates) the database file at path and returns the connection."""
    db = sqlite3.connect(path)
    # Foreign keys are off by default in SQLite; turn them on for every connection, first thing.
    db.execute("PRAGMA foreign_keys = ON")
    return db


def version(db):
    """The number of the last migration this database ran (a brand-new database says 0). Given, as in the lab."""
    return db.execute("PRAGMA user_version").fetchone()[0]


def migrate(db):
    """Runs every db/migrations/*.sql file newer than version(db), in number order, once each."""
    pairs = []
    for path in MIGRATIONS.glob("*.sql"):
        number = int(path.name.split("_")[0])
        pairs.append((number, path))
    for number, path in sorted(pairs):
        if number <= version(db):
            continue
        with db:
            db.execute("BEGIN")
            db.execute(path.read_text())
            db.execute(f"PRAGMA user_version = {int(number)}")


def add_task(db, title):
    """Saves a new task (not done yet) and returns its id."""
    with db:
        cursor = db.execute("INSERT INTO tasks (title) VALUES (?)", (title,))
        return cursor.lastrowid


def list_tasks(db, done=None):
    """Every task, oldest first, as dicts like {"id": 1, "title": "buy milk", "done": False}.
    With done=True or done=False, only those tasks."""
    if done is None:
        rows = db.execute("SELECT id, title, done FROM tasks ORDER BY id").fetchall()
    else:
        rows = db.execute(
            "SELECT id, title, done FROM tasks WHERE done = ? ORDER BY id", (int(done),)
        ).fetchall()
    tasks = []
    for row in rows:
        tasks.append({"id": row[0], "title": row[1], "done": row[2] == 1})
    return tasks


def add_chat(db):
    """Starts a new chat and returns its id."""
    with db:
        cursor = db.execute("INSERT INTO chats DEFAULT VALUES")
        return cursor.lastrowid


def add_message(db, chat_id, who, text):
    """Saves one message in a chat. who is who said it, for example "me" or "friday". Returns its id."""
    with db:
        cursor = db.execute(
            "INSERT INTO messages (chat_id, who, text) VALUES (?, ?, ?)", (chat_id, who, text)
        )
        return cursor.lastrowid


def last_messages(db, chat_id, n=20):
    """The last n messages of one chat, oldest first, as dicts like {"who": "me", "text": "hi", "at": "..."}."""
    rows = db.execute(
        "SELECT who, text, created_at FROM messages WHERE chat_id = ? ORDER BY id DESC LIMIT ?",
        (chat_id, n),
    ).fetchall()
    rows.reverse()
    messages = []
    for row in rows:
        messages.append({"who": row[0], "text": row[1], "at": row[2]})
    return messages


def start_chat(db, who, text):
    """Starts a chat with its first message, both saved or neither (one transaction). Returns the chat's id."""
    with db:
        cursor = db.execute("INSERT INTO chats DEFAULT VALUES")
        chat_id = cursor.lastrowid
        db.execute(
            "INSERT INTO messages (chat_id, who, text) VALUES (?, ?, ?)", (chat_id, who, text)
        )
        return chat_id