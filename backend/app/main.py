"""HTTP routes only: parse the request, call the service, shape the response."""
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from . import config, metadata
from .clicks import ClickRecorder
from .db import Database
from .repository import CodeTaken, LinkRepository
from .service import InvalidInput, LinkService, NotFound

DIST = config.ROOT / "frontend" / "dist"


class NewLink(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str = Field(max_length=2048)
    alias: str | None = Field(default=None, max_length=32)


def error(status: int, message: str, field: str | None = None) -> JSONResponse:
    return JSONResponse({"error": message, "field": field}, status_code=status)


def create_app(db_path: str | None = None, describe=metadata.describe) -> FastAPI:
    repo = LinkRepository(Database(db_path or os.getenv("DATABASE_PATH", str(config.ROOT / "links.db"))))
    service = LinkService(repo)
    recorder = ClickRecorder(repo)
    workers = ThreadPoolExecutor(max_workers=4)

    def enrich(link: dict) -> None:
        try:
            title, summary, source = describe(link["url"])
            repo.set_meta(link["id"], "ready", title, summary, source)
        except Exception:
            repo.set_meta(link["id"], "failed")

    @asynccontextmanager
    async def lifespan(_app):
        recorder.start()
        for link in repo.pending_meta():  # finish work interrupted by a restart
            workers.submit(enrich, link)
        yield
        workers.shutdown(wait=False, cancel_futures=True)
        recorder.stop()

    app = FastAPI(title="Snip", lifespan=lifespan)
    app.state.recorder = recorder

    app.add_exception_handler(InvalidInput, lambda _r, e: error(422, e.message, e.field))
    app.add_exception_handler(CodeTaken, lambda _r, e: error(409, "That custom code is taken. Try another.", "alias"))
    app.add_exception_handler(NotFound, lambda _r, e: error(404, "Link not found"))
    app.add_exception_handler(RequestValidationError, lambda _r, e: error(422, "Check the values you entered"))

    def public(link: dict, request: Request) -> dict:
        base = os.getenv("BASE_URL") or str(request.base_url)
        hidden = {"id"}
        return {k: v for k, v in link.items() if k not in hidden} | {"short_url": f"{base.rstrip('/')}/{link['code']}"}

    @app.post("/api/links", status_code=201)
    def create_link(body: NewLink, request: Request):
        link = service.create(body.url, body.alias, request.url.netloc)
        workers.submit(enrich, link)  # never make the user wait for the page fetch or AI
        return public(link, request)

    @app.get("/api/links")
    def list_links(request: Request, limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
        links, total, clicks = repo.list_page(limit, offset)
        return {"items": [public(x, request) for x in links], "total": total, "total_clicks": clicks}

    @app.get("/api/links/{code}")
    def link_detail(code: str, request: Request, days: int = Query(14, ge=1, le=90), tz: str = Query("UTC", max_length=64)):
        result = service.analytics(code, days, tz)
        return result | {"link": public(result["link"], request)}

    @app.post("/api/links/{code}/summary", status_code=202)
    def retry_summary(code: str):
        link = service.get(code)
        repo.set_meta(link["id"], "pending")
        workers.submit(enrich, link)
        return {"meta_status": "pending"}

    @app.get("/api/{path:path}", include_in_schema=False)
    def unknown_api(path: str):
        return error(404, "Not found")

    if (DIST / "assets").exists():
        app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    def spa():
        if (DIST / "index.html").exists():
            return FileResponse(DIST / "index.html")
        return HTMLResponse("Frontend is not built. Run: python run.py", status_code=503)

    app.add_api_route("/", spa, include_in_schema=False)
    app.add_api_route("/links/{code}", lambda code: spa(), include_in_schema=False)

    # Must stay last: it matches any single path segment.
    @app.api_route("/{code}", methods=["GET", "HEAD"], include_in_schema=False)
    async def follow(code: str, request: Request):
        try:
            link_id, url = service.resolve(code)
        except NotFound:
            response = spa()
            response.status_code = 404
            return response
        if request.method == "GET":
            recorder.record(link_id, service.clock())
        # 302, not 301: browsers cache a 301 and later clicks would never reach us.
        return RedirectResponse(url, status_code=302, headers={"Cache-Control": "no-store"})

    return app
