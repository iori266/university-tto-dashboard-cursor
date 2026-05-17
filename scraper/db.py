"""SQLite storage for scraped TTO records."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "tto.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    university_id TEXT NOT NULL,
    university_name TEXT NOT NULL,
    region TEXT,
    category TEXT NOT NULL,
    feed_label TEXT,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    published_at TEXT,
    summary TEXT,
    scraped_at TEXT NOT NULL,
    UNIQUE(university_id, url)
);

CREATE INDEX IF NOT EXISTS idx_records_university ON records(university_id);
CREATE INDEX IF NOT EXISTS idx_records_category ON records(category);
CREATE INDEX IF NOT EXISTS idx_records_published ON records(published_at);
"""


def ensure_db() -> Path:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()
    return DB_PATH


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def upsert_records(rows: list[dict[str, Any]]) -> int:
    if not rows:
        return 0
    now = datetime.now(timezone.utc).isoformat()
    inserted = 0
    with connect() as conn:
        for row in rows:
            cur = conn.execute(
                """
                INSERT INTO records (
                    university_id, university_name, region, category,
                    feed_label, title, url, published_at, summary, scraped_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(university_id, url) DO UPDATE SET
                    title=excluded.title,
                    published_at=excluded.published_at,
                    summary=excluded.summary,
                    scraped_at=excluded.scraped_at,
                    feed_label=excluded.feed_label
                """,
                (
                    row["university_id"],
                    row["university_name"],
                    row.get("region"),
                    row["category"],
                    row.get("feed_label"),
                    row["title"],
                    row["url"],
                    row.get("published_at"),
                    row.get("summary"),
                    now,
                ),
            )
            if cur.rowcount:
                inserted += 1
    return inserted


def count_records() -> int:
    with connect() as conn:
        return conn.execute("SELECT COUNT(*) FROM records").fetchone()[0]


def clear_all() -> None:
    with connect() as conn:
        conn.execute("DELETE FROM records")
