import sqlite3
from datetime import datetime

DB_NAME = "assistant.db"


def connect():
    return sqlite3.connect(DB_NAME)


def init_db():
    conn = connect()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        full_name TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        text TEXT,
        remind_at INTEGER,
        status TEXT,
        created_at TEXT
    )
    """)

    conn.commit()
    conn.close()


# ---------- USERS ----------
def save_user(user_id, full_name):
    conn = connect()
    cur = conn.cursor()
    cur.execute(
        "INSERT OR REPLACE INTO users VALUES (?, ?)",
        (user_id, full_name)
    )
    conn.commit()
    conn.close()


def get_user(user_id):
    conn = connect()
    cur = conn.cursor()
    cur.execute("SELECT full_name FROM users WHERE user_id=?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------- TASKS ----------
def add_task(user_id, text, remind_at):
    conn = connect()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO tasks (user_id, text, remind_at, status, created_at)
        VALUES (?, ?, ?, 'pending', ?)
    """, (user_id, text, remind_at, datetime.now().isoformat()))
    conn.commit()
    conn.close()


def get_tasks(user_id):
    conn = connect()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, text, status FROM tasks
        WHERE user_id=?
        ORDER BY id DESC
    """, (user_id,))
    rows = cur.fetchall()
    conn.close()
    return rows


def get_due_tasks(now):
    conn = connect()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, user_id, text FROM tasks
        WHERE status='pending' AND remind_at<=?
    """, (now,))
    rows = cur.fetchall()
    conn.close()
    return rows


def mark_done(task_id):
    conn = connect()
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET status='done' WHERE id=?", (task_id,))
    conn.commit()
    conn.close()


def stats(user_id):
    conn = connect()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM tasks WHERE user_id=?", (user_id,))
    total = cur.fetchone()[0]

    cur.execute(
        "SELECT COUNT(*) FROM tasks WHERE user_id=? AND status='done'",
        (user_id,)
    )
    done = cur.fetchone()[0]

    conn.close()
    return total, done