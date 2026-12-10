from concurrent.futures import ThreadPoolExecutor
from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.db import Database
from app.main import create_app
from app.metadata import assert_public
from app.repository import CodeTaken, LinkRepository
from app.service import LinkService, insight


def fake_describe(url):
    return "A title", "A summary", "page"


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(str(tmp_path / "t.db"), describe=fake_describe)) as c:
        yield c


def make(client, **body):
    return client.post("/api/links", json={"url": "https://example.com/a"} | body)


def test_create_redirect_and_count(client):
    code = make(client).json()["code"]
    for _ in range(3):
        r = client.get(f"/{code}", follow_redirects=False)
        assert r.status_code == 302 and r.headers["location"] == "https://example.com/a"
    client.head(f"/{code}", follow_redirects=False)  # HEAD is not a click
    client.app.state.recorder.flush()
    detail = client.get(f"/api/links/{code}?tz=Asia/Kolkata").json()
    assert detail["link"]["clicks"] == 3
    assert detail["days"][-1]["clicks"] == 3 and len(detail["days"]) == 14


def test_duplicate_alias_is_rejected(client):
    assert make(client, alias="mine").status_code == 201
    r = make(client, alias="mine")
    assert r.status_code == 409 and r.json()["field"] == "alias"


@pytest.mark.parametrize("body", [
    {"url": ""}, {"url": "javascript:alert(1)"}, {"url": "ftp://example.com"}, {"url": "https://nodot"},
    {"url": "https://a.com:abc"}, {"url": "https://user@evil.com"}, {"alias": "a b"},
    {"alias": "ab"}, {"alias": "API"}, {"extra": 1},
])
def test_bad_input(client, body):
    assert make(client, **body).status_code == 422


def test_unknown_code(client):
    assert client.get("/nope123", follow_redirects=False).status_code in (404,)
    assert client.get("/api/links/nope123").status_code == 404


def test_generated_collision_retries(tmp_path):
    repo = LinkRepository(Database(str(tmp_path / "t.db")))
    codes = iter(["same111", "same111", "next222"])
    service = LinkService(repo, generate=lambda: next(codes))
    assert service.create("https://example.com", None, "x")["code"] == "same111"
    assert service.create("https://example.com", None, "x")["code"] == "next222"


def test_concurrent_claims_have_one_winner(tmp_path):
    repo = LinkRepository(Database(str(tmp_path / "t.db")))

    def claim(_):
        try:
            repo.insert("race", "https://example.com", 0)
            return 1
        except CodeTaken:
            return 0

    with ThreadPoolExecutor(8) as pool:
        assert sum(pool.map(claim, range(40))) == 1


def test_private_addresses_blocked():
    for url in ("http://127.0.0.1/", "http://169.254.169.254/", "http://10.0.0.1/"):
        with pytest.raises(ValueError):
            assert_public(url)


def test_insight_doubling():
    counts = {date(2026, 12, 7): 5, date(2026, 12, 8): 12, date(2026, 12, 9): 0}
    assert "doubled on Tuesday" in insight(counts, date(2026, 12, 9))
