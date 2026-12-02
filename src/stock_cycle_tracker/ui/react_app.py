"""The React app, hosted inside Rio.

Rio renders a `Webview` pointed at the built bundle. The bundle calls
`rioSendMessage`; this component dispatches to `bridge.dispatch` and writes the
reply to a file the client fetches.

**Why a file and not a script.** Rio rebuilds the iframe whenever the Webview's
`content` changes, which throws away the React tree — the app would reset to its
loading state on every request. So the HTML is rendered once and never touched.
Replies travel over HTTP instead: Rio already serves `assets_dir` at
`/rio/assets/user/...`, so the client polls a small JSON file there. Nothing in
the Webview's content ever changes.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Optional

import rio

from stock_cycle_tracker.ui.bridge import dispatch

logger = logging.getLogger(__name__)

ASSETS = Path(__file__).parent / "assets"
# The built bundle. `web/dist/index.html` is produced by `npm run build` and is
# a single self-contained file, so Rio only has to serve one asset.
BUNDLE = ASSETS / "app.html"
# The reply channel. The client fetches this; the server rewrites it.
OUTBOX = ASSETS / "outbox.json"


class ReactApp(rio.Component):
    """Hosts the React bundle and answers its requests."""

    def _on_message(self, message: object) -> None:
        if not isinstance(message, dict):
            return

        # A poll is a no-op on the server. The outbox already holds whatever is
        # waiting; flushing here would write an empty array and destroy the
        # reply before the client's fetch could read it.
        if message.get("action") == "poll":
            return

        self._queue.append(dispatch(self.session, message))
        self._flush()

    _queue: list[dict[str, Any]] = []

    def _flush(self) -> None:
        """Write the queued replies where the client can fetch them.

        The file is *replaced*, not appended to. A reply that has already been
        collected must not be served again: the client matches by request id, and
        a stale entry for a reused id would resolve the wrong promise.
        """
        try:
            OUTBOX.write_text(json.dumps({"replies": self._queue}), encoding="utf-8")
            self._queue = []
        except OSError:
            logger.exception("Could not write the reply outbox")

    def build(self) -> rio.Component:
        if not BUNDLE.exists():
            return rio.Column(
                rio.Text(
                    "The interface has not been built yet.",
                    font_size=1.2,
                    font_weight="bold",
                ),
                rio.Text(
                    "Run `npm install && npm run build` in the `web` directory, then restart.",
                    fill=rio.Color.from_hex("#999FA9"),
                ),
                spacing=0.5,
                margin=2.0,
            )

        # Read once. The content must not change between builds, or Rio rebuilds
        # the iframe and the React tree is lost.
        html = BUNDLE.read_text(encoding="utf-8")

        return rio.Webview(
            html,
            on_message=self._on_message,
            resize_to_fit_content=False,
            grow_x=True,
            grow_y=True,
        )




