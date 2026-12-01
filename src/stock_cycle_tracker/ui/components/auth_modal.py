"""Sign-in and sign-up dialog.

A two-panel dialog: a narrow brand rail on the left, the form on the right. The
rail is what stops it reading as a generic modal — it carries the product name,
the one-line promise and the privacy note, so the form itself stays quiet.

Inputs are `style="rounded"` so they sit on the card surface rather than
painting a lightened tint that reads as disabled.
"""

from __future__ import annotations

from typing import Callable, Optional

import rio

from stock_cycle_tracker.domain.user import AVAILABLE_AVATARS, User
from stock_cycle_tracker.ui.design import (
    SIZE_BODY,
    SIZE_H3,
    SIZE_LABEL,
    SIZE_SMALL,
    TRANSITION_BASE,
)
from stock_cycle_tracker.ui.state import ServiceContainer
from stock_cycle_tracker.ui.theme import (
    COLOR_ACCENT,
    COLOR_BORDER,
    COLOR_DOWN_STRONG,
    COLOR_SURFACE_CARD,
    COLOR_SURFACE_RAISED,
    COLOR_TEXT_DIM,
    COLOR_TEXT_MUTED,
    COLOR_TEXT_PRIMARY,
    COLOR_UP_STRONG,
)


class AuthModal(rio.Component):
    """Sign-in / sign-up dialog with an avatar picker on the sign-up tab."""

    on_auth_success: Callable[[User], None]
    on_close: Callable[[], None]

    active_tab: str = "signin"
    signin_identifier: str = ""
    signin_password: str = ""

    signup_full_name: str = ""
    signup_username: str = ""
    signup_email: str = ""
    signup_password: str = ""
    signup_avatar_id: str = "bull_trader"

    error_message: Optional[str] = None
    success_message: Optional[str] = None
    is_loading: bool = False

    # ── Behaviour ──────────────────────────────────────────────────────────

    def _set_tab(self, tab: str) -> None:
        self.active_tab = tab
        self.error_message = None
        self.success_message = None

    def _select_avatar(self, avatar_id: str) -> None:
        self.signup_avatar_id = avatar_id

    def _handle_signin(self) -> None:
        self.error_message = None
        self.success_message = None
        self.is_loading = True

        container = ServiceContainer.get()
        user, error = container.auth_service.signin(
            identifier=self.signin_identifier,
            password=self.signin_password,
        )
        self.is_loading = False

        if error:
            self.error_message = error
            return
        if user:
            self.success_message = f"Welcome back, {user.display_name}."
            self.on_auth_success(user)

    def _handle_signup(self) -> None:
        self.error_message = None
        self.success_message = None
        self.is_loading = True

        container = ServiceContainer.get()
        user, error = container.auth_service.signup(
            username=self.signup_username,
            email=self.signup_email,
            password=self.signup_password,
            full_name=self.signup_full_name,
            avatar_id=self.signup_avatar_id,
        )
        self.is_loading = False

        if error:
            self.error_message = error
            return
        if user:
            self.success_message = f"Account created. Welcome, {user.display_name}."
            self.on_auth_success(user)

    def _handle_demo_login(self) -> None:
        """Signs in the shared demo account, only when demo mode is enabled.

        The demo account is created with a random password that is never stored,
        so this button is the only way in and no known credential exists in the
        source.
        """
        from stock_cycle_tracker.ui.demo_flag import demo_login_enabled

        if not demo_login_enabled():
            self.error_message = "Demo login is disabled on this deployment."
            return

        self.error_message = None
        container = ServiceContainer.get()
        user = container.auth_service.get_or_create_demo_user()
        if user:
            self.on_auth_success(user)

    # ── Pieces ─────────────────────────────────────────────────────────────

    def _field(
        self,
        label: str,
        *,
        text: rio.ComponentProperty,
        is_secret: bool = False,
        icon: str | None = None,
        field_width: float = 18.0,
    ) -> rio.Component:
        """One labelled input.

        The border is drawn by a `Rectangle` *behind* the input rather than
        wrapping it: a wrapper sits above its child in the stack and swallows
        every click, so the field could not be focused.
        """
        input_row: list[rio.Component] = []
        if icon:
            input_row.append(rio.Icon(icon, fill=COLOR_TEXT_DIM, min_width=1.0, min_height=1.0))
        input_row.append(
            rio.TextInput(
                text=text,
                is_secret=is_secret,
                style="rounded",
                min_width=0.0,
                grow_x=True,
            )
        )

        return rio.Column(
            rio.Text(
                label,
                font_size=SIZE_LABEL,
                font_weight="bold",
                fill=COLOR_TEXT_MUTED,
                all_caps=True,
            ),
            rio.Stack(
                rio.Rectangle(
                    fill=COLOR_SURFACE_RAISED,
                    stroke_width=1.0,
                    stroke_color=COLOR_BORDER,
                    corner_radius=0.5,
                    transition_time=TRANSITION_BASE,
                    hover_stroke_color=COLOR_ACCENT,
                    grow_x=True,
                    grow_y=True,
                ),
                rio.Row(
                    *input_row,
                    spacing=0.3,
                    align_y=0.5,
                    margin_x=0.5,
                    margin_y=0.15,
                    grow_x=True,
                ),
                grow_x=True,
                min_height=2.6,
                # A `Stack` sizes to its widest child, and a `TextInput` reports
                # a small min-content width, so the field collapsed to a stub.
                # The width has to be stated on the Stack itself.
                min_width=field_width,
            ),
            spacing=0.25,
            align_x=0.0,
            grow_x=True,
        )
    def _tab_button(self, label: str, tab: str) -> rio.Component:
        is_active = self.active_tab == tab
        return rio.Button(
            label,
            shape="rounded",
            style="major" if is_active else "plain-text",
            color="primary" if is_active else "neutral",
            min_height=2.1,
            grow_x=True,
            on_press=lambda: self._set_tab(tab),
        )

    def _feedback(self) -> Optional[rio.Component]:
        if not (self.error_message or self.success_message):
            return None

        is_error = bool(self.error_message)
        color = COLOR_DOWN_STRONG if is_error else COLOR_UP_STRONG
        message = self.error_message or self.success_message or ""

        return rio.Rectangle(
            content=rio.Row(
                rio.Icon(
                    "material/error" if is_error else "material/check-circle",
                    fill=color,
                    min_width=1.0,
                    min_height=1.0,
                ),
                rio.Text(
                    message,
                    font_size=SIZE_SMALL,
                    fill=color,
                    overflow="wrap",
                    min_width=0.0 if is_mobile else 8.0,
                    grow_x=True,
                ),
                spacing=0.35,
                margin_x=0.6,
                margin_y=0.45,
                align_y=0.5,
                grow_x=True,
            ),
            fill=COLOR_SURFACE_RAISED,
            stroke_width=1.0,
            stroke_color=color,
            corner_radius=0.5,
            grow_x=True,
        )

    def _brand_rail(self, is_mobile: bool) -> rio.Component:
        """The left panel: product name, promise, privacy note."""
        return rio.Column(
            rio.Row(
                rio.Rectangle(
                    content=rio.Icon(
                        "material/candlestick-chart",
                        fill=rio.Color.from_hex("#0A0E14"),
                        min_width=1.1,
                        min_height=1.1,
                    ),
                    fill=COLOR_ACCENT,
                    corner_radius=0.45,
                    margin=0.3,
                ),
                rio.Text(
                    "CYCLE TRACKER",
                    font_size=SIZE_SMALL,
                    font_weight="bold",
                    fill=COLOR_TEXT_PRIMARY,
                    all_caps=True,
                ),
                spacing=0.4,
                align_y=0.5,
            ),
            rio.Column(
                rio.Text(
                    "Track the cycle,\nnot the noise.",
                    font_size=1.5,
                    font_weight="bold",
                    fill=COLOR_TEXT_PRIMARY,
                    overflow="wrap",
                    min_width=0.0 if is_mobile else 13.0,
                ),
                rio.Text(
                    "Compare today's price against the high of a historical "
                    "reference date, resolved to the next trading day.",
                    font_size=SIZE_SMALL,
                    fill=COLOR_TEXT_MUTED,
                    overflow="wrap",
                    min_width=0.0 if is_mobile else 13.0,
                ),
                spacing=0.5,
                align_x=0.0,
                grow_x=True,
            ),
            rio.Row(
                rio.Icon("material/security", fill=COLOR_TEXT_DIM, min_width=0.9, min_height=0.9),
                rio.Text(
                    "Your data stays in a local SQLite file.",
                    font_size=SIZE_LABEL,
                    fill=COLOR_TEXT_DIM,
                    overflow="wrap",
                    min_width=0.0 if is_mobile else 9.0,
                ),
                spacing=0.3,
                align_y=0.5,
            ),
            spacing=1.4,
            margin=1.4,
            align_x=0.0,
            align_y=0.0,
            grow_y=True,
            min_width=0.0 if is_mobile else 17.0,
        )

    def _signin_form(self, is_mobile: bool) -> rio.Component:
        return rio.Column(
            self._field(
                "Username or email",
                text=self.bind().signin_identifier,
                icon="material/person",
                field_width=14.0 if is_mobile else 18.0,
            ),
            self._field(
                "Password",
                text=self.bind().signin_password,
                is_secret=True,
                icon="material/lock",
                field_width=14.0 if is_mobile else 18.0,
            ),
            rio.Button(
                "Sign in",
                icon="material/arrow-forward",
                shape="rounded",
                style="major",
                color="primary",
                min_height=2.5,
                is_loading=self.is_loading,
                grow_x=True,
                on_press=self._handle_signin,
            ),
            rio.Row(
                rio.Rectangle(fill=COLOR_BORDER, min_height=0.06, grow_x=True),
                rio.Text("or", font_size=SIZE_LABEL, fill=COLOR_TEXT_DIM),
                rio.Rectangle(fill=COLOR_BORDER, min_height=0.06, grow_x=True),
                spacing=0.5,
                align_y=0.5,
                margin_y=0.2,
                grow_x=True,
            ),
            rio.Button(
                "Explore the demo",
                icon="material/bolt",
                shape="rounded",
                style="minor",
                color="primary",
                min_height=2.3,
                grow_x=True,
                on_press=self._handle_demo_login,
            ),
            spacing=0.7,
            grow_x=True,
        )

    def _signup_form(self, is_mobile: bool) -> rio.Component:
        avatar_cards: list[rio.Component] = []
        for av in AVAILABLE_AVATARS:
            is_sel = self.signup_avatar_id == av.id
            av_id = av.id
            avatar_cards.append(
                rio.Button(
                    content=rio.Column(
                        rio.Icon(
                            av.icon,
                            fill=rio.Color.from_hex(av.color_hex),
                            min_width=1.0,
                            min_height=1.0,
                        ),
                        rio.Text(
                            av.name,
                            font_size=0.58,
                            font_weight="bold",
                            align_x=0.5,
                            overflow="wrap",
                            min_width=3.4,
                        ),
                        spacing=0.1,
                        align_x=0.5,
                        align_y=0.5,
                    ),
                    shape="rounded",
                    style="major" if is_sel else "plain-text",
                    color="primary" if is_sel else "neutral",
                    min_height=3.4,
                    grow_x=True,
                    on_press=lambda a=av_id: self._select_avatar(a),
                )
            )

        avatar_grid = rio.Grid(
            *[avatar_cards[i : i + 4] for i in range(0, len(avatar_cards), 4)],
            column_spacing=0.25,
            row_spacing=0.25,
            grow_x=True,
        )

        username_email: rio.Component
        if is_mobile:
            username_email = rio.Column(
                self._field("Username", text=self.bind().signup_username, icon="material/alternate-email", field_width=14.0 if is_mobile else 9.0),
                self._field("Email", text=self.bind().signup_email, icon="material/mail", field_width=14.0 if is_mobile else 9.0),
                spacing=0.7,
                grow_x=True,
            )
        else:
            username_email = rio.Row(
                self._field("Username", text=self.bind().signup_username, icon="material/alternate-email", field_width=14.0 if is_mobile else 9.0),
                self._field("Email", text=self.bind().signup_email, icon="material/mail", field_width=14.0 if is_mobile else 9.0),
                spacing=0.5,
                grow_x=True,
            )

        return rio.Column(
            self._field("Display name", text=self.bind().signup_full_name, icon="material/badge", field_width=14.0 if is_mobile else 18.0),
            username_email,
            self._field(
                "Password (6+ characters)",
                text=self.bind().signup_password,
                is_secret=True,
                icon="material/key",
            ),
            rio.Column(
                rio.Text(
                    "Pick an avatar",
                    font_size=SIZE_LABEL,
                    font_weight="bold",
                    fill=COLOR_TEXT_MUTED,
                    all_caps=True,
                ),
                avatar_grid,
                spacing=0.3,
                grow_x=True,
            ),
            rio.Button(
                "Create account",
                icon="material/arrow-forward",
                shape="rounded",
                style="major",
                color="primary",
                min_height=2.5,
                is_loading=self.is_loading,
                grow_x=True,
                on_press=self._handle_signup,
            ),
            spacing=0.7,
            grow_x=True,
        )

    # ── Build ──────────────────────────────────────────────────────────────

    def build(self) -> rio.Component:
        is_mobile = self.session.window_width < 62.0

        heading = (
            "Welcome back"
            if self.active_tab == "signin"
            else "Create your account"
        )
        subheading = (
            "Sign in to see your tracked cycles."
            if self.active_tab == "signin"
            else "One account keeps your stocks and cycles separate from everyone else's."
        )

        form_panel = rio.Column(
            rio.Row(
                rio.Column(
                    rio.Text(
                        heading,
                        font_size=SIZE_H3 + 0.35,
                        font_weight="bold",
                        overflow="wrap",
                        min_width=0.0 if is_mobile else 14.0,
                    ),
                    rio.Text(
                        subheading,
                        font_size=SIZE_SMALL,
                        fill=COLOR_TEXT_MUTED,
                        overflow="wrap",
                        min_width=0.0 if is_mobile else 14.0,
                    ),
                    spacing=0.15,
                    align_x=0.0,
                    grow_x=True,
                ),
                rio.Button(
                    "",
                    icon="material/close",
                    shape="circle",
                    style="plain-text",
                    color="neutral",
                    min_height=1.9,
                    min_width=1.9,
                    on_press=self.on_close,
                ),
                spacing=0.5,
                align_y=0.0,
                grow_x=True,
            ),
            rio.Row(
                self._tab_button("Sign in", "signin"),
                self._tab_button("Create account", "signup"),
                spacing=0.3,
                grow_x=True,
            ),
            self._feedback() or rio.Column(min_height=0.0, grow_x=True),
            self._signin_form(is_mobile) if self.active_tab == "signin" else self._signup_form(is_mobile),
            spacing=0.9,
            margin=1.0 if is_mobile else 1.4,
            align_x=0.0,
            grow_x=True,
            min_width=0.0 if is_mobile else 20.0,
        )

        if is_mobile:
            body: rio.Component = form_panel
        else:
            body = rio.Row(
                rio.Rectangle(
                    content=self._brand_rail(is_mobile),
                    fill=COLOR_SURFACE_RAISED,
                    corner_radius=(0.9, 0, 0, 0.9),
                    grow_y=True,
                ),
                form_panel,
                spacing=0,
                align_y=0.0,
                grow_x=True,
            )

        return rio.Rectangle(
            content=body,
            fill=COLOR_SURFACE_CARD,
            stroke_width=1.0,
            stroke_color=COLOR_BORDER,
            corner_radius=0.9,
            shadow_radius=1.6,
            shadow_offset_y=0.5,
            shadow_color=rio.Color.from_hex("#000000AA"),
            # A dialog sizes itself. `grow_x` stretched it to the viewport.
            # On a phone the form panel's own min_width would push it past the
            # screen, so the dialog is capped to the viewport minus its margins.
            min_width=0.0 if is_mobile else 50.0,
            grow_x=is_mobile,
        )
