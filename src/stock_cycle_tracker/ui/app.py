"""Root Rio Application and navigation container with dual light/dark theme switching and mobile hamburger drawer."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Optional

import rio

from stock_cycle_tracker.domain.user import User
from stock_cycle_tracker.ui.components.auth_modal import AuthModal
from stock_cycle_tracker.ui.demo_flag import demo_login_enabled as _demo_login_enabled
from stock_cycle_tracker.ui.session_auth import (
    SessionCookie,
    clear_session_token,
    create_session,
    current_user,
    destroy_session,
    session_token,
    store_session_token,
)
from stock_cycle_tracker.ui.state import ServiceContainer
from stock_cycle_tracker.ui.shell import SIDEBAR_WIDTH, sidebar
from stock_cycle_tracker.ui.theme import (
    COLOR_ACCENT,
    COLOR_BG_DARK,
    COLOR_BORDER,
    COLOR_SURFACE_CARD,
    COLOR_TEXT_DIM,
    COLOR_TEXT_MUTED,
    create_app_theme,
    create_dark_theme,
    create_light_theme,
)
from stock_cycle_tracker.ui.views.alerts_view import AlertsView
from stock_cycle_tracker.ui.views.dashboard_view import DashboardView
from stock_cycle_tracker.ui.views.excel_view import ExcelView
from stock_cycle_tracker.ui.views.home_view import HomeView
from stock_cycle_tracker.ui.views.manage_cycles_view import ManageCyclesView
from stock_cycle_tracker.ui.views.stock_detail_view import StockDetailView

ASSETS_DIR = Path(__file__).parent / "assets"
FAVICON_PATH = ASSETS_DIR / "favicon.png"


def demo_login_enabled() -> bool:
    """True only when ENABLE_DEMO_LOGIN=1 is set.

    Demo login is off by default so a production deployment never ships a
    working back door.
    """
    return _demo_login_enabled()


# The URL each in-app page lives at. `stock_detail` is special-cased because its
# URL carries the symbol.
_PAGE_URLS = {
    "home": "/",
    "dashboard": "/dashboard",
    "manage_cycles": "/cycles",
    "excel": "/excel",
    "alerts": "/alerts",
}


def _url_for(page_name: str, stock_symbol: Optional[str] = None) -> str:
    """The URL for an in-app page."""
    if page_name == "stock_detail":
        return f"/chart/{stock_symbol}" if stock_symbol else "/dashboard"
    return _PAGE_URLS.get(page_name, "/dashboard")


def _page_for_url(path: str) -> tuple[str, Optional[str]]:
    """Resolve a URL path to `(page_name, stock_symbol)`.

    The URL is the single source of truth for which view renders, so a reload,
    a bookmark and a link all land in the same place.
    """
    parts = [p for p in path.split("/") if p]
    if not parts:
        return "home", None
    head = parts[0]
    if head == "chart" and len(parts) > 1:
        return "stock_detail", parts[1].upper()
    if head in ("dashboard", "cycles", "excel", "alerts"):
        return {"cycles": "manage_cycles"}.get(head, head), None
    return "home", None


class RootComponent(rio.Component):
    """Main application frame with responsive navigation bar, user authentication, avatar profiles, and local storage disclaimers."""

    active_page: str = "home"
    selected_stock: Optional[str] = None
    is_mobile_menu_open: bool = False
    is_dark_mode: bool = True
    current_user: Optional[User] = None
    is_auth_modal_open: bool = False
    auth_modal_initial_tab: str = "signin"

    def navigate(self, page_name: str, stock_symbol: Optional[str] = None) -> None:
        if self.current_user is None and page_name not in ("home",):
            self._open_signin()
            return
        self.active_page = page_name
        self.selected_stock = stock_symbol
        self.is_mobile_menu_open = False
        # Push the real URL so the address bar, Back/Forward and "Open in new
        # tab" all agree with what is on screen.
        self.session.navigate_to(_url_for(page_name, stock_symbol))

    def _toggle_mobile_menu(self) -> None:
        self.is_mobile_menu_open = not self.is_mobile_menu_open

    def _toggle_theme(self) -> None:
        self.is_dark_mode = not self.is_dark_mode
        self.session.theme = create_dark_theme() if self.is_dark_mode else create_light_theme()

    def _open_auth_modal(self, initial_tab: str = "signin") -> None:
        self.auth_modal_initial_tab = initial_tab
        self.is_auth_modal_open = True
        self.is_mobile_menu_open = False

    def _open_signin(self) -> None:
        self._open_auth_modal("signin")

    def _open_signup(self) -> None:
        self._open_auth_modal("signup")

    def _close_auth_modal(self) -> None:
        self.is_auth_modal_open = False

    def _on_auth_success(self, user: User) -> None:
        self.current_user = user
        self.is_auth_modal_open = False
        self.active_page = "dashboard"
        # Persist the login in an httponly cookie so it survives a reload and a
        # new tab. The cookie holds an opaque token; the server keeps only its
        # hash.
        #
        # A failure here must not be silent: the user would appear signed in and
        # then lose the session on the next request with no clue why. Log it and
        # keep the in-memory login, which is still usable for this connection.
        try:
            token = create_session(user)
            store_session_token(self.session, token)
        except Exception:
            logging.exception("Could not create a session cookie for %s", user.username)

    def _handle_quick_demo(self) -> None:
        """Signs in the shared demo account, only when demo mode is enabled.

        Demo login is off unless ENABLE_DEMO_LOGIN=1 is set, so a production
        deployment does not ship a working back door. There is no hardcoded
        password: the demo account is created with a random one and signed in
        directly, so nobody can log into it from the sign-in form.
        """
        if not demo_login_enabled():
            return

        container = ServiceContainer.get()
        user = container.auth_service.get_or_create_demo_user()
        if user:
            self._on_auth_success(user)

    def _sign_out(self) -> None:
        # Delete the server-side session so the cookie stops working, then clear
        # the in-memory user.
        destroy_session(session_token(self.session))
        clear_session_token(self.session)
        self.current_user = None
        self.active_page = "home"
        self.selected_stock = None

    def __init__(self, **kwargs) -> None:
        """Resolves the session and the URL's requested page, once.

        This runs before the first build, so the state it sets is stable by the
        time `build()` reads it. Doing this work inside `build()` would mutate
        state during a build, which marks the component dirty and schedules
        another build — an infinite reload loop.
        """
        super().__init__(**kwargs)

        # Rio's observable properties raise AttributeError until they have been
        # assigned, so every read here goes through a safe getter.
        def current(field: str, default=None):
            try:
                return getattr(self, field)
            except AttributeError:
                return default

        # Restore the login from the httponly session cookie, so a reload or a
        # new tab lands the user back where they were.
        restored = current("current_user")
        if restored is None:
            restored = current_user(self.session)

        # Assign every field explicitly. A property that is never assigned keeps
        # raising AttributeError, which would crash the first build.
        self.current_user = restored
        self.selected_stock = current("selected_stock")
        self.is_mobile_menu_open = bool(current("is_mobile_menu_open", False))
        self.is_dark_mode = bool(current("is_dark_mode", True))
        self.is_auth_modal_open = bool(current("is_auth_modal_open", False))
        self.auth_modal_initial_tab = current("auth_modal_initial_tab", "signin") or "signin"

        # The URL decides which view renders. Reading it here (not in `build`)
        # keeps the state stable for the whole build.
        url_page, url_stock = _page_for_url(self.session.active_page_url.path)
        self.active_page = url_page
        if url_stock:
            self.selected_stock = url_stock

        # A signed-in visitor landing on "/" goes straight to the dashboard.
        if restored is not None and self.active_page == "home":
            self.active_page = "dashboard"

    def _build_nav_button(self, label: str, icon: str, page_name: str, is_mobile: bool = False) -> rio.Component:
        is_active = self.active_page == page_name
        return rio.Button(
            label,
            icon=icon,
            shape="rounded",
            style="major" if is_active else "plain-text",
            color="primary" if is_active else "neutral",
            min_height=2.4 if is_mobile else 2.2,
            grow_x=is_mobile,
            on_press=lambda: self.navigate(page_name, None),
        )

    def build(self) -> rio.Component:
        # The sidebar needs ~15.5 font-heights; below that the rail collapses
        # into a top bar so the content keeps the full width.
        is_mobile = self.session.window_width < 62.0

        # A `Text` with `overflow="wrap"` shrinks to its longest word unless it
        # is given a width. `window_width` is in font-height units, so it is
        # converted to pixels before being used as a width.
        px_per_unit = self.session.pixels_per_font_height or 16.0
        viewport_px = self.session.window_width * px_per_unit
        rail_px = 0.0 if is_mobile else SIDEBAR_WIDTH * px_per_unit
        content_width = max(
            12.0,
            (viewport_px - rail_px - (48 if is_mobile else 96)) / px_per_unit,
        )

        # ── Auth dialog ────────────────────────────────────────────────────
        if self.is_auth_modal_open:
            return rio.Stack(
                HomeView(
                    on_open_signin=self._open_signin,
                    on_open_signup=self._open_signup,
                    on_quick_demo=self._handle_quick_demo,
                ),
                rio.Rectangle(
                    fill=rio.Color.from_hex("#000000B3"),
                    grow_x=True,
                    grow_y=True,
                ),
                # The centring wrapper must grow to fill the stack, but the
                # dialog inside it must not: a full-size child sits above the
                # dialog and swallows every click.
                rio.Column(
                    AuthModal(
                        active_tab=self.auth_modal_initial_tab,
                        on_auth_success=self._on_auth_success,
                        on_close=self._close_auth_modal,
                    ),
                    align_x=0.5,
                    align_y=0.5,
                    margin_x=0.5 if is_mobile else 2.0,
                    margin_y=0.5,
                    grow_x=True,
                    grow_y=True,
                ),
                grow_x=True,
                grow_y=True,
            )

        # ── Landing page ───────────────────────────────────────────────────
        if self.current_user is None or self.active_page == "home":
            return HomeView(
                on_open_signin=self._open_signin,
                on_open_signup=self._open_signup,
                on_quick_demo=self._handle_quick_demo,
            )

        # ── Signed-in view ─────────────────────────────────────────────────
        view_content: rio.Component
        if self.active_page == "stock_detail" and self.selected_stock:
            view_content = StockDetailView(
                stock_symbol=self.selected_stock,
                on_navigate=self.navigate,
            )
        elif self.active_page == "manage_cycles":
            view_content = ManageCyclesView(on_navigate=self.navigate)
        elif self.active_page == "excel":
            view_content = ExcelView(on_navigate=self.navigate)
        elif self.active_page == "alerts":
            view_content = AlertsView(on_navigate=self.navigate)
        else:
            view_content = DashboardView(on_navigate=self.navigate)

        if is_mobile:
            return rio.Column(
                self._mobile_bar(),
                view_content,
                spacing=0.0,
                grow_x=True,
                grow_y=True,
                align_y=0.0,
            )

        return rio.Row(
            sidebar(
                user=self.current_user,
                active_page=self.active_page,
                on_navigate=lambda p: self.navigate(p, None),
                on_sign_out=self._sign_out,
                on_toggle_theme=self._toggle_theme,
                is_dark_mode=self.is_dark_mode,
            ),
            rio.Column(
                view_content,
                margin_x=1.2,
                margin_top=1.0,
                margin_bottom=1.4,
                grow_x=True,
                grow_y=True,
                align_y=0.0,
                # A flex item's default `min-width: auto` is its content's
                # min-content width, so a wide table would push the column past
                # the viewport instead of fitting inside it.
                min_width=0,
            ),
            spacing=0.0,
            grow_x=True,
            grow_y=True,
        )

    def _mobile_bar(self) -> rio.Component:
        """The compact top bar used below the sidebar breakpoint."""
        av = self.current_user.avatar if self.current_user else None

        return rio.Rectangle(
            content=rio.Row(
                rio.Rectangle(
                    content=rio.Icon(
                        "material/candlestick-chart",
                        fill=rio.Color.from_hex("#0A0E14"),
                        min_width=0.9,
                        min_height=0.9,
                    ),
                    fill=COLOR_ACCENT,
                    corner_radius=0.35,
                    margin=0.25,
                ),
                rio.Text(
                    "CYCLE TRACKER",
                    font_size=0.72,
                    font_weight="bold",
                    all_caps=True,
                    overflow="wrap",
                    min_width=6.0,
                ),
                rio.Spacer(),
                rio.IconButton(
                    icon="material/dark-mode" if self.is_dark_mode else "material/light-mode",
                    style="minor",
                    color="neutral",
                    min_size=1.9,
                    on_press=self._toggle_theme,
                ),
                rio.IconButton(
                    icon="material/menu" if not self.is_mobile_menu_open else "material/close",
                    style="major" if self.is_mobile_menu_open else "minor",
                    color="primary" if self.is_mobile_menu_open else "neutral",
                    min_size=1.9,
                    on_press=self._toggle_mobile_menu,
                ),
                spacing=0.3,
                margin_x=0.5,
                margin_y=0.3,
                align_y=0.5,
                grow_x=True,
            ),
            fill=COLOR_SURFACE_CARD,
            corner_radius=0.0,
            grow_x=True,
        )


def build_app(db_path: Optional[str] = None) -> rio.App:
    """Factory creating the configured Rio Application with custom dark theme and stock logo favicon."""
    ServiceContainer.get(db_path=db_path)

    # The `pages` package holds one module per URL. Passing the folder
    # explicitly means the routes are found regardless of which module
    # constructs the app.
    pages_dir = Path(__file__).parent.parent / "pages"

    return rio.App(
        build=RootComponent,
        name="Stock Cycle Tracker",
        theme=create_dark_theme(),
        assets_dir=ASSETS_DIR,
        icon=FAVICON_PATH if FAVICON_PATH.exists() else None,
        pages=pages_dir,
        # Attaching the settings here is what makes Rio load the httponly
        # session cookie on every connection and write it back when it changes.
        default_attachments=[SessionCookie()],
    )
