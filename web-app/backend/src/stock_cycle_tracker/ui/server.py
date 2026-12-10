"""The web server.

A plain FastAPI app. It serves the built React bundle as static files and
exposes the handler table over JSON. There is no UI framework in the request
path: a request is a request, and the browser is the only client.

This replaces the Rio host. Rio rendered the app inside a Webview and pushed
replies through a per-session outbox file the bundle had to poll, which is where
the "Loading…" bug lived: a reply could be written after the poll loop had
stopped, and the screen never recovered. A normal HTTP request cannot lose its
reply.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from stock_cycle_tracker.ui.bridge import Ctx, dispatch
from stock_cycle_tracker.ui.google_oauth import attach_google_oauth_routes
from stock_cycle_tracker.ui.state import ServiceContainer

logger = logging.getLogger(__name__)

ASSETS = Path(__file__).parent / "assets"
BUNDLE = ASSETS / "app.html"


def build_app(db_path: Optional[str] = None) -> FastAPI:
    """Builds the server. `db_path` is only used by tests."""
    ServiceContainer.get(db_path=db_path)

    app = FastAPI(title="Stock Cycle Tracker", docs_url=None, redoc_url=None)

    @app.post("/api/bridge")
    async def bridge(request: Request) -> Response:
        try:
            body: dict[str, Any] = await request.json()
        except Exception:
            return JSONResponse({"ok": False, "error": "Body must be JSON."}, status_code=400)

        action = body.get("action")
        if not isinstance(action, str) or not action:
            return JSONResponse({"ok": False, "error": "An action is required."}, status_code=400)

        # The reply object is created first and handed to the handler, so a
        # handler can set or clear the session cookie on the very response that
        # carries the body. Building the body afterwards would leave
        # Content-Length stale and the client's `await response.text()` would
        # never resolve.
        response = JSONResponse({"ok": False})
        ctx = Ctx(request, response)
        reply = dispatch(ctx, body)

        response.body = json.dumps(reply).encode("utf-8")
        response.status_code = 200 if reply.get("ok") else 400
        response.headers["content-length"] = str(len(response.body))
        return response

    @app.get("/api/health")
    async def health() -> JSONResponse:
        return JSONResponse({"ok": True})

    attach_google_oauth_routes(app)

    # The bundle is one self-contained file, so it is served directly rather
    # than through a static mount. Every other path falls back to it, because
    # the client owns its own routing.
    @app.get("/")
    async def index() -> Any:
        if not BUNDLE.exists():
            return JSONResponse(
                {"error": "The web bundle is missing. Run `npm run build` in web-app/."},
                status_code=503,
            )
        return FileResponse(BUNDLE, media_type="text/html")

    if ASSETS.exists():
        app.mount("/assets", StaticFiles(directory=str(ASSETS)), name="assets")

    @app.get("/{path:path}")
    async def spa(path: str) -> Any:
        candidate = ASSETS / path
        if candidate.is_file():
            return FileResponse(candidate)
        if BUNDLE.exists():
            return FileResponse(BUNDLE, media_type="text/html")
        return JSONResponse({"error": "Not found."}, status_code=404)

    return app
