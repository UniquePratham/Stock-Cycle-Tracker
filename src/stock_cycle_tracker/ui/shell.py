"""Application shell: a fixed sidebar beside a scrolling content column.

The previous layout was a top navbar over a stack of full-width cards, which is
why every page read as the same wall of boxes. A vertical rail puts navigation
and identity in one place and frees the content column to use its full height,
so a page can open with a wide hero panel instead of a row of equal tiles.
"""

from __future__ import annotations

from typing import Callable, Optional

import rio

from stock_cycle_tracker.domain.user import User
from stock_cycle_tracker.ui.design import (
    SIZE_LABEL,
    SIZE_SMALL,
    TRANSITION_BASE,
)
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

SIDEBAR_WIDTH = 15.5


class NavItem(rio.Component):
    """One row in the sidebar rail."""

    label: str
    icon: str
    is_active: bool
    on_press: Callable[[], None]

    def build(self) -> rio.Component:
        color = COLOR_ACCENT if self.is_active else COLOR_TEXT_MUTED
        fill = COLOR_SURFACE_HOVER if self.is_active else rio.Color.from_hex("#00000000")

        # `Rectangle` has no `on_press`; a `Card` is the pressable surface.
        return rio.Card(
            rio.Row(
                rio.Icon(self.icon, fill=color, min_width=1.05, min_height=1.05),
                rio.Text(
                    self.label,
                    font_size=SIZE_SMALL,
                    font_weight="bold" if self.is_active else "normal",
                    fill=COLOR_TEXT_PRIMARY if self.is_active else COLOR_TEXT_MUTED,
                    overflow="wrap",
                    min_width=6.0,
                    grow_x=True,
                ),
                spacing=0.55,
                margin_x=0.6,
                margin_y=0.42,
                align_y=0.5,
                grow_x=True,
            ),
            color="neutral",
            corner_radius=0.45,
            ripple=True,
            on_press=self.on_press,
            grow_x=True,
        )


def sidebar(
    *,
    user: Optional[User],
    active_page: str,
    on_navigate: Callable[[str], None],
    on_sign_out: Callable[[], None],
    on_toggle_theme: Callable[[], None],
    is_dark_mode: bool,
) -> rio.Component:
    """The left rail: brand, navigation, and the signed-in identity."""
    nav_items = [
        ("Dashboard", "material/dashboard", "dashboard"),
        ("Cycles", "material/calendar-month", "manage_cycles"),
        ("Excel", "material/table-view", "excel"),
        ("Alerts", "material/notifications", "alerts"),
    ]

    brand = rio.Row(
        rio.Rectangle(
            content=rio.Icon(
                "material/candlestick-chart",
                fill=rio.Color.from_hex("#0A0E14"),
                min_width=1.0,
                min_height=1.0,
            ),
            fill=COLOR_ACCENT,
            corner_radius=0.4,
            margin=0.28,
        ),
        rio.Column(
            rio.Text(
                "CYCLE TRACKER",
                font_size=SIZE_SMALL,
                font_weight="bold",
                fill=COLOR_TEXT_PRIMARY,
                all_caps=True,
                overflow="wrap",
                min_width=7.0,
            ),
            spacing=0.0,
            grow_x=True,
        ),
        spacing=0.4,
        align_y=0.5,
        margin_x=0.5,
        margin_y=0.4,
        grow_x=True,
    )

    nav = rio.Column(
        *[
            NavItem(
                label=label,
                icon=icon,
                is_active=active_page == page,
                on_press=lambda p=page: on_navigate(p),
            )
            for label, icon, page in nav_items
        ],
        spacing=0.15,
        margin_x=0.4,
        grow_x=True,
    )

    footer: list[rio.Component] = []
    if user is not None:
        av = user.avatar
        footer.append(
            rio.Rectangle(
                content=rio.Row(
                    rio.Icon(
                        av.icon,
                        fill=rio.Color.from_hex(av.color_hex),
                        min_width=1.15,
                        min_height=1.15,
                    ),
                    rio.Column(
                        rio.Text(
                            user.display_name,
                            font_size=SIZE_SMALL,
                            font_weight="bold",
                            fill=COLOR_TEXT_PRIMARY,
                            overflow="wrap",
                            min_width=5.5,
                        ),
                        rio.Text(
                            av.name,
                            font_size=SIZE_LABEL,
                            fill=COLOR_TEXT_DIM,
                            overflow="wrap",
                            min_width=5.5,
                        ),
                        spacing=0.0,
                        grow_x=True,
                    ),
                    spacing=0.4,
                    margin_x=0.5,
                    margin_y=0.35,
                    align_y=0.5,
                    grow_x=True,
                ),
                fill=COLOR_SURFACE_RAISED,
                corner_radius=0.45,
                grow_x=True,
            )
        )

    footer.append(
        rio.Row(
            rio.IconButton(
                icon="material/dark-mode" if is_dark_mode else "material/light-mode",
                style="minor",
                color="neutral",
                min_size=1.9,
                on_press=on_toggle_theme,
            ),
            rio.Spacer(),
            rio.IconButton(
                icon="material/logout",
                style="minor",
                color="danger",
                min_size=1.9,
                on_press=on_sign_out,
            )
            if user is not None
            else rio.Column(min_height=0.0),
            spacing=0.2,
            align_y=0.5,
            margin_x=0.5,
            margin_y=0.3,
            grow_x=True,
        )
    )

    return rio.Rectangle(
        content=rio.Column(
            brand,
            rio.Rectangle(fill=COLOR_BORDER, min_height=0.06, margin_x=0.5),
            nav,
            rio.Spacer(),
            *footer,
            spacing=0.5,
            margin_y=0.4,
            grow_x=True,
            grow_y=True,
        ),
        fill=COLOR_SURFACE_CARD,
        stroke_width=0.0,
        corner_radius=0.0,
        min_width=SIDEBAR_WIDTH,
        grow_y=True,
    )


def page_header(
    title: str,
    subtitle: str,
    *,
    actions: Optional[list[rio.Component]] = None,
    width: float = 0.0,
) -> rio.Component:
    """The bar above a page's content: title on the left, actions on the right."""
    left = rio.Column(
        rio.Text(
            title,
            font_size=1.75,
            font_weight="bold",
            overflow="wrap",
            min_width=width,
        ),
        rio.Text(
            subtitle,
            font_size=SIZE_SMALL,
            fill=COLOR_TEXT_MUTED,
            overflow="wrap",
            min_width=width,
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
