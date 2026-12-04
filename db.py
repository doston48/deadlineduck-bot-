import sqlite3
from datetime import datetime

DB_NAME = "deadlines.db"

def init_db():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            task TEXT NOT NULL,
            due_date TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            reminder_time TEXT DEFAULT NULL
        )
    """)
    conn.commit()
    conn.close()

def add_task(user_id: int, subject: str, task: str, due_date: str):
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO tasks (user_id, subject, task, due_date)
        VALUES (?, ?, ?, ?)
    """, (user_id, subject, task, due_date))
    conn.commit()
    conn.close()

def get_user_tasks(user_id: int):
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, subject, task, due_date
        FROM tasks
        WHERE user_id = ?
    """, (user_id,))
    rows = cursor.fetchall()
    conn.close()
    
    tasks = [dict(row) for row in rows]
    
    def parse_date(t):
        try:
            return datetime.strptime(t["due_date"], "%d.%m")
        except ValueError:
            return datetime.max

    tasks.sort(key=parse_date)
    return tasks

def get_task(task_id: int, user_id: int):
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, subject, task, due_date
        FROM tasks
        WHERE id = ? AND user_id = ?
    """, (task_id, user_id))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def delete_task(task_id: int, user_id: int):
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute("""
        DELETE FROM tasks
        WHERE id = ? AND user_id = ?
    """, (task_id, user_id))
    conn.commit()
    conn.close()

def set_user_reminder(user_id: int, reminder_time: str):
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO users (user_id, reminder_time)
        VALUES (?, ?)
        ON CONFLICT(user_id) DO UPDATE SET reminder_time = excluded.reminder_time
    """, (user_id, reminder_time))
    conn.commit()
    conn.close()

def get_user_reminder(user_id: int):
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT reminder_time FROM users WHERE user_id = ?
    """, (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row and row[0] else None

def get_all_users_with_reminders():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT user_id, reminder_time FROM users WHERE reminder_time IS NOT NULL
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows
