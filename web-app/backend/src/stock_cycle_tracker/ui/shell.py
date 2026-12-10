"""Application shell: a dark navigation rail beside a light content column.

The rail is the one dark surface in the product. It holds identity and
navigation, which frees the content column to be a document: a light canvas, a
page header, then the data. That contrast is what makes the app read as a
research workstation rather than a stack of cards.

The rail collapses to an icon strip. `rio.Switcher` animates the width change
between the two variants, so the content column slides rather than jumping.

Below the rail breakpoint the same navigation becomes a compact top bar with a
drawer, so a phone keeps the full content width.
"""

from __future__ import annotations

from typing import Callable, Optional, Sequence

import rio

from stock_cycle_tracker.domain.user import User
from stock_cycle_tracker.ui.design import (
    HAIRLINE,
    SIZE_BODY,
    SIZE_LABEL,
    SIZE_SMALL,
    TRANSITION_BASE,
    divider,
)
from stock_cycle_tracker.ui.theme import DARK_TOKENS, Tokens, tokens

SIDEBAR_WIDTH = 15.5
# Wide enough for a 1.0 icon plus its padding and the collapse toggle.
SIDEBAR_COLLAPSED_WIDTH = 4.4
# How long the rail takes to slide between the two widths.
SIDEBAR_TRANSITION = 0.24

# The product's navigation, in one place. `page` is the internal page name the
# root component routes on.
NAV_ITEMS: list[tuple[str, str, str]] = [
    ("Dashboard", "material/space_dashboard", "dashboard"),
    ("Cycles", "material/event_repeat", "manage_cycles"),
    ("Excel", "material/table_view", "excel"),
    ("Alerts", "material/notifications_active", "alerts"),
]

_TRANSPARENT = rio.Color.from_hex("#00000000")


class NavItem(rio.Component):
    """One row in the navigation rail.

    Collapsed, the label is dropped and the icon is centred with a tooltip, so
    the rail stays usable without its text.
    """

    label: str
    icon: str
    is_active: bool
    on_press: Callable[[], None]
    collapsed: bool = False

    def build(self) -> rio.Component:
        t = DARK_TOKENS
        # The rail is always dark, so its text must come from the dark palette's
        # *text* colour. `surface` is a dark fill in that palette, which made the
        # active label dark-on-dark.
        color = t.text if self.is_active else t.nav_text

        icon = rio.Icon(self.icon, fill=color, min_width=1.0, min_height=1.0)

        if self.collapsed:
            body: rio.Component = rio.Row(
                icon,
                align_x=0.5,
                align_y=0.5,
                margin_x=0.55,
                margin_y=0.45,
                grow_x=True,
            )
        else:
            body = rio.Row(
                icon,
                rio.Text(
                    self.label,
                    font_size=SIZE_SMALL,
                    font_weight="bold" if self.is_active else "normal",
                    fill=color,
                    overflow="nowrap",
                    grow_x=True,
                ),
                spacing=0.55,
                margin_x=0.55,
                margin_y=0.4,
                align_y=0.5,
                grow_x=True,
            )

        # `Card` is the pressable surface, and its `color` accepts a raw colour.
        # The theme's `neutral` palette is light, so it must be stated here or
        # every rail item paints a white block on the dark rail.
        #
        # The active fill is the accent, not `nav_active`: `nav_active` is only a
        # shade lighter than the rail, so an active icon drawn in `text` on it
        # reads as a dark blob. The accent gives the active row a clear marker in
        # both the expanded and collapsed states.
        card = rio.Card(
            body,
            color=t.accent if self.is_active else t.nav,
            corner_radius=0.3,
            ripple=True,
            on_press=self.on_press,
            grow_x=True,
        )

        if not self.collapsed:
            return card

        return rio.Tooltip(
            anchor=card,
            tip=self.label,
            position="right",
            gap=0.4,
        )


def _brand(t: Tokens, collapsed: bool) -> rio.Component:
    """The product mark. Collapsed, only the icon tile remains."""
    tile = rio.Rectangle(
        content=rio.Icon(
            "material/candlestick_chart",
            fill=t.nav,
            min_width=0.95,
            min_height=0.95,
        ),
        fill=t.accent,
        corner_radius=0.25,
        margin=0.26,
    )

    if collapsed:
        return rio.Row(
            tile,
            align_x=0.5,
            margin_y=0.5,
            grow_x=True,
        )

    return rio.Row(
        tile,
        rio.Column(
            rio.Text(
                "CYCLE TRACKER",
                font_size=SIZE_SMALL,
                font_weight="bold",
                fill=t.text,
                all_caps=True,
                overflow="nowrap",
            ),
            rio.Text(
                "Annual analysis",
                font_size=SIZE_LABEL,
                fill=t.nav_text,
                overflow="nowrap",
            ),
            spacing=0.0,
            grow_x=True,
        ),
        spacing=0.4,
        align_y=0.5,
        margin_x=0.45,
        margin_y=0.5,
        grow_x=True,
    )


def _collapse_toggle(
    t: Tokens,
    collapsed: bool,
    on_toggle_collapse: Callable[[], None],
) -> rio.Component:
    """The control that folds the rail. It stays in the same place in both
    states, so the target does not move under the pointer."""
    if collapsed:
        return rio.Row(
            rio.IconButton(
                icon="material/keyboard_double_arrow_right",
                style="plain-text",
                color=_TRANSPARENT,
                min_size=1.8,
                on_press=on_toggle_collapse,
                accessibility_label="Expand the navigation",
            ),
            align_x=0.5,
            margin_y=0.15,
            grow_x=True,
        )

    return rio.Row(
        rio.IconButton(
            icon="material/keyboard_double_arrow_left",
            style="plain-text",
            color=_TRANSPARENT,
            min_size=1.8,
            on_press=on_toggle_collapse,
            accessibility_label="Collapse the navigation",
        ),
        rio.Text(
            "Collapse",
            font_size=SIZE_LABEL,
            fill=t.nav_text,
            overflow="nowrap",
            grow_x=True,
        ),
        spacing=0.3,
        align_y=0.5,
        margin_x=0.45,
        margin_y=0.15,
        grow_x=True,
    )


def _identity(t: Tokens, user: Optional[User], collapsed: bool) -> Optional[rio.Component]:
    """The signed-in account. Collapsed, it is the avatar alone."""
    if user is None:
        return None

    avatar = user.avatar
    icon = rio.Icon(
        avatar.icon,
        fill=rio.Color.from_hex(avatar.color_hex),
        min_width=1.1,
        min_height=1.1,
    )

    if collapsed:
        block = rio.Row(
            icon,
            align_x=0.5,
            margin_x=0.45,
            margin_y=0.4,
            grow_x=True,
        )
    else:
        block = rio.Row(
            icon,
            rio.Column(
                rio.Text(
                    user.display_name,
                    font_size=SIZE_SMALL,
                    font_weight="bold",
                    fill=t.text,
                    overflow="nowrap",
                    grow_x=True,
                ),
                rio.Text(
                    avatar.role,
                    font_size=SIZE_LABEL,
                    fill=t.nav_text,
                    overflow="nowrap",
                    grow_x=True,
                ),
                spacing=0.0,
                grow_x=True,
            ),
            spacing=0.4,
            margin_x=0.45,
            margin_y=0.35,
            align_y=0.5,
            grow_x=True,
        )

    card = rio.Rectangle(
        content=block,
        fill=t.nav_active,
        corner_radius=0.3,
        grow_x=True,
    )

    if not collapsed:
        return card

    return rio.Tooltip(
        anchor=card,
        tip=f"{user.display_name} · {avatar.role}",
        position="right",
        gap=0.4,
    )


def _footer_actions(
    t: Tokens,
    user: Optional[User],
    is_dark_mode: bool,
    on_toggle_theme: Callable[[], None],
    on_sign_out: Callable[[], None],
    collapsed: bool,
) -> rio.Component:
    theme_button = rio.IconButton(
        icon="material/dark_mode" if is_dark_mode else "material/light_mode",
        style="plain-text",
        color=_TRANSPARENT,
        min_size=1.8,
        on_press=on_toggle_theme,
        accessibility_label="Switch to light theme" if is_dark_mode else "Switch to dark theme",
    )
    sign_out_button = (
        rio.IconButton(
            icon="material/logout",
            style="plain-text",
            color=_TRANSPARENT,
            min_size=1.8,
            on_press=on_sign_out,
            accessibility_label="Sign out",
        )
        if user is not None
        else rio.Column(min_height=0.0)
    )

    if collapsed:
        # Two 1.8 buttons plus spacing do not fit the narrow rail side by side,
        # so they stack. The rail is 4.4 units wide and each button is 1.8, which
        # leaves room for the icon without clipping.
        return rio.Column(
            theme_button,
            sign_out_button,
            spacing=0.1,
            align_x=0.5,
            margin_y=0.2,
            grow_x=True,
        )

    return rio.Row(
        theme_button,
        rio.Spacer(),
        sign_out_button,
        spacing=0.2,
        align_y=0.5,
        margin_x=0.45,
        margin_y=0.25,
        grow_x=True,
    )


def _rail(
    *,
    user: Optional[User],
    active_page: str,
    on_navigate: Callable[[str], None],
    on_sign_out: Callable[[], None],
    on_toggle_theme: Callable[[], None],
    on_toggle_collapse: Callable[[], None],
    is_dark_mode: bool,
    collapsed: bool,
) -> rio.Component:
    """One state of the rail. `sidebar` animates between the two."""
    # The rail is always dark, so it uses the dark token set regardless of the
    # content theme. That is what keeps the contrast stable in light mode.
    t = DARK_TOKENS

    nav = rio.Column(
        *[
            NavItem(
                label=label,
                icon=icon,
                is_active=active_page == page,
                on_press=lambda p=page: on_navigate(p),
                collapsed=collapsed,
            )
            for label, icon, page in NAV_ITEMS
        ],
        spacing=0.12,
        margin_x=0.35,
        grow_x=True,
    )

    footer: list[rio.Component] = []
    identity = _identity(t, user, collapsed)
    if identity is not None:
        footer.append(identity)
    footer.append(
        _footer_actions(t, user, is_dark_mode, on_toggle_theme, on_sign_out, collapsed)
    )

    return rio.Rectangle(
        content=rio.Column(
            _brand(t, collapsed),
            divider(t),
            _collapse_toggle(t, collapsed, on_toggle_collapse),
            nav,
            rio.Spacer(),
            *footer,
            spacing=0.35,
            margin_y=0.35,
            grow_x=True,
            grow_y=True,
        ),
        fill=t.nav,
        stroke_width=0.0,
        corner_radius=0.0,
        min_width=SIDEBAR_COLLAPSED_WIDTH if collapsed else SIDEBAR_WIDTH,
        grow_y=True,
    )


def sidebar(
    *,
    user: Optional[User],
    active_page: str,
    on_navigate: Callable[[str], None],
    on_sign_out: Callable[[], None],
    on_toggle_theme: Callable[[], None],
    on_toggle_collapse: Callable[[], None],
    is_dark_mode: bool,
    is_collapsed: bool,
) -> rio.Component:
    """The left rail, animated between its expanded and collapsed widths.

    `Switcher` is what makes the transition smooth: it cross-fades the content
    and animates the container's size to match, so the content column slides
    instead of jumping when the rail folds.
    """
    shared = dict(
        user=user,
        active_page=active_page,
        on_navigate=on_navigate,
        on_sign_out=on_sign_out,
        on_toggle_theme=on_toggle_theme,
        on_toggle_collapse=on_toggle_collapse,
        is_dark_mode=is_dark_mode,
    )

    return rio.Switcher(
        content=_rail(collapsed=is_collapsed, **shared),
        transition_time=SIDEBAR_TRANSITION,
    )


def page_header(
    title: str,
    subtitle: str,
    t: Tokens,
    *,
    actions: Optional[Sequence[rio.Component]] = None,
    width: float = 0.0,
    is_mobile: bool = False,
) -> rio.Component:
    """The bar above a page's content: title on the left, actions on the right.

    `width` is the width of the whole header, not of the title column. Giving
    the title column the full width and then placing actions beside it makes the
    header's minimum width the page width *plus* the actions, which pushes the
    page past the viewport. The title column is left to fill whatever the row
    has left, and the row carries the width.
    """
    left = rio.Column(
        rio.Text(
            title,
            font_size=1.5 if is_mobile else 1.75,
            font_weight="bold",
            fill=t.text,
            overflow="wrap",
            # A wrapped `Text` shrinks to its longest word without a width. On a
            # phone the header is the full content width; on desktop it reserves
            # room for the actions on the right.
            min_width=width if is_mobile else max(8.0, width - 20.0),
        ),
        rio.Text(
            subtitle,
            font_size=SIZE_SMALL if is_mobile else SIZE_BODY,
            fill=t.text_muted,
            overflow="wrap",
            min_width=width if is_mobile else max(8.0, width - 20.0),
        ),
        spacing=0.1,
        align_x=0.0,
        grow_x=True,
        min_width=0,
    )

    if not actions:
        return rio.Column(
            rio.Text(
                title,
                font_size=1.5 if is_mobile else 1.75,
                font_weight="bold",
                fill=t.text,
                overflow="wrap",
                min_width=width,
            ),
            rio.Text(
                subtitle,
                font_size=SIZE_SMALL if is_mobile else SIZE_BODY,
                fill=t.text_muted,
                overflow="wrap",
                min_width=width,
            ),
            spacing=0.1,
            align_x=0.0,
            grow_x=True,
        )

    if is_mobile:
        return rio.Column(
            left,
            rio.FlowContainer(
                *actions,
                spacing=0.35,
                row_spacing=0.3,
                column_spacing=0.35,
                justify="left",
                align_y=0.5,
                grow_x=True,
            ),
            spacing=0.5,
            align_x=0.0,
            grow_x=True,
        )

    return rio.Row(
        left,
        rio.Row(*actions, spacing=0.4, align_y=0.5, grow_x=False),
        spacing=0.8,
        align_y=0.5,
        grow_x=True,
    )


def mobile_bar(
    *,
    is_dark_mode: bool,
    on_toggle_theme: Callable[[], None],
    on_toggle_menu: Callable[[], None],
    is_menu_open: bool,
) -> rio.Component:
    """The compact top bar used below the rail breakpoint."""
    t = DARK_TOKENS

    return rio.Rectangle(
        content=rio.Row(
            rio.Rectangle(
                content=rio.Icon(
                    "material/candlestick_chart",
                    fill=t.nav,
                    min_width=0.85,
                    min_height=0.85,
                ),
                fill=t.accent,
                corner_radius=0.22,
                margin=0.24,
            ),
            rio.Text(
                "CYCLE TRACKER",
                font_size=0.72,
                font_weight="bold",
                fill=t.text,
                all_caps=True,
                overflow="nowrap",
            ),
            rio.Spacer(),
            rio.IconButton(
                icon="material/dark_mode" if is_dark_mode else "material/light_mode",
                style="plain-text",
                color=_TRANSPARENT,
                min_size=1.8,
                on_press=on_toggle_theme,
                accessibility_label="Toggle theme",
            ),
            rio.IconButton(
                icon="material/close" if is_menu_open else "material/menu",
                style="plain-text",
                color=_TRANSPARENT,
                min_size=1.8,
                on_press=on_toggle_menu,
                accessibility_label="Close navigation" if is_menu_open else "Open navigation",
            ),
            spacing=0.25,
            margin_x=0.45,
            margin_y=0.25,
            align_y=0.5,
            grow_x=True,
        ),
        fill=t.nav,
        corner_radius=0.0,
        grow_x=True,
    )


def mobile_menu(
    *,
    user: Optional[User],
    active_page: str,
    on_navigate: Callable[[str], None],
    on_sign_out: Callable[[], None],
) -> rio.Component:
    """The navigation drawer shown under the mobile bar."""
    t = DARK_TOKENS

    items: list[rio.Component] = [
        NavItem(
            label=label,
            icon=icon,
            is_active=active_page == page,
            on_press=lambda p=page: on_navigate(p),
        )
        for label, icon, page in NAV_ITEMS
    ]

    if user is not None:
        items.append(divider(t, margin_y=0.2))
        items.append(
            rio.Row(
                rio.Icon(
                    user.avatar.icon,
                    fill=rio.Color.from_hex(user.avatar.color_hex),
                    min_width=1.0,
                    min_height=1.0,
                ),
                rio.Text(
                    user.display_name,
                    font_size=SIZE_SMALL,
                    font_weight="bold",
                    fill=t.surface,
                    overflow="wrap",
                    min_width=6.0,
                    grow_x=True,
                ),
                rio.Button(
                    "Sign out",
                    style="plain-text",
                    color=_TRANSPARENT,
                    min_height=1.9,
                    on_press=on_sign_out,
                ),
                spacing=0.4,
                align_y=0.5,
                margin_x=0.45,
                grow_x=True,
            )
        )

    return rio.Rectangle(
        content=rio.Column(*items, spacing=0.12, margin=0.35, grow_x=True),
        fill=t.nav,
        corner_radius=0.0,
        grow_x=True,
    )
