"""Business rules: validation, code generation, analytics."""
import re
import secrets
import string
import time
from datetime import date, datetime, timedelta
from functools import lru_cache
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from .repository import CodeTaken, LinkRepository

ALPHABET = string.ascii_letters + string.digits
CODE_LENGTH = 7
ALIAS = re.compile(r"[A-Za-z0-9_-]{3,32}")
RESERVED = {"api", "assets", "links", "docs", "redoc", "health", "static", "favicon"}


class InvalidInput(Exception):
    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field, self.message = field, message


class NotFound(Exception):
    pass


def random_code() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))


def validate_url(raw: str, own_host: str) -> str:
    url = raw.strip()
    if url and "://" not in url:
        url = "https://" + url
    bad = InvalidInput("url", "Enter a full web address, like https://example.com/page")
    if not url or len(url) > 2048 or any(c.isspace() or ord(c) < 32 for c in url):
        raise bad
    try:
        parts = urlsplit(url)
        host, _ = parts.hostname, parts.port  # .port raises on a bad port
    except ValueError:
        raise bad from None
    if parts.scheme not in ("http", "https") or not host or "." not in host or parts.username:
        raise bad
    if parts.netloc.lower() == own_host.lower():
        raise InvalidInput("url", "That is already a short link")
    return url


class LinkService:
    def __init__(self, repo: LinkRepository, generate=random_code, clock=time.time):
        self.repo, self.generate, self.clock = repo, generate, clock
        # A link never changes once created, so caching it is safe.
        self._cached = lru_cache(maxsize=50_000)(self._lookup)

    def create(self, url: str, alias: str | None, own_host: str) -> dict:
        url = validate_url(url, own_host)
        now = int(self.clock())
        alias = (alias or "").strip()
        if alias:
            if not ALIAS.fullmatch(alias):
                raise InvalidInput("alias", "Use 3–32 letters, numbers, hyphens or underscores")
            if alias.lower() in RESERVED:
                raise InvalidInput("alias", "That word is reserved")
            return self.repo.insert(alias, url, now)  # raises CodeTaken
        # The UNIQUE constraint is the guarantee; a clash just means "draw again".
        for _ in range(5):
            code = self.generate()
            if code.lower() in RESERVED:
                continue
            try:
                return self.repo.insert(code, url, now)
            except CodeTaken:
                continue
        raise RuntimeError("could not allocate a short code")

    def _lookup(self, code: str) -> tuple[int, str]:
        link = self.repo.get(code)
        if not link:
            raise NotFound(code)  # exceptions are not cached
        return link["id"], link["url"]

    def resolve(self, code: str) -> tuple[int, str]:
        return self._cached(code)

    def get(self, code: str) -> dict:
        link = self.repo.get(code)
        if not link:
            raise NotFound(code)
        return link

    def analytics(self, code: str, days: int, tz_name: str) -> dict:
        link = self.get(code)
        try:
            tz = ZoneInfo(tz_name)
        except Exception:
            tz = ZoneInfo("UTC")
        today = datetime.fromtimestamp(self.clock(), tz).date()
        start = today - timedelta(days=days - 1)
        since = int(datetime.combine(start, datetime.min.time(), tz).timestamp())
        counts = {start + timedelta(days=i): 0 for i in range(days)}
        for bucket, clicks in self.repo.buckets_since(link["id"], since):
            day = datetime.fromtimestamp(bucket, tz).date()
            if day in counts:
                counts[day] += clicks
        return {
            "link": link,
            "days": [{"date": d.isoformat(), "clicks": n} for d, n in counts.items()],
            "insight": insight(counts, today),
        }


def insight(counts: dict[date, int], today: date) -> str:
    """A plain-English observation from simple rules; no model needed for arithmetic."""
    total = sum(counts.values())
    if total == 0:
        return "No clicks in this period yet. Share the link to start collecting data."
    done = [(d, n) for d, n in counts.items() if d < today]  # today is still in progress
    if len(done) >= 2:
        (_, before), (day, last) = done[-2], done[-1]
        if before >= 5 and last >= before * 2:
            return f"Clicks at least doubled on {day:%A} ({before} → {last})."
        if before >= 5 and last * 2 <= before:
            return f"Clicks at least halved on {day:%A} ({before} → {last})."
    best = max(counts, key=counts.get)
    return f"Busiest day was {best:%A}, {best.day} {best:%b}, with {counts[best]} of {total} clicks."
