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

**Why the file is per-session.** A single shared outbox is overwritten by every
concurrent session, so two tabs — or a test run alongside a browser — steal each
other's replies. Each session gets its own file, named from a token baked into
the HTML at first render.
"""

from __future__ import annotations

import json
import logging
import secrets
from pathlib import Path

import rio

from stock_cycle_tracker.ui.bridge import dispatch

logger = logging.getLogger(__name__)

ASSETS = Path(__file__).parent / "assets"
# The built bundle. `web-app/dist/index.html` is produced by `npm run build` and is
# a single self-contained file, so Rio only has to serve one asset.
BUNDLE = ASSETS / "app.html"


class ReactApp(rio.Component):
    """Hosts the React bundle and answers its requests."""

    # A per-session token, so two sessions never share an outbox file.
    channel: str = ""

    def __post_init__(self) -> None:
        if not self.channel:
            self.channel = secrets.token_hex(8)
        # Create the outbox up front. A 404 before the first reply is noise in
        # the console and makes a real failure harder to spot.
        try:
            self._outbox().write_text('{"replies": []}', encoding="utf-8")
        except OSError:
            logger.exception("Could not create the reply outbox")

    def _outbox(self) -> Path:
        return ASSETS / f"outbox-{self.channel}.json"

    def _on_message(self, message: object) -> None:
        if not isinstance(message, dict):
            return

        # A poll is a no-op on the server. The outbox already holds whatever is
        # waiting; flushing here would write an empty array and destroy the
        # reply before the client's fetch could read it.
        if message.get("action") == "poll":
            return

        # The client has taken what it needs. Clearing here keeps the file from
        # growing and stops a later poll re-reading old replies. Only the ids the
        # client names are removed, so a reply written between its fetch and this
        # ack is not lost.
        if message.get("action") == "ack":
            taken = set(message.get("payload", {}).get("ids", []))
            try:
                path = self._outbox()
                if path.exists():
                    current = json.loads(path.read_text(encoding="utf-8")).get("replies", [])
                    kept = [r for r in current if r.get("id") not in taken]
                    path.write_text(json.dumps({"replies": kept}), encoding="utf-8")
            except (OSError, ValueError):
                logger.exception("Could not clear the reply outbox")
            return

        reply = dispatch(self.session, message)
        # Append, do not replace. Two requests can be in flight (a login and the
        # dashboard it triggers), and replacing the file would drop the first
        # reply before the client read it. The client clears the file once it
        # has taken what it needs.
        try:
            path = self._outbox()
            existing: list[dict] = []
            if path.exists():
                try:
                    existing = json.loads(path.read_text(encoding="utf-8")).get("replies", [])
                except (OSError, ValueError):
                    existing = []
            existing.append(reply)
            path.write_text(json.dumps({"replies": existing}), encoding="utf-8")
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
        # the iframe and the React tree is lost. The channel name is the one
        # thing that differs per session, and it is baked in at first render.
        html = BUNDLE.read_text(encoding="utf-8")
        html = html.replace("__RIO_CHANNEL__", self.channel)

        return rio.Webview(
            html,
            on_message=self._on_message,
            resize_to_fit_content=False,
            grow_x=True,
            grow_y=True,
        )
