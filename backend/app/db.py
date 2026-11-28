import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "media_play.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    folder_path TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS videos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    file_path TEXT NOT NULL,
    title TEXT NOT NULL,
    order_index INTEGER NOT NULL,
    duration_sec REAL,
    status TEXT NOT NULL DEFAULT 'pendente',
    error TEXT
);

CREATE TABLE IF NOT EXISTS segments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id INTEGER NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    idx INTEGER NOT NULL,
    start_sec REAL NOT NULL,
    end_sec REAL NOT NULL,
    text_en TEXT NOT NULL,
    text_pt TEXT
);

CREATE TABLE IF NOT EXISTS progress (
    video_id INTEGER PRIMARY KEY REFERENCES videos(id) ON DELETE CASCADE,
    position_sec REAL NOT NULL DEFAULT 0,
    completed INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.executescript(SCHEMA)
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(videos)")}
        if "dub_status" not in columns:
            conn.execute("ALTER TABLE videos ADD COLUMN dub_status TEXT")
        if "dub_error" not in columns:
            conn.execute("ALTER TABLE videos ADD COLUMN dub_error TEXT")
        if "dub_progress_current" not in columns:
            conn.execute("ALTER TABLE videos ADD COLUMN dub_progress_current INTEGER")
        if "dub_progress_total" not in columns:
            conn.execute("ALTER TABLE videos ADD COLUMN dub_progress_total INTEGER")
        if "dub_started_at" not in columns:
            conn.execute("ALTER TABLE videos ADD COLUMN dub_started_at TEXT")
        if "section" not in columns:
            conn.execute("ALTER TABLE videos ADD COLUMN section TEXT NOT NULL DEFAULT ''")
