import os 
import sqlite3

from datetime import UTC, datetime
from pathlib import Path 

DEFAULT_DATA_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(DEFAULT_DATA_DIR)))
DATA_DIR.mkdir(parents=True, exist_ok=True)
SETTINGS_DB_PATH = DATA_DIR / "settings.db"

def get_connection():
    connection  = sqlite3.connect(SETTINGS_DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection

def initialize_database():
    connection = get_connection()
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS settings(
            setting_key TEXT PRIMARY KEY,
            setting_value TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    connection.commit()
    connection.close()
def save_setting(setting_key,setting_value):
    now=datetime.now(UTC).isoformat()
    connection = get_connection()
    connection.execute(
        """
        INSERT INTO settings (
            setting_key,
            setting_value,
            updated_at
        )
        VALUES (?, ?, ?)
        ON CONFLICT(setting_key) DO UPDATE SET
            setting_value = excluded.setting_value,
            updated_at = excluded.updated_at
        """,
        (
            setting_key,
            setting_value,
            now,
        ),
    )
    connection.commit()
    connection.close()
def get_setting(setting_key):
    connection = get_connection()
    cursor = connection.execute(
        """
        SELECT setting_value 
        FROM settings 
        WHERE setting_key = ?
        """, (setting_key,),
    )
    row=cursor.fetchone()
    connection.close()
    if not row:
        return None 
    return row["setting_value"]