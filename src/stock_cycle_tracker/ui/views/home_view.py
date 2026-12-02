"""Landing page.

The page has to answer one question in a few seconds: what does this product
actually do? So it opens with the claim, then immediately shows a worked
example — a real cycle record rendered with the same primitives the dashboard
uses. The example is labelled as illustrative, because inventing a live price
would be a lie.

Structure: a two-column hero (copy left, product preview right), a three-step
method strip, and a trust line. On a phone the columns stack and the preview
keeps its own proportions.
"""

from __future__ import annotations

from typing import Callable

import rio

from stock_cycle_tracker.ui.demo_flag import demo_login_enabled
from stock_cycle_tracker.ui.design import (
    HAIRLINE,
    SIZE_BODY,
    SIZE_H3,
    SIZE_LABEL,
    SIZE_SMALL,
    TRANSITION_BASE,
    badge,
    content_width,
    divider,
    eyebrow,
    mono,
)
from stock_cycle_tracker.ui.theme import Tokens, tokens

# The worked example. Every figure here is illustrative and labelled as such on
# screen; nothing is presented as a live quote.
_EXAMPLE = {
    "symbol": "RELIANCE",
    "company": "Reliance Industries",
    "research_date": "10 Jan 2014",
    "resolved_date": "12 Jan 2026",
    "reference_high": "1,300.00",
    "current": "1,170.00",
    "change": "-10.00%",
    "bucket": "Downside 5–10%",
}


class HomeView(rio.Component):
    """Landing page: claim, worked example, method, trust."""

    on_open_signin: Callable[[], None]
    on_open_signup: Callable[[], None]
    on_quick_demo: Callable[[], None]

    # ── Pieces ─────────────────────────────────────────────────────────────

    def _nav(self, t: Tokens, is_mobile: bool) -> rio.Component:
        """The top bar: identity, the two anchors, and the account actions."""
        brand = rio.Row(
            rio.Rectangle(
                content=rio.Icon(
                    "material/candlestick_chart",
                    fill=t.surface,
                    min_width=0.85,
                    min_height=0.85,
                ),
                fill=t.accent,
                corner_radius=0.22,
                margin=0.24,
            ),
            rio.Text(
                "Stock Cycle Tracker",
                font_size=SIZE_BODY,
                font_weight="bold",
                fill=t.text,
                overflow="nowrap",
            ),
            spacing=0.4,
            align_y=0.5,
            grow_x=False,
        )

        if is_mobile:
            return rio.Row(
                brand,
                rio.Spacer(),
                rio.Button(
                    "Sign in",
                    style="plain-text",
                    color="primary",
                    min_height=2.0,
                    on_press=self.on_open_signin,
                ),
                spacing=0.3,
                align_y=0.5,
                margin_x=0.7,
                margin_y=0.5,
                grow_x=True,
            )

        return rio.Row(
            brand,
            rio.Spacer(),
            # A real anchor, not a button with no handler: the method block is
            # below the hero and carries a matching `ScrollTarget`.
            rio.Link(
                rio.Text("How it works", font_size=SIZE_SMALL, fill=t.text_muted),
                "#method",
            ),
            rio.Button(
                "Sign in",
                style="plain-text",
                color="primary",
                min_height=2.0,
                on_press=self.on_open_signin,
            ),
            rio.Button(
                "Create account",
                shape="rounded",
                style="major",
                color="primary",
                min_height=2.2,
                on_press=self.on_open_signup,
            ),
            spacing=0.5,
            align_y=0.5,
            margin_x=1.6,
            margin_y=0.6,
            grow_x=True,
        )

    def _preview(self, t: Tokens, width: float) -> rio.Component:
        """A worked cycle record, built from the same primitives as the app."""
        inner_width = max(8.0, width - 3.0)

        header = rio.Row(
            rio.Column(
                rio.Row(
                    rio.Text(
                        _EXAMPLE["symbol"],
                        font_size=1.15,
                        font_weight="bold",
                        fill=t.text,
                    ),
                    badge("NSE", t.text_muted, t),
                    spacing=0.35,
                    align_y=0.5,
                ),
                rio.Text(
                    _EXAMPLE["company"],
                    font_size=SIZE_SMALL,
                    fill=t.text_muted,
                    overflow="wrap",
                    min_width=inner_width - 6.0,
                ),
                spacing=0.05,
                align_x=0.0,
                grow_x=True,
            ),
            rio.Column(
                mono(
                    f"₹{_EXAMPLE['current']}",
                    font_size=1.2,
                    font_weight="bold",
                    fill=t.text,
                ),
                rio.Row(
                    rio.Icon("material/arrow_downward", fill=t.down, min_width=0.75, min_height=0.75),
                    mono(_EXAMPLE["change"], font_size=SIZE_SMALL, font_weight="bold", fill=t.down),
                    spacing=0.15,
                    align_y=0.5,
                ),
                spacing=0.05,
                align_x=1.0,
            ),
            spacing=0.6,
            align_y=0.0,
            grow_x=True,
        )

        def _row(label: str, value: str, *, strong: bool = False) -> rio.Component:
            return rio.Row(
                rio.Text(
                    label,
                    font_size=SIZE_SMALL,
                    fill=t.text_muted,
                    overflow="wrap",
                    min_width=inner_width - 8.0,
                    grow_x=True,
                ),
                mono(
                    value,
                    font_size=SIZE_SMALL,
                    font_weight="bold" if strong else "normal",
                    fill=t.text if strong else t.text_muted,
                ),
                spacing=0.4,
                align_y=0.5,
                grow_x=True,
            )

        return rio.Rectangle(
            content=rio.Column(
                rio.Row(
                    rio.Text(
                        "ILLUSTRATIVE RECORD",
                        font_size=SIZE_LABEL,
                        font_weight="bold",
                        fill=t.text_dim,
                        all_caps=True,
                        grow_x=True,
                    ),
                    rio.Icon("material/science", fill=t.text_dim, min_width=0.8, min_height=0.8),
                    spacing=0.3,
                    align_y=0.5,
                    grow_x=True,
                ),
                divider(t),
                header,
                divider(t),
                _row("Research date", _EXAMPLE["research_date"]),
                _row("Resolved session", _EXAMPLE["resolved_date"]),
                _row("Reference high", f"₹{_EXAMPLE['reference_high']}", strong=True),
                divider(t),
                rio.Row(
                    badge(_EXAMPLE["bucket"], t.down, t, icon="material/trending_down"),
                    rio.Spacer(),
                    rio.Text(
                        "vs reference high",
                        font_size=SIZE_LABEL,
                        fill=t.text_dim,
                    ),
                    spacing=0.3,
                    align_y=0.5,
                    grow_x=True,
                ),
                spacing=0.55,
                margin=1.1,
                grow_x=True,
                align_y=0.0,
            ),
            fill=t.surface,
            stroke_width=HAIRLINE,
            stroke_color=t.border,
            corner_radius=0.5,
            shadow_radius=1.2,
            shadow_offset_y=0.35,
            shadow_color=t.shadow,
            min_width=width,
            grow_x=True,
            # The hero row aligns its children to the top, so the card keeps its
            # natural height instead of stretching to the copy column's height.
            align_y=0.0,
        )

    def _step(self, number: str, title: str, body: str, t: Tokens, width: float) -> rio.Component:
        return rio.Column(
            rio.Row(
                rio.Rectangle(
                    content=mono(
                        number,
                        font_size=SIZE_LABEL,
                        font_weight="bold",
                        fill=t.accent,
                    ),
                    fill=t.accent_soft,
                    corner_radius=0.2,
                    margin_x=0.35,
                    margin_y=0.15,
                ),
                rio.Text(
                    title,
                    font_size=SIZE_H3,
                    font_weight="bold",
                    fill=t.text,
                    overflow="wrap",
                    min_width=0.0,
                    grow_x=True,
                ),
                spacing=0.45,
                align_y=0.5,
                grow_x=True,
            ),
            rio.Text(
                body,
                font_size=SIZE_SMALL,
                fill=t.text_muted,
                overflow="wrap",
                min_width=width,
            ),
            spacing=0.35,
            align_x=0.0,
            grow_x=True,
        )

    # ── Build ──────────────────────────────────────────────────────────────

    def build(self) -> rio.Component:
        t = tokens(self.session)
        is_mobile = self.session.window_width < 62.0
        is_narrow = self.session.window_width < 40.0

        width = content_width(self.session, gutter=48 if is_mobile else 128)
        # The hero is two columns on desktop, so the copy gets a share of it.
        copy_width = width if is_mobile else max(20.0, width * 0.52)
        preview_width = width if is_mobile else max(18.0, width * 0.42)

        headline_size = 1.9 if is_narrow else (2.2 if is_mobile else 2.9)

        copy = rio.Column(
            eyebrow("Annual cycle analysis", t),
            rio.Text(
                "Discover how stocks behave around the same date, every year.",
                font_size=headline_size,
                font_weight="bold",
                fill=t.text,
                overflow="wrap",
                min_width=copy_width,
            ),
            rio.Text(
                "Track recurring annual market cycles by comparing today's price against "
                "the high of a historical reference day. Weekends and market holidays "
                "resolve to the next trading session automatically.",
                font_size=SIZE_BODY if is_mobile else 1.0,
                fill=t.text_muted,
                overflow="wrap",
                min_width=copy_width,
            ),
            spacing=0.55,
            align_x=0.0,
            grow_x=True,
        )

        primary = rio.Button(
            "Explore the demo" if demo_login_enabled() else "Create an account",
            icon="material/arrow_forward",
            shape="rounded",
            style="major",
            color="primary",
            min_height=2.6,
            grow_x=is_mobile,
            on_press=self.on_quick_demo if demo_login_enabled() else self.on_open_signup,
        )
        secondary = rio.Button(
            "Create account" if demo_login_enabled() else "Sign in",
            shape="rounded",
            style="minor",
            color="primary",
            min_height=2.6,
            grow_x=is_mobile,
            on_press=self.on_open_signup if demo_login_enabled() else self.on_open_signin,
        )

        actions: rio.Component = (
            rio.Column(primary, secondary, spacing=0.3, grow_x=True)
            if is_mobile
            else rio.Row(primary, secondary, spacing=0.4, align_y=0.5)
        )

        facts = rio.FlowContainer(
            *[
                rio.Row(
                    rio.Icon(icon, fill=t.text_dim, min_width=0.8, min_height=0.8),
                    rio.Text(
                        label,
                        font_size=SIZE_LABEL,
                        fill=t.text_muted,
                        overflow="wrap",
                        min_width=0.0,
                    ),
                    spacing=0.25,
                    align_y=0.5,
                )
                for icon, label in [
                    ("material/history_toggle_off", "Annual recurrence"),
                    ("material/candlestick_chart", "Multi-timeframe charts"),
                    ("material/lock", "Local SQLite storage"),
                ]
            ],
            spacing=0.9,
            row_spacing=0.3,
            column_spacing=0.9,
            justify="left",
            align_y=0.5,
            grow_x=True,
        )

        hero_left = rio.Column(
            copy,
            actions,
            facts,
            spacing=0.8,
            align_x=0.0,
            grow_x=True,
        )

        hero: rio.Component
        if is_mobile:
            hero = rio.Column(
                hero_left,
                self._preview(t, width),
                spacing=1.2,
                align_x=0.0,
                grow_x=True,
            )
        else:
            hero = rio.Row(
                hero_left,
                self._preview(t, preview_width),
                proportions=[1.15, 1.0],
                spacing=2.0,
                align_y=0.0,
                grow_x=True,
            )

        # ── Method ──
        step_width = width if is_mobile else max(12.0, (width - 2.4) / 3.0)
        steps = [
            self._step(
                "01",
                "Choose a reference date",
                "Pick a stock and a historically significant date. Its day and month become the annual anchor.",
                t,
                step_width,
            ),
            self._step(
                "02",
                "The session resolves",
                "A weekend or market holiday rolls forward to the next trading session, and that day's high becomes the reference.",
                t,
                step_width,
            ),
            self._step(
                "03",
                "Track the cycle",
                "Compare the current price against the reference high and read the move in the existing percentage buckets.",
                t,
                step_width,
            ),
        ]

        method = rio.ScrollTarget(
            id="method",
            content=rio.Column(
                eyebrow("Method", t),
                rio.Text(
                    "Three steps, no black box",
                    font_size=1.5 if is_mobile else 1.75,
                    font_weight="bold",
                    fill=t.text,
                    overflow="wrap",
                    min_width=width,
                ),
                (
                    rio.Column(*steps, spacing=1.0, grow_x=True)
                    if is_mobile
                    else rio.Row(*steps, proportions=[1, 1, 1], spacing=1.2, align_y=0.0, grow_x=True)
                ),
                spacing=0.7,
                align_x=0.0,
                grow_x=True,
            ),
            copy_button_content=None,
        )

        trust = rio.Row(
            rio.Icon("material/verified_user", fill=t.text_dim, min_width=1.0, min_height=1.0),
            rio.Text(
                "Your stocks, cycles and alerts are stored in a local SQLite file and are visible only to your account. "
                "No telemetry is collected.",
                font_size=SIZE_SMALL,
                fill=t.text_muted,
                overflow="wrap",
                min_width=0.0,
                grow_x=True,
            ),
            spacing=0.5,
            align_y=0.5,
            margin_y=0.4,
            grow_x=True,
        )

        page = rio.Column(
            self._nav(t, is_mobile),
            divider(t),
            rio.Column(
                hero,
                rio.Column(min_height=1.6 if is_mobile else 2.6, grow_x=True),
                method,
                rio.Column(min_height=1.2 if is_mobile else 2.0, grow_x=True),
                trust,
                spacing=0.0,
                margin_x=0.7 if is_mobile else 1.6,
                margin_bottom=1.6,
                align_x=0.0,
                grow_x=True,
            ),
            spacing=0.0,
            grow_x=True,
            grow_y=True,
            align_y=0.0,
        )

        return rio.Rectangle(
            content=page,
            fill=t.canvas,
            grow_x=True,
            grow_y=True,
        )
