"""Adds demo links with 30 days of clicks. Safe to run twice."""
import os
import random
import time

from app import config
from app.db import Database
from app.repository import CodeTaken, LinkRepository

DEMO = [
    ("react-docs", "https://react.dev/learn", "React: Quick Start", "Introduction to components, props and state.", 40),
    ("fastapi", "https://fastapi.tiangolo.com/", "FastAPI", "A Python web framework for building APIs.", 22),
    ("sqlite-wal", "https://sqlite.org/wal.html", "Write-Ahead Logging", "How SQLite lets readers and a writer work at once.", 9),
]


def main() -> None:
    repo = LinkRepository(Database(os.getenv("DATABASE_PATH", str(config.ROOT / "links.db"))))
    rng = random.Random(7)
    now = int(time.time())
    for code, url, title, summary, daily in DEMO:
        try:
            link = repo.insert(code, url, now - 30 * 86400)
        except CodeTaken:
            continue
        repo.set_meta(link["id"], "ready", title, summary, "page")
        counts = {}
        for day in range(30):
            at = (now - day * 86400) // 900 * 900
            counts[(link["id"], at)] = max(1, int(daily * rng.uniform(0.4, 1.6)))
        repo.add_clicks(counts)
    print("Demo data ready.")


if __name__ == "__main__":
    main()
