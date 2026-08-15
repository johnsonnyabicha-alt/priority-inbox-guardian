import os 
import sqlite3
from datetime import UTC, datetime
from pathlib import Path


DEFAULT_DATA_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(DEFAULT_DATA_DIR)))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "drafts.db"

VALID_STATUSES = {
    "pending",
    "approved",
    "cancelled",
    "sent",
}


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = get_connection()

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS drafts (
            draft_id INTEGER PRIMARY KEY AUTOINCREMENT,
            email_id INTEGER NOT NULL UNIQUE,
            draft_text TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            approved_at TEXT,
            sent_at TEXT
        )
        """
    )

    connection.commit()
    connection.close()


def save_draft(email_id, draft_text):
    now = datetime.now(UTC).isoformat()
    connection = get_connection()

    connection.execute(
        """
        INSERT INTO drafts (
            email_id,
            draft_text,
            status,
            created_at,
            updated_at
        )
        VALUES (?, ?, 'pending', ?, ?)
        ON CONFLICT(email_id) DO UPDATE SET
            draft_text = excluded.draft_text,
            status = 'pending',
            updated_at = excluded.updated_at,
            approved_at = NULL,
            sent_at = NULL
        """,
        (email_id, draft_text, now, now),
    )

    connection.commit()
    connection.close()


def get_draft(email_id):
    connection = get_connection()

    row = connection.execute(
        """
        SELECT *
        FROM drafts
        WHERE email_id = ?
        """,
        (email_id,),
    ).fetchone()

    connection.close()
    return dict(row) if row else None


def update_draft_status(email_id, status):
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid draft status: {status}")

    now = datetime.now(UTC).isoformat()
    connection = get_connection()

    if status == "approved":
        cursor = connection.execute(
            """
            UPDATE drafts
            SET status = ?, updated_at = ?, approved_at = ?
            WHERE email_id = ?
            """,
            (status, now, now, email_id),
        )
    elif status == "sent":
        cursor = connection.execute(
            """
            UPDATE drafts
            SET status = ?, updated_at = ?, sent_at = ?
            WHERE email_id = ?
            """,
            (status, now, now, email_id),
        )
    else:
        cursor = connection.execute(
            """
            UPDATE drafts
            SET status = ?, updated_at = ?
            WHERE email_id = ?
            """,
            (status, now, email_id),
        )

    connection.commit()
    updated = cursor.rowcount > 0
    connection.close()

    return updated