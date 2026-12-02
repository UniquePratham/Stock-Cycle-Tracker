"""Design system: layout primitives, typography and motion.

Every screen is assembled from these, so a card, a metric and a section heading
look the same everywhere. The rules that matter:

* **One accent.** It marks the thing to act on — the primary button, the active
  tab, a focused field. It is never a large fill.
* **Hairline borders, not shadows.** Depth comes from a 1px border and a
  slightly raised fill. Shadows are reserved for things that float.
* **Numbers are tabular.** Figures use the monospace face so columns line up and
  a changing value does not shift its neighbours.
* **Motion is a response, never a performance.** Transitions are 120–200ms and
  fire on hover or state change only.

Colours come from `tokens(session)`, so every primitive works in both themes.
"""

from __future__ import annotations

from typing import Optional, Sequence

import rio

from stock_cycle_tracker.ui.theme import Tokens, tokens

# Interaction timing. Short enough to feel immediate, long enough to read.
TRANSITION_FAST = 0.12
TRANSITION_BASE = 0.18
TRANSITION_SLOW = 0.28

# Rio measures `stroke_width` in font-height units, not pixels, so `1.0` paints a
# 16px border. A hairline is one device pixel at the default font size.
HAIRLINE = 0.0625

# Type scale. A 1.25 ratio, rounded to values that render cleanly.
SIZE_DISPLAY = 2.6
SIZE_H1 = 1.9
SIZE_H2 = 1.35
SIZE_H3 = 1.05
SIZE_BODY = 0.9
SIZE_SMALL = 0.78
SIZE_LABEL = 0.68

# Layout
SIDEBAR_WIDTH = 15.5
CONTENT_MAX_WIDTH = 96.0
PAGE_GUTTER = 1.6
PAGE_GUTTER_MOBILE = 0.7

MONO = rio.Font.from_google_fonts("JetBrains Mono")


def mono(text: str, **kwargs) -> rio.Text:
    """A tabular figure. Every number in the product goes through this."""
    kwargs.setdefault("font", MONO)
    return rio.Text(text, **kwargs)


def content_width(session: rio.Session, *, rail: float = 0.0, gutter: float = 0.0) -> float:
    """The usable width of the content column, in font-height units.

    A `Text` with `overflow="wrap"` shrinks to its longest word unless it is
    given a width, and `window_width` is in font-height units rather than
    pixels. Both facts make this conversion necessary on every page.
    """
    px_per_unit = session.pixels_per_font_height or 16.0
    viewport_px = session.window_width * px_per_unit
    rail_px = rail * px_per_unit
    return max(12.0, (viewport_px - rail_px - gutter) / px_per_unit)


def rail_width(session: rio.Session) -> float:
    """The navigation rail's current width, in font-height units.

    The rail can be collapsed, so a page cannot assume the expanded width. It
    publishes its state on the session, and this reads it back. A page that
    assumed the expanded width would overflow the moment the rail folded.
    """
    from stock_cycle_tracker.ui.shell import SIDEBAR_COLLAPSED_WIDTH, SIDEBAR_WIDTH

    try:
        collapsed = bool(getattr(session, "sidebar_collapsed", False))
    except Exception:
        collapsed = False
    return SIDEBAR_COLLAPSED_WIDTH if collapsed else SIDEBAR_WIDTH


def surface_card(
    content: rio.Component,
    t: Tokens,
    *,
    interactive: bool = False,
    raised: bool = False,
    accent_edge: bool = False,
    grow_x: bool = True,
    grow_y: bool = False,
    margin: Optional[float] = None,
    margin_x: Optional[float] = None,
    margin_y: Optional[float] = None,
    padding: float = 1.0,
    min_width: float = 0.0,
) -> rio.Component:
    """A card with one shared hover treatment.

    `interactive` adds a lift for cards that respond to a click. `raised` uses
    the elevated surface, for cards that sit on top of another card.
    `accent_edge` draws a 2px accent bar on the left, used to mark the primary
    metric in a row without adding a second colour.
    """
    fill = t.surface_raised if raised else t.surface

    if accent_edge:
        inner: rio.Component = rio.Row(
            rio.Rectangle(
                fill=t.accent,
                min_width=0.14,
                corner_radius=(0.5, 0, 0, 0.5),
                grow_y=True,
            ),
            rio.Column(content, margin=padding, grow_x=True, align_y=0.0),
            spacing=0,
            grow_x=True,
        )
    else:
        # `align_y=0.0` keeps the card at its natural height. Without it Rio
        # spreads any leftover height across every child, which stretches the
        # rows and turns each hairline rule into a band.
        inner = rio.Column(content, margin=padding, grow_x=True, align_y=0.0)

    return rio.Rectangle(
        content=inner,
        fill=fill,
        stroke_width=HAIRLINE,
        stroke_color=t.border,
        corner_radius=0.5,
        transition_time=TRANSITION_BASE,
        hover_fill=t.surface_hover if interactive else None,
        hover_stroke_color=t.border_strong if interactive else None,
        hover_shadow_radius=0.3 if interactive else None,
        hover_shadow_offset_y=0.1 if interactive else None,
        hover_shadow_color=t.shadow if interactive else None,
        cursor="pointer" if interactive else "default",
        grow_x=grow_x,
        grow_y=grow_y,
        margin=margin,
        margin_x=margin_x,
        margin_y=margin_y,
        # No `min_width` here. A card fills the column it is given; stating a
        # width makes it wider than that column once its own padding is added.
        min_width=0,
    )


def metric(
    label: str,
    value: str,
    t: Tokens,
    *,
    color: Optional[rio.Color] = None,
    caption: Optional[str] = None,
    icon: Optional[str] = None,
    size: float = 1.9,
    width: float = 0.0,
) -> rio.Component:
    """A single figure: a quiet label, a large tabular number, an optional note."""
    header: list[rio.Component] = [
        rio.Text(
            label.upper(),
            font_size=SIZE_LABEL,
            font_weight="bold",
            fill=t.text_muted,
            overflow="wrap",
            min_width=width,
            grow_x=True,
        )
    ]
    if icon:
        header.append(rio.Icon(icon, fill=t.text_dim, min_width=0.8, min_height=0.8))

    children: list[rio.Component] = [
        rio.Row(*header, spacing=0.4, align_y=0.5, grow_x=True),
        mono(
            value,
            font_size=size,
            font_weight="bold",
            fill=color or t.text,
            overflow="wrap",
            min_width=width,
        ),
    ]
    if caption:
        children.append(
            rio.Text(
                caption,
                font_size=SIZE_SMALL,
                fill=t.text_dim,
                overflow="wrap",
                min_width=width,
            )
        )

    return rio.Column(*children, spacing=0.3, align_x=0.0, grow_x=True)


def section_heading(
    title: str,
    t: Tokens,
    subtitle: Optional[str] = None,
    *,
    width: float = 0.0,
    actions: Optional[Sequence[rio.Component]] = None,
) -> rio.Component:
    """A section title with an optional one-line explanation and actions.

    `width` is the width of the whole heading. A wrapped `Text` shrinks to its
    longest word without one, so the title is given the full width and the
    subtitle the same, rather than leaving both to their min-content size.
    """
    left = rio.Column(
        rio.Text(
            title,
            font_size=SIZE_H2,
            font_weight="bold",
            fill=t.text,
            overflow="wrap",
            min_width=width,
        ),
        *(
            [
                rio.Text(
                    subtitle,
                    font_size=SIZE_BODY,
                    fill=t.text_muted,
                    overflow="wrap",
                    min_width=width,
                )
            ]
            if subtitle
            else []
        ),
        spacing=0.1,
        align_x=0.0,
        grow_x=True,
    )

    if not actions:
        return left

    return rio.Row(
        left,
        rio.Row(*actions, spacing=0.4, align_y=0.5),
        spacing=0.8,
        align_y=0.5,
        grow_x=True,
    )


def eyebrow(text: str, t: Tokens, *, color: Optional[rio.Color] = None) -> rio.Component:
    """A small tracked-caps label that sits above a heading."""
    return rio.Text(
        text.upper(),
        font_size=SIZE_LABEL,
        font_weight="bold",
        fill=color or t.accent,
        all_caps=True,
    )


def empty_state(
    icon: str,
    title: str,
    body: str,
    t: Tokens,
    action: Optional[rio.Component] = None,
    *,
    width: float = 0.0,
) -> rio.Component:
    """A centred empty state, so a zero-row table never renders as a blank box.

    `width` is the width of the *container* this sits in, not the page. A
    `Text`'s `min_width` propagates up through every ancestor, so passing the
    page width into a half-width column forces the page to be wider than the
    viewport. Leave it at 0 when the parent already has a definite width.
    """
    children: list[rio.Component] = [
        rio.Icon(icon, fill=t.text_dim, min_width=1.8, min_height=1.8),
        rio.Text(
            title,
            font_size=SIZE_H3,
            font_weight="bold",
            fill=t.text,
            align_x=0.5,
            overflow="wrap",
            min_width=width,
        ),
        rio.Text(
            body,
            font_size=SIZE_BODY,
            fill=t.text_muted,
            align_x=0.5,
            overflow="wrap",
            min_width=width,
        ),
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
        # A centred empty state must be able to shrink inside a half-width card.
        # Without this its text's min-content width propagates up and widens the
        # page.
        min_width=0,
    )


def divider(t: Tokens, *, margin_y: float = 0.0) -> rio.Component:
    """A hairline rule.

    `rio.Separator` is the framework's own rule and paints exactly one pixel.
    A `Rectangle` with `grow_x` inside a column absorbs the column's leftover
    height instead, which turned every rule into a 14px band.
    """
    return rio.Separator(color=t.border, margin_y=margin_y, grow_x=True)


def badge(
    text: str,
    color: rio.Color,
    t: Tokens,
    *,
    icon: Optional[str] = None,
    filled: bool = False,
) -> rio.Component:
    """A small status chip.

    Outlined by default so a row of them stays quiet; `filled` is for the one
    badge that must win attention. The text is always the label, never colour
    alone, so the meaning survives a greyscale screenshot.
    """
    children: list[rio.Component] = []
    if icon:
        children.append(rio.Icon(icon, fill=color if not filled else t.surface, min_width=0.7, min_height=0.7))
    children.append(
        rio.Text(
            text,
            font_size=SIZE_LABEL,
            font_weight="bold",
            fill=color if not filled else t.surface,
            all_caps=True,
            # A badge is a chip, not a column: it must stay on one line and
            # shrink to its text instead of forcing the row wider than its cell.
            overflow="nowrap",
            min_width=0.0,
            grow_x=False,
        )
    )

    return rio.Row(
        rio.Rectangle(
            content=rio.Row(*children, spacing=0.22, align_y=0.5, margin_x=0.4, margin_y=0.1),
            # `None` is no fill. A fully transparent colour still paints in some
            # renderers, which turned every outlined badge into a solid block.
            fill=color if filled else None,
            stroke_width=0.0 if filled else HAIRLINE,
            stroke_color=color,
            corner_radius=0.25,
            grow_x=False,
            grow_y=False,
            # A chip hugs its text. Without this the rectangle stretches to the
            # row's height and reads as a tall box rather than a label.
            align_y=0.5,
        ),
        align_x=0.0,
        align_y=0.5,
        grow_x=False,
        grow_y=False,
    )


def field_label(text: str, t: Tokens) -> rio.Component:
    """The label above an input. One style, everywhere."""
    return rio.Text(
        text.upper(),
        font_size=SIZE_LABEL,
        font_weight="bold",
        fill=t.text_muted,
        all_caps=True,
        overflow="wrap",
        min_width=0.0,
    )


def helper_text(text: str, t: Tokens, *, width: float = 0.0) -> rio.Component:
    """Quiet supporting copy under a control."""
    return rio.Text(
        text,
        font_size=SIZE_SMALL,
        fill=t.text_dim,
        overflow="wrap",
        min_width=width,
    )


def notice(
    message: str,
    t: Tokens,
    *,
    tone: str = "info",
    width: float = 0.0,
) -> rio.Component:
    """An inline message. `tone` is one of info, success, error, warning."""
    color = {
        "info": t.accent,
        "success": t.up,
        "error": t.down,
        "warning": t.accent,
    }.get(tone, t.accent)
    icon = {
        "info": "material/info",
        "success": "material/check-circle",
        "error": "material/error",
        "warning": "material/warning",
    }.get(tone, "material/info")

    return rio.Rectangle(
        content=rio.Row(
            rio.Icon(icon, fill=color, min_width=0.95, min_height=0.95),
            rio.Text(
                message,
                font_size=SIZE_SMALL,
                fill=t.text,
                overflow="wrap",
                min_width=width,
                grow_x=True,
            ),
            spacing=0.4,
            margin_x=0.6,
            margin_y=0.4,
            align_y=0.5,
            grow_x=True,
        ),
        fill=t.surface_raised,
        stroke_width=HAIRLINE,
        stroke_color=color,
        corner_radius=0.35,
        grow_x=True,
    )


def skeleton_row(t: Tokens, *, width: float = 0.0, height: float = 0.7) -> rio.Component:
    """A placeholder bar for a loading table or list."""
    return rio.Rectangle(
        fill=t.surface_hover,
        min_height=height,
        min_width=width,
        corner_radius=0.15,
        grow_x=width == 0.0,
    )


def table_header(
    labels: Sequence[str],
    proportions: Sequence[float],
    t: Tokens,
    *,
    spacing: float = 0.6,
) -> rio.Component:
    """The header row of a data table, sharing the body's column proportions."""
    return rio.Row(
        *[
            rio.Text(
                label.upper(),
                font_size=SIZE_LABEL,
                font_weight="bold",
                fill=t.text_muted,
                overflow="wrap",
                min_width=0.0,
            )
            for label in labels
        ],
        proportions=list(proportions),
        spacing=spacing,
        margin_x=0.8,
        margin_y=0.45,
        grow_x=True,
    )


def table_row(
    cells: Sequence[rio.Component],
    proportions: Sequence[float],
    t: Tokens,
    *,
    spacing: float = 0.6,
    on_press=None,
) -> rio.Component:
    """One body row. Hover is the only motion, so a long table stays calm.

    `Card` is the pressable surface: `Rectangle` has no `on_press`, so a row
    built from one cannot be clicked. The card's colour is stated explicitly
    because the theme's `neutral` palette is a light surface.
    """
    return rio.Card(
        rio.Row(
            *cells,
            proportions=list(proportions),
            spacing=spacing,
            margin_x=0.8,
            margin_y=0.5,
            align_y=0.5,
            grow_x=True,
        ),
        color=t.surface,
        corner_radius=0.35,
        ripple=on_press is not None,
        on_press=on_press,
        grow_x=True,
    )
