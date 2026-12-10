import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS links (
    id          INTEGER PRIMARY KEY,
    code        TEXT    NOT NULL UNIQUE CHECK (length(code) BETWEEN 3 AND 32),
    url         TEXT    NOT NULL CHECK (length(url) <= 2048),
    created_at  INTEGER NOT NULL,
    clicks      INTEGER NOT NULL DEFAULT 0 CHECK (clicks >= 0),
    title       TEXT,
    summary     TEXT,
    meta_status TEXT    NOT NULL DEFAULT 'pending'
                CHECK (meta_status IN ('pending', 'ready', 'failed')),
    meta_source TEXT    CHECK (meta_source IN ('ai', 'page'))
);
CREATE INDEX IF NOT EXISTS links_created ON links (created_at DESC);

-- Clicks are stored as counts per 15 minutes, so the table grows with time,
-- not with traffic, and any timezone (including +05:30) can be grouped into days.
CREATE TABLE IF NOT EXISTS click_buckets (
    link_id INTEGER NOT NULL REFERENCES links(id) ON DELETE CASCADE,
    bucket  INTEGER NOT NULL,
    clicks  INTEGER NOT NULL CHECK (clicks > 0),
    PRIMARY KEY (link_id, bucket)
) WITHOUT ROWID;
"""


class Database:
    def __init__(self, path: str):
        self.path = path
        with self.connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL")  # readers do not block the writer
            conn.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.path, timeout=5)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            with conn:  # commit on success, roll back on error
                yield conn
        finally:
            conn.close()
