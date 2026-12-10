"""All SQL lives here."""
import sqlite3

from .db import Database


class CodeTaken(Exception):
    pass


class LinkRepository:
    def __init__(self, db: Database):
        self.db = db

    def insert(self, code: str, url: str, created_at: int) -> dict:
        try:
            with self.db.connect() as conn:
                row = conn.execute(
                    "INSERT INTO links (code, url, created_at) VALUES (?, ?, ?) RETURNING *",
                    (code, url, created_at),
                ).fetchone()
                return dict(row)
        except sqlite3.IntegrityError as exc:
            if "links.code" in str(exc):
                raise CodeTaken(code) from exc
            raise

    def get(self, code: str) -> dict | None:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM links WHERE code = ?", (code,)).fetchone()
            return dict(row) if row else None

    def list_page(self, limit: int, offset: int) -> tuple[list[dict], int, int]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM links ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
            total, clicks = conn.execute("SELECT COUNT(*), COALESCE(SUM(clicks), 0) FROM links").fetchone()
            return [dict(r) for r in rows], total, clicks

    def buckets_since(self, link_id: int, since: int) -> list[tuple[int, int]]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT bucket, clicks FROM click_buckets WHERE link_id = ? AND bucket >= ?",
                (link_id, since),
            ).fetchall()
            return [(r["bucket"], r["clicks"]) for r in rows]

    def add_clicks(self, counts: dict[tuple[int, int], int]) -> None:
        """counts maps (link_id, bucket) to clicks. One transaction for the whole batch."""
        with self.db.connect() as conn:
            conn.executemany(
                """INSERT INTO click_buckets (link_id, bucket, clicks) VALUES (?, ?, ?)
                   ON CONFLICT (link_id, bucket) DO UPDATE SET clicks = clicks + excluded.clicks""",
                [(link_id, bucket, n) for (link_id, bucket), n in counts.items()],
            )
            conn.executemany(
                "UPDATE links SET clicks = clicks + ? WHERE id = ?",
                [(n, link_id) for (link_id, _), n in counts.items()],
            )

    def set_meta(self, link_id: int, status: str, title=None, summary=None, source=None) -> None:
        with self.db.connect() as conn:
            conn.execute(
                "UPDATE links SET meta_status = ?, title = ?, summary = ?, meta_source = ? WHERE id = ?",
                (status, title, summary, source, link_id),
            )

    def pending_meta(self) -> list[dict]:
        with self.db.connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM links WHERE meta_status = 'pending'")]
