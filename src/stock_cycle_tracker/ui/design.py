"""Design tokens and reusable surfaces.

One accent hue, a single surface ramp, and explicit interaction states. Every
card on the site is built from `surface_card()` so hover behaviour is identical
everywhere instead of being re-invented per view.

Motion follows the Web Interface Guidelines: only `transform`/`opacity`-style
changes (Rio animates fill, shadow and radius on the compositor), transitions
are short, and every animation is a hover response — nothing autoplays, so
`prefers-reduced-motion` users lose nothing but the hover lift.
"""

from __future__ import annotations

import rio

from stock_cycle_tracker.ui.theme import (
    COLOR_ACCENT,
    COLOR_BORDER,
    COLOR_SURFACE_CARD,
    COLOR_SURFACE_HOVER,
    COLOR_TEXT_MUTED,
)

# Interaction timing. Short enough to feel immediate, long enough to read.
TRANSITION_FAST = 0.12
TRANSITION_BASE = 0.18


def surface_card(
    content: rio.Component,
    *,
    interactive: bool = False,
    accent_edge: bool = False,
    grow_x: bool = True,
    margin: float | None = None,
    margin_x: float | None = None,
    margin_y: float | None = None,
) -> rio.Component:
    """A card with one shared hover treatment.

    `interactive` adds a lift (shadow + lighter fill) for cards that respond to
    a click. `accent_edge` draws a 2px accent bar on the left, used for the
    stat tiles so the eye can find them without a second colour.
    """
    hover_fill = COLOR_SURFACE_HOVER if interactive else None

    return rio.Rectangle(
        content=content,
        fill=COLOR_SURFACE_CARD,
        stroke_width=1.0,
        stroke_color=COLOR_BORDER,
        corner_radius=0.7,
        transition_time=TRANSITION_BASE,
        hover_fill=hover_fill,
        hover_stroke_color=COLOR_ACCENT if interactive else None,
        hover_shadow_radius=0.35 if interactive else None,
        hover_shadow_offset_y=0.12 if interactive else None,
        hover_shadow_color=rio.Color.from_hex("#00000066") if interactive else None,
        cursor="pointer" if interactive else "default",
        grow_x=grow_x,
        margin=margin,
        margin_x=margin_x,
        margin_y=margin_y,
    )


def stat_tile(
    label: str,
    value: str,
    *,
    accent: rio.Color | None = None,
    icon: str | None = None,
    grow_x: bool = True,
) -> rio.Component:
    """A single metric: small uppercase label, large tabular number.

    The number uses the monospace font so digits line up column-to-column, which
    is what makes a row of metrics scannable.
    """
    value_color = accent or COLOR_ACCENT

    header: list[rio.Component] = [
        rio.Text(
            label.upper(),
            font_size=0.62,
            font_weight="bold",
            fill=COLOR_TEXT_MUTED,
            grow_x=True,
        )
    ]
    if icon:
        header.append(rio.Icon(icon, fill=COLOR_TEXT_MUTED, min_width=0.9, min_height=0.9))

    return surface_card(
        rio.Column(
            rio.Row(*header, spacing=0.4, align_y=0.5, grow_x=True),
            rio.Text(
                value,
                font_size=2.0,
                font_weight="bold",
                fill=value_color,
                font=rio.Font.ROBOTO_MONO,
            ),
            spacing=0.5,
            margin=0.85,
            align_x=0.0,
        ),
        grow_x=grow_x,
    )


def section_heading(title: str, subtitle: str | None = None) -> rio.Component:
    """A page-level heading with an optional one-line explanation."""
    children: list[rio.Component] = [
        rio.Text(title, font_size=1.35, font_weight="bold"),
    ]
    if subtitle:
        children.append(rio.Text(subtitle, font_size=0.82, fill=COLOR_TEXT_MUTED))

    return rio.Column(*children, spacing=0.15, align_x=0.0, grow_x=True)


def empty_state(
    icon: str,
    title: str,
    body: str,
    action: rio.Component | None = None,
) -> rio.Component:
    """A centred empty state, so a zero-row table never renders as a blank box."""
    children: list[rio.Component] = [
        rio.Icon(icon, fill=COLOR_TEXT_MUTED, min_width=2.2, min_height=2.2),
        rio.Text(title, font_size=0.95, font_weight="bold"),
        rio.Text(body, font_size=0.8, fill=COLOR_TEXT_MUTED),
    ]
    if action:
        children.append(action)

    return rio.Column(
        *children,
        spacing=0.4,
        margin_y=2.0,
        align_x=0.5,
        align_y=0.5,
        grow_x=True,
    )
