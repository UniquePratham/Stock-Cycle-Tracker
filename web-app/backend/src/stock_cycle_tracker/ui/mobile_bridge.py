"""A JSON bridge for the React Native app.

The web bundle talks to Rio over a websocket and a per-session outbox file. A
native app can use neither, so this exposes the same `dispatch` table over plain
HTTP: one POST, one JSON reply. The handler table is shared, so a method added
for the web is available to the phone with no second implementation.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from stock_cycle_tracker.ui.bridge import dispatch

logger = logging.getLogger(__name__)


class _StatelessSession:
    """The minimum a handler reads from a session.

    The bridge handlers take a `rio.Session` for the cookie and the theme. Over
    HTTP there is no Rio session, so this stands in. It carries the bearer token
    the app sends, and it answers `session[SessionCookie]` the way Rio does, so
    `session_token()` and `current_user()` work unchanged.
    """

    def __init__(self, token: str | None) -> None:
        self.token = token
        self.theme = None
        self.sidebar_collapsed = False
        self.active_page_url = None

    def __getitem__(self, key: object) -> object:
        from stock_cycle_tracker.ui.session_auth import SessionCookie

        if key is SessionCookie:
            return SessionCookie(session_token=self.token)
        raise KeyError(key)

    def __setitem__(self, key: object, value: object) -> None:
        from stock_cycle_tracker.ui.session_auth import SessionCookie

        if key is SessionCookie and value is not None:
            self.token = getattr(value, "session_token", None)
            return
        raise KeyError(key)


def attach_mobile_bridge(fastapi_app: FastAPI) -> None:
    @fastapi_app.post("/api/bridge")
    async def bridge(request: Request) -> JSONResponse:
        try:
            body: dict[str, Any] = await request.json()
        except Exception:
            return JSONResponse({"ok": False, "error": "Body must be JSON."}, status_code=400)

        action = body.get("action")
        if not isinstance(action, str) or not action:
            return JSONResponse({"ok": False, "error": "An action is required."}, status_code=400)

        token = request.headers.get("authorization", "").removeprefix("Bearer ").strip() or None
        session = _StatelessSession(token)

        # `dispatch` already returns the {ok, data | error} envelope the app
        # expects, so the reply is passed through rather than reshaped.
        reply = dispatch(session, body)
        status = 200 if reply.get("ok") else 400
        return JSONResponse(reply, status_code=status)

    @fastapi_app.get("/api/health")
    async def health() -> JSONResponse:
        return JSONResponse({"ok": True})
