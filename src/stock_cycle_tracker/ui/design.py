"""Design system: surfaces, typography and motion.

Every screen is assembled from these primitives so a card, a metric and a
section heading look the same on every page. The rules that matter:

* **One accent.** Amber-gold marks the thing you should look at — the primary
  action, the active tab, a positive delta. Nothing else is coloured.
* **Hairline borders, not shadows.** Depth comes from a 1px border and a
  slightly raised fill. Shadows are reserved for things that float (dialogs,
  hover lift).
* **Numbers are tabular.** Every figure uses the monospace face so columns line
  up and a changing value does not shift its neighbours.
* **Motion is a response, never a performance.** Transitions are 120–200ms and
  only fire on hover or state change, so `prefers-reduced-motion` users lose
  nothing but the lift.
"""

from __future__ import annotations

import rio

from stock_cycle_tracker.ui.theme import (
    COLOR_ACCENT,
    COLOR_BORDER,
    COLOR_SURFACE_CARD,
    COLOR_SURFACE_HOVER,
    COLOR_SURFACE_RAISED,
    COLOR_TEXT_DIM,
    COLOR_TEXT_MUTED,
    COLOR_TEXT_PRIMARY,
)

# Interaction timing. Short enough to feel immediate, long enough to read.
TRANSITION_FAST = 0.12
TRANSITION_BASE = 0.18
TRANSITION_SLOW = 0.28

# Type scale. A 1.25 ratio, rounded to values that render cleanly.
SIZE_DISPLAY = 2.6
SIZE_H1 = 1.9
SIZE_H2 = 1.35
SIZE_H3 = 1.05
SIZE_BODY = 0.9
SIZE_SMALL = 0.78
SIZE_LABEL = 0.68


def surface_card(
    content: rio.Component,
    *,
    interactive: bool = False,
    raised: bool = False,
    accent_edge: bool = False,
    grow_x: bool = True,
    margin: float | None = None,
    margin_x: float | None = None,
    margin_y: float | None = None,
    padding: float = 0.9,
) -> rio.Component:
    """A card with one shared hover treatment.

    `interactive` adds a lift for cards that respond to a click. `raised` uses
    the elevated surface, for cards that sit on top of another card.
    `accent_edge` draws a 2px accent bar on the left, used to mark the primary
    metric in a row without adding a second colour.
    """
    fill = COLOR_SURFACE_RAISED if raised else COLOR_SURFACE_CARD

    body: rio.Component = content
    if accent_edge:
        body = rio.Row(
            rio.Rectangle(
                fill=COLOR_ACCENT,
                min_width=0.16,
                corner_radius=(0.7, 0, 0, 0.7),
                grow_y=True,
            ),
            rio.Column(content, margin=padding, grow_x=True),
            spacing=0,
            grow_x=True,
        )
        inner = body
    else:
        inner = rio.Column(content, margin=padding, grow_x=True)

    return rio.Rectangle(
        content=inner,
        fill=fill,
        stroke_width=1.0,
        stroke_color=COLOR_BORDER,
        corner_radius=0.7,
        transition_time=TRANSITION_BASE,
        hover_fill=COLOR_SURFACE_HOVER if interactive else None,
        hover_stroke_color=COLOR_ACCENT if interactive else None,
        hover_shadow_radius=0.4 if interactive else None,
        hover_shadow_offset_y=0.14 if interactive else None,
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
    caption: str | None = None,
    grow_x: bool = True,
) -> rio.Component:
    """A single metric: a quiet label, a large tabular number, an optional note.

    The number uses the monospace face so digits line up column-to-column, which
    is what makes a row of metrics scannable.
    """
    value_color = accent or COLOR_TEXT_PRIMARY

    header: list[rio.Component] = [
        rio.Text(
            label.upper(),
            font_size=SIZE_LABEL,
            font_weight="bold",
            fill=COLOR_TEXT_MUTED,
            overflow="wrap",
            min_width=4.0,
            grow_x=True,
        )
    ]
    if icon:
        header.append(rio.Icon(icon, fill=COLOR_TEXT_DIM, min_width=0.85, min_height=0.85))

    children: list[rio.Component] = [
        rio.Row(*header, spacing=0.4, align_y=0.5, grow_x=True),
        rio.Text(
            value,
            font_size=2.1,
            font_weight="bold",
            fill=value_color,
            font=rio.Font.from_google_fonts("JetBrains Mono"),
        ),
    ]
    if caption:
        children.append(
            rio.Text(caption, font_size=SIZE_SMALL, fill=COLOR_TEXT_DIM, overflow="wrap", min_width=4.0)
        )

    return surface_card(
        rio.Column(*children, spacing=0.35, align_x=0.0, grow_x=True),
        grow_x=grow_x,
        padding=0.85,
    )


def section_heading(
    title: str,
    subtitle: str | None = None,
    *,
    width: float | None = None,
) -> rio.Component:
    """A page-level heading with an optional one-line explanation."""
    children: list[rio.Component] = [
        rio.Text(
            title,
            font_size=SIZE_H2,
            font_weight="bold",
            overflow="wrap",
            min_width=width or 0,
        ),
    ]
    if subtitle:
        children.append(
            rio.Text(
                subtitle,
                font_size=SIZE_BODY,
                fill=COLOR_TEXT_MUTED,
                overflow="wrap",
                min_width=width or 0,
            )
        )

    return rio.Column(*children, spacing=0.12, align_x=0.0, grow_x=True)


def eyebrow(text: str, *, color: rio.Color | None = None) -> rio.Component:
    """A small tracked-caps label that sits above a heading."""
    return rio.Text(
        text.upper(),
        font_size=SIZE_LABEL,
        font_weight="bold",
        fill=color or COLOR_ACCENT,
        all_caps=True,
    )


def empty_state(
    icon: str,
    title: str,
    body: str,
    action: rio.Component | None = None,
    *,
    width: float | None = None,
) -> rio.Component:
    """A centred empty state, so a zero-row table never renders as a blank box."""
    children: list[rio.Component] = [
        rio.Icon(icon, fill=COLOR_TEXT_DIM, min_width=2.0, min_height=2.0),
        rio.Text(
            title,
            font_size=SIZE_H3,
            font_weight="bold",
            align_x=0.5,
            overflow="wrap",
            min_width=width or 0,
        ),
        rio.Text(
            body,
            font_size=SIZE_BODY,
            fill=COLOR_TEXT_MUTED,
            align_x=0.5,
            overflow="wrap",
            min_width=width or 0,
        ),
    ]
    if action:
        children.append(action)

    return rio.Column(
        *children,
        spacing=0.45,
        margin_y=2.2,
        align_x=0.5,
        align_y=0.5,
        grow_x=True,
    )


def divider(*, margin_y: float = 0.0) -> rio.Component:
    """A hairline rule. Cheaper than a Separator and the same colour as borders."""
    return rio.Rectangle(
        fill=COLOR_BORDER,
        min_height=0.06,
        margin_y=margin_y,
        grow_x=True,
    )


def pill(
    text: str,
    *,
    color: rio.Color,
    icon: str | None = None,
) -> rio.Component:
    """A small status chip: outlined in the status colour, no fill."""
    children: list[rio.Component] = []
    if icon:
        children.append(rio.Icon(icon, fill=color, min_width=0.75, min_height=0.75))
    children.append(
        rio.Text(text, font_size=SIZE_LABEL, font_weight="bold", fill=color, all_caps=True)
    )

    return rio.Row(
        rio.Rectangle(
            content=rio.Row(*children, spacing=0.25, align_y=0.5, margin_x=0.45, margin_y=0.14),
            fill=rio.Color.from_hex("#00000000"),
            stroke_width=1.0,
            stroke_color=color,
            corner_radius=2.0,
        ),
        align_x=0.0,
    )
