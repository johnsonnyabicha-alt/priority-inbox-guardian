import os
import sqlite3
from pathlib import Path 
DEFAULT_DATA_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(DEFAULT_DATA_DIR)))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "deadline.db"
from datetime import UTC, datetime

def get_connection():
    return sqlite3.connect(DB_PATH)
def initialize_database():
    con = get_connection()
    cur = con.cursor() 
    cur.execute(""" CREATE TABLE IF NOT EXISTS deadlines (
        task_id INTEGER PRIMARY KEY AUTOINCREMENT,     
        email_id INTEGER NOT NULL,
        task_description TEXT NOT NULL,
        due_date TEXT NOT NULL,
        remind_at TEXT NOT NULL,
        current_tag TEXT NOT NULL,
        status TEXT NOT NULL,
        reminder_sent_at TEXT
        )
        """)# foreign key relationship 
    cur.execute(
        "PRAGMA table_info(deadlines)"
    )
    columns = {row[1] for row in cur.fetchall()}
    if "reminder_sent_at" not in columns:
        cur.execute(
            """
            ALTER TABLE deadlines
            ADD COLUMN reminder_sent_at TEXT
            """
        )
    con.commit()
    con.close()
def list_due_reminders(current_date):
    con = get_connection()
    cur = con.cursor()

    cur.execute(
        """
        SELECT
            task_id,
            email_id,
            task_description,
            due_date,
            remind_at
        FROM deadlines
        WHERE status = 'pending'
        AND reminder_sent_at IS NULL
        AND remind_at <= ?
        ORDER BY due_date ASC
        """,
        (current_date,),
    )

    rows = cur.fetchall()
    con.close()

    return rows
def mark_reminder_sent(task_id):
    now = datetime.now(UTC).isoformat()
    con = get_connection()

    cursor = con.execute(
        """
        UPDATE deadlines
        SET reminder_sent_at = ?
        WHERE task_id = ?
        AND reminder_sent_at IS NULL
        """,
        (now, task_id),
    )

    con.commit()
    updated = cursor.rowcount > 0
    con.close()

    return updated
def save_deadline(
    email_id, 
    task_description,
    due_date,
    remind_at, 
    current_tag,
    status
):
    con = get_connection()
    cur = con.cursor()
    cur.execute(""" INSERT INTO deadlines(
        email_id,
        task_description,
        due_date,
        remind_at, 
        current_tag,
        status) VALUES(?,?,?,?,?,?)""", 
        (
            email_id,
            task_description,
            due_date,
            remind_at,
            current_tag,
            status
        )
        )
    task_id = cur.lastrowid
    con.commit()
    con.close()
    return task_id
def get_deadline(task_id):
    con = get_connection()
    cur = con.cursor()
    cur.execute(""" SELECT * FROM deadlines WHERE task_id = ? """, (task_id,))
    row = cur.fetchall()
    con.close()
    return row 
def list_upcoming_deadlines(limit = 10):
    con = get_connection()
    cur = con.cursor()
    cur.execute("""
                SELECT email_id, task_description, due_date, remind_at
                FROM deadlines
                WHERE status = 'pending'
                ORDER BY due_date ASC
                LIMIT ?
                """, (limit,)
                )
    rows = cur.fetchall()
    con.close()
    return rows

if __name__ == '__main__':
    initialize_database()
    print(list_upcoming_deadlines())