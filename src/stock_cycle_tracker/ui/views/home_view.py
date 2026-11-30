"""Landing page.

A centred hero over a dimmed stock photo, then three numbered steps that explain
what the product does. Every card uses the shared `surface_card` treatment, so
hover behaviour is identical to the rest of the app.

Motion is hover-only: cards lift and brighten on pointer-over, and the primary
action has a ripple. Nothing autoplays, so `prefers-reduced-motion` users lose
nothing but the lift.
"""

from __future__ import annotations

from typing import Callable

import rio

from stock_cycle_tracker.ui.design import TRANSITION_BASE
from stock_cycle_tracker.ui.theme import (
    COLOR_ACCENT,
    COLOR_BORDER,
    COLOR_SURFACE_CARD,
    COLOR_SURFACE_HOVER,
    COLOR_TEXT_DIM,
    COLOR_TEXT_MUTED,
)
from stock_cycle_tracker.ui.demo_flag import demo_login_enabled



class HomeView(rio.Component):
    """Responsive hero landing page."""

    on_open_signin: Callable[[], None]
    on_open_signup: Callable[[], None]
    on_quick_demo: Callable[[], None]

    def _fact(self, icon: str, label: str, is_mobile: bool) -> rio.Component:
        """One fact in the strip: icon + label, no decoration."""
        return rio.Row(
            rio.Icon(icon, fill=COLOR_ACCENT, min_width=0.85, min_height=0.85),
            rio.Text(
                label,
                font_size=0.72 if is_mobile else 0.78,
                fill=COLOR_TEXT_MUTED,
                overflow="wrap",
                # Wide enough for the longest label ("Multi-timeframe charts")
                # so it wraps at the space instead of mid-word.
                min_width=9.5,
            ),
            spacing=0.2,
            align_y=0.5,
        )

    def build(self) -> rio.Component:
        is_mobile = self.session.window_width < 50.0
        is_small_mobile = self.session.window_width < 32.0

        # ── Label ──
        label = rio.Text(
            "ANNUAL CYCLE ANALYSIS",
            font_size=0.62 if is_mobile else 0.68,
            font_weight="bold",
            fill=COLOR_ACCENT,
            align_x=0.5,
        )

        # ── Headline ──
        title_size = 1.5 if is_small_mobile else (1.9 if is_mobile else 2.6)
        headline = rio.Column(
            rio.Text("Track recurring", font_size=title_size, font_weight="bold", align_x=0.5),
            rio.Text("annual stock cycles", font_size=title_size, font_weight="bold", align_x=0.5),
            spacing=0.02,
            align_x=0.5,
        )

        # ── One sentence of explanation ──
        # A Text with `overflow="wrap"` shrinks to its longest word unless it is
        # given a width. `window_width` is in font-height units, so it is
        # converted to pixels before being used as a width.
        px_per_unit = self.session.pixels_per_font_height or 16.0
        viewport_px = self.session.window_width * px_per_unit
        # Leave room for the page margins and the card padding on both sides.
        content_width = max(12.0, (viewport_px - (56 if is_mobile else 160)) / px_per_unit)

        subtitle = rio.Text(
            "Compare today's price against the high of a historical reference date, "
            "resolved to the next trading day.",
            font_size=0.74 if is_mobile else 0.9,
            fill=COLOR_TEXT_MUTED,
            align_x=0.5,
            overflow="wrap",
            min_width=content_width,
        )

        # ── Actions ──
        btn_height = 2.4 if is_mobile else 2.6
        primary = rio.Button(
            "Create an account",
            icon="material/person-add",
            shape="rounded",
            style="major",
            color="primary",
            min_height=btn_height,
            grow_x=is_mobile,
            on_press=self.on_open_signup,
        )
        secondary = rio.Button(
            "Sign in",
            icon="material/login",
            shape="rounded",
            style="minor",
            color="primary",
            min_height=btn_height,
            grow_x=is_mobile,
            on_press=self.on_open_signin,
        )

        actions: rio.Component
        if is_mobile:
            actions = rio.Column(primary, secondary, spacing=0.25, grow_x=True)
        else:
            actions = rio.Row(primary, secondary, spacing=0.35, align_x=0.5)

        # ── Demo entry ──
        # A quiet text button, not a third filled button. It only exists when
        # the deployment sets ENABLE_DEMO_LOGIN=1, so a production build shows
        # nothing here.
        demo_link: rio.Component
        if demo_login_enabled():
            demo_link = rio.Row(
                rio.Button(
                    "Explore the demo account",
                    style="plain-text",
                    color="primary",
                    on_press=self.on_quick_demo,
                ),
                align_x=0.5,
                grow_x=True,
            )
        else:
            demo_link = rio.Column(min_height=0.0, grow_x=True)

        # ── Facts strip ──
        facts = [
            self._fact("material/history-toggle-off", "Annual recurrence", is_mobile),
            self._fact("material/candlestick-chart", "Multi-timeframe charts", is_mobile),
            self._fact("material/security", "Stored locally", is_mobile),
        ]
        facts_strip: rio.Component
        if is_mobile:
            # A Grid with an odd number of items centres the last one under the
            # first column, which reads as a misalignment. A column of centred
            # rows is predictable at any count.
            facts_strip = rio.Column(
                *(
                    rio.Row(fact, align_x=0.5, grow_x=True)
                    for fact in facts
                ),
                spacing=0.25,
                align_x=0.5,
                grow_x=True,
            )
        else:
            facts_strip = rio.Row(*facts, spacing=1.4, align_x=0.5, align_y=0.5)

        footer_line = rio.Row(
            rio.Text(
                "Data stays on your machine"
                if is_mobile
                else "All data stored locally in SQLite  ·  No telemetry",
                font_size=0.64 if is_mobile else 0.7,
                fill=COLOR_TEXT_DIM,
            ),
            align_x=0.5,
            grow_x=True,
        )
        # ── Hero ──
        # The content block keeps its natural height. The page column below
        # claims the viewport and centres everything, so the first screen is a
        # complete composition instead of a block pinned to the top.
        hero = rio.Column(
            label,
            headline,
            subtitle,
            actions,
            demo_link,
            rio.Column(min_height=0.5 if is_mobile else 0.9, grow_x=True),
            facts_strip,
            footer_line,
            spacing=0.5 if is_mobile else 0.7,
            margin_x=0.6 if is_mobile else 2.0,
            align_x=0.5,
            # Without a floor the wrapped text collapses to one word per line.
            min_width=self.session.window_width - (1.2 if is_mobile else 4.0),
        )

        # ── Steps ──
        # Rendered as a single column of rows rather than three side-by-side
        # cards. A Row of cards reported a content width larger than the
        # viewport and widened the whole page; a column cannot.
        steps = [
            (
                "01",
                "Add a reference date",
                "Pick a stock and a historically significant date. The day and month become the annual anchor.",
            ),
            (
                "02",
                "The engine resolves the trading day",
                "A weekend or market holiday rolls forward to the next session, and that day's high becomes the reference.",
            ),
            (
                "03",
                "Track the cycle",
                "See the percentage change against the reference high, bucketed from +5% to below -20%.",
            ),
        ]

        step_rows = []
        for number, title, body in steps:
            # On a phone the number sits above the text; a Row of number + text
            # forced the card wider than the viewport. On desktop the three
            # cards sit side by side, each one third of the content width.
            if is_mobile:
                text_width = content_width - 1.6
                inner: rio.Component = rio.Column(
                    rio.Text(number, font_size=0.72, font_weight="bold", fill=COLOR_ACCENT),
                    rio.Text(
                        title,
                        font_size=0.9,
                        font_weight="bold",
                        overflow="wrap",
                        min_width=text_width,
                    ),
                    rio.Text(
                        body,
                        font_size=0.76,
                        fill=COLOR_TEXT_MUTED,
                        overflow="wrap",
                        min_width=text_width,
                    ),
                    spacing=0.2,
                    margin=0.8,
                    align_x=0.0,
                    grow_x=True,
                    min_width=0,
                )
                card_width = 0
            else:
                col_w = max(8.0, (content_width - 1.0) / 3.0)
                # The card holds the number (1.6), the gap (0.6) and the padding
                # (1.6) besides the text, so the text gets what is left.
                text_width = max(6.0, col_w - 4.2)
                inner = rio.Row(
                    rio.Text(
                        number,
                        font_size=0.72,
                        font_weight="bold",
                        fill=COLOR_ACCENT,
                        min_width=1.6,
                    ),
                    rio.Column(
                        rio.Text(
                            title,
                            font_size=0.9,
                            font_weight="bold",
                            overflow="wrap",
                            min_width=text_width,
                        ),
                        rio.Text(
                            body,
                            font_size=0.76,
                            fill=COLOR_TEXT_MUTED,
                            overflow="wrap",
                            min_width=text_width,
                        ),
                        spacing=0.15,
                        align_x=0.0,
                        grow_x=True,
                        min_width=0,
                    ),
                    spacing=0.6,
                    margin=0.8,
                    align_y=0.0,
                    grow_x=True,
                )
                card_width = col_w

            step_rows.append(
                rio.Rectangle(
                    content=inner,
                    fill=COLOR_SURFACE_CARD,
                    stroke_width=1.0,
                    stroke_color=COLOR_BORDER,
                    corner_radius=0.7,
                    transition_time=TRANSITION_BASE,
                    hover_fill=COLOR_SURFACE_HOVER,
                    hover_stroke_color=COLOR_ACCENT,
                    hover_shadow_radius=0.35,
                    hover_shadow_offset_y=0.12,
                    hover_shadow_color=rio.Color.from_hex("#00000066"),
                    cursor="pointer",
                    grow_x=True,
                    min_width=card_width,
                )
            )

        page = rio.Column(
            hero,
            # A fixed-height gap, not a `Spacer`. `Spacer` grows on both axes by
            # default and pushed the steps to the bottom of the viewport, leaving
            # a dead band under the hero. An empty Column with a `min_height`
            # and no `grow` is exactly the height it asks for.
            rio.Column(min_height=0.6 if is_mobile else 1.0, grow_x=True),
            rio.Column(
                # Side by side on desktop, stacked on a phone.
                (
                    rio.Column(*step_rows, spacing=0.4, grow_x=True)
                    if is_mobile
                    else rio.Row(*step_rows, spacing=0.5, grow_x=True, align_y=0.0)
                ),
                margin_x=0.6 if is_mobile else 2.0,
                margin_bottom=1.2 if is_mobile else 2.0,
                grow_x=True,
            ),
            grow_x=True,
            grow_y=True,
            # The page claims the viewport and centres its two blocks as a
            # group. `align_y` on the children would instead spread the leftover
            # height between them and open a dead band.
            align_y=0.5,
        )

        # ── Background ──
        # A solid colour, not the hero photo. An Image with
        # `fill_mode="stretch"` sizes the Stack to its own aspect ratio, which
        # widened the page at every breakpoint. The photo added nothing the
        # colour does not, so it is gone.
        background: rio.Component = rio.Rectangle(
            fill=rio.Color.from_hex("#080B11"),
            grow_x=True,
            grow_y=True,
        )

        return rio.Stack(
            background,
            page,
            grow_x=True,
            grow_y=True,
        )
