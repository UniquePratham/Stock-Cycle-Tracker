"""Modern glassmorphic Authentication Modal with sleek input containers, icons, avatar selection, and privacy notices."""

from __future__ import annotations

from typing import Callable, Optional

import rio

from stock_cycle_tracker.domain.user import AVAILABLE_AVATARS, User
from stock_cycle_tracker.ui.state import ServiceContainer
from stock_cycle_tracker.ui.theme import (
    COLOR_BORDER,
    COLOR_DOWN_STRONG,
    COLOR_SURFACE_CARD,
    COLOR_TEXT_DIM,
    COLOR_TEXT_MUTED,
    COLOR_UP_STRONG,
)


class AuthModal(rio.Component):
    """Refined, modern dialog for user registration, authentication, and avatar configuration."""

    on_auth_success: Callable[[User], None]
    on_close: Callable[[], None]

    # Form State
    active_tab: str = "signin"  # 'signin' or 'signup'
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
            self.success_message = f"Welcome back, {user.display_name}!"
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
            self.success_message = f"Account created successfully! Welcome, {user.display_name}."
            self.on_auth_success(user)

    def _handle_demo_login(self) -> None:
        """Signs in the shared demo account, only when demo mode is enabled.

        The previous version hardcoded `investor` / `investor123`, which meant a
        known password existed in the source and the account could be signed into
        from the form. The demo account is now created with a random password
        that is never stored, and this button is the only way in.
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

    def _build_input_card(self, icon: str, input_widget: rio.Component) -> rio.Component:
        """Wraps text inputs inside a sleek, dark rounded card with a leading icon."""
        return rio.Card(
            rio.Row(
                rio.Icon(icon, fill=COLOR_TEXT_MUTED, min_width=1.2, min_height=1.2),
                input_widget,
                spacing=0.25,
                margin_x=0.4,
                margin_y=0.1,
                align_y=0.5,
                grow_x=True,
            ),
            corner_radius=0.45,
            color="hud",
            grow_x=True,
        )

    def build(self) -> rio.Component:
        is_mobile = self.session.window_width < 50.0

        # Modal Header with glowing icon badge
        header_icon = rio.Card(
            rio.Icon("material/lock", fill=rio.Color.from_hex("#3B82F6"), min_width=1.3, min_height=1.3),
            corner_radius=0.45,
            color="hud",
            margin=0.15,
        )

        header = rio.Row(
            rio.Row(
                header_icon,
                rio.Column(
                    rio.Text("Sign in", font_weight="bold", font_size=1.12),
                    rio.Text("Track your own stock cycles", font_size=0.72, fill=COLOR_TEXT_MUTED),
                    spacing=0.02,
                ),
                spacing=0.35,
                align_y=0.5,
            ),
            rio.Spacer(),
            rio.Button(
                "",
                icon="material/close",
                shape="circle",
                style="plain-text",
                color="neutral",
                min_height=1.8,
                min_width=1.8,
                on_press=self.on_close,
            ),
            align_y=0.5,
            grow_x=True,
        )

        # Tab Switcher
        tab_switcher = rio.Card(
            rio.Row(
                rio.Button(
                    "Sign In",
                    icon="material/login",
                    shape="rounded",
                    style="major" if self.active_tab == "signin" else "plain-text",
                    color="primary" if self.active_tab == "signin" else "neutral",
                    min_height=2.0,
                    grow_x=True,
                    on_press=lambda: self._set_tab("signin"),
                ),
                rio.Button(
                    "Create Account",
                    icon="material/person-add",
                    shape="rounded",
                    style="major" if self.active_tab == "signup" else "plain-text",
                    color="primary" if self.active_tab == "signup" else "neutral",
                    min_height=2.0,
                    grow_x=True,
                    on_press=lambda: self._set_tab("signup"),
                ),
                spacing=0.15,
                margin=0.15,
                align_y=0.5,
                grow_x=True,
            ),
            corner_radius=0.5,
            color="hud",
            grow_x=True,
        )

        # Alerts / Feedback
        feedback_banner: Optional[rio.Component] = None
        if self.error_message:
            feedback_banner = rio.Card(
                rio.Row(
                    rio.Icon("material/error", fill=COLOR_DOWN_STRONG, min_width=1.1, min_height=1.1),
                    rio.Text(self.error_message, font_size=0.78, fill=COLOR_DOWN_STRONG, grow_x=True),
                    spacing=0.3,
                    margin=0.35,
                    align_y=0.5,
                    grow_x=True,
                ),
                corner_radius=0.4,
                color="hud",
                grow_x=True,
            )
        elif self.success_message:
            feedback_banner = rio.Card(
                rio.Row(
                    rio.Icon("material/check-circle", fill=COLOR_UP_STRONG, min_width=1.1, min_height=1.1),
                    rio.Text(self.success_message, font_size=0.78, fill=COLOR_UP_STRONG, grow_x=True),
                    spacing=0.3,
                    margin=0.35,
                    align_y=0.5,
                    grow_x=True,
                ),
                corner_radius=0.4,
                color="hud",
                grow_x=True,
            )

        # Tab Form Content
        form_content: rio.Component

        if self.active_tab == "signin":
            form_content = rio.Column(
                self._build_input_card(
                    "material/person",
                    rio.TextInput(
                        label="Username or Email",
                        text=self.bind().signin_identifier,
                        grow_x=True,
                    ),
                ),
                self._build_input_card(
                    "material/lock",
                    rio.TextInput(
                        label="Password",
                        is_secret=True,
                        text=self.bind().signin_password,
                        grow_x=True,
                    ),
                ),
                rio.Button(
                    "Sign in",
                    icon="material/arrow-forward",
                    shape="rounded",
                    style="major",
                    color="primary",
                    min_height=2.4,
                    is_loading=self.is_loading,
                    grow_x=True,
                    on_press=self._handle_signin,
                ),
                rio.Row(
                    rio.Separator(grow_x=True),
                    rio.Card(
                        rio.Text("OR", font_size=0.65, font_weight="bold", fill=COLOR_TEXT_DIM, margin_x=0.35, margin_y=0.08),
                        corner_radius=0.3,
                        color="hud",
                    ),
                    rio.Separator(grow_x=True),
                    spacing=0.2,
                    align_y=0.5,
                    margin_y=0.1,
                    grow_x=True,
                ),
                rio.Button(
                    "Try the demo account",
                    icon="material/bolt",
                    shape="rounded",
                    style="minor",
                    color="secondary",
                    min_height=2.2,
                    grow_x=True,
                    on_press=self._handle_demo_login,
                ),
                spacing=0.35,
                grow_x=True,
            )
        else:
            # Sign Up Form with Avatar Picker
            avatar_cards: list[rio.Component] = []
            for av in AVAILABLE_AVATARS:
                is_sel = self.signup_avatar_id == av.id
                av_id = av.id
                avatar_cards.append(
                    rio.Button(
                        content=rio.Column(
                            rio.Icon(av.icon, fill=rio.Color.from_hex(av.color_hex), min_width=1.0, min_height=1.0),
                            rio.Text(
                                av.name,
                                font_size=0.6,
                                font_weight="bold",
                                align_x=0.5,
                                align_y=0.5,
                            ),
                            spacing=0.08,
                            margin_x=0.1,
                            margin_y=0.2,
                            align_x=0.5,
                            align_y=0.5,
                        ),
                        shape="rounded",
                        style="major" if is_sel else "plain-text",
                        color="primary" if is_sel else "neutral",
                        min_height=3.6,
                        grow_x=True,
                        on_press=lambda a=av_id: self._select_avatar(a),
                    )
                )

            # A fixed 4-column grid keeps the avatars even. A FlowContainer let
            # them wrap into a ragged 2-column block with uneven heights.
            avatar_grid = rio.Grid(
                *[
                    avatar_cards[i : i + 4]
                    for i in range(0, len(avatar_cards), 4)
                ],
                column_spacing=0.2,
                row_spacing=0.2,
                grow_x=True,
            )
            avatar_picker = rio.Column(
                rio.Text("Avatar", font_size=0.75, font_weight="bold", fill=COLOR_TEXT_MUTED),
                avatar_grid,
                spacing=0.15,
                grow_x=True,
            )

            row_username_email: rio.Component
            if is_mobile:
                row_username_email = rio.Column(
                    self._build_input_card(
                        "material/alternate-email",
                        rio.TextInput(
                            label="Username",
                            text=self.bind().signup_username,
                            grow_x=True,
                        ),
                    ),
                    self._build_input_card(
                        "material/mail",
                        rio.TextInput(
                            label="Email Address",
                            text=self.bind().signup_email,
                            grow_x=True,
                        ),
                    ),
                    spacing=0.3,
                    grow_x=True,
                )
            else:
                row_username_email = rio.Row(
                    self._build_input_card(
                        "material/alternate-email",
                        rio.TextInput(
                            label="Username",
                            text=self.bind().signup_username,
                            grow_x=True,
                        ),
                    ),
                    self._build_input_card(
                        "material/mail",
                        rio.TextInput(
                            label="Email Address",
                            text=self.bind().signup_email,
                            grow_x=True,
                        ),
                    ),
                    spacing=0.3,
                    grow_x=True,
                )

            form_content = rio.Column(
                self._build_input_card(
                    "material/badge",
                    rio.TextInput(
                        label="Full Name / Display Name",
                        text=self.bind().signup_full_name,
                        grow_x=True,
                    ),
                ),
                row_username_email,
                self._build_input_card(
                    "material/key",
                    rio.TextInput(
                        label="Password (min 6 characters)",
                        is_secret=True,
                        text=self.bind().signup_password,
                        grow_x=True,
                    ),
                ),
                avatar_picker,
                rio.Button(
                    "Create account",
                    icon="material/check",
                    shape="rounded",
                    style="major",
                    color="primary",
                    min_height=2.4,
                    is_loading=self.is_loading,
                    grow_x=True,
                    on_press=self._handle_signup,
                ),
                spacing=0.35,
                grow_x=True,
            )

        # Storage notice
        disclaimer_card = rio.Card(
            rio.Row(
                rio.Icon("material/shield", fill=rio.Color.from_hex("#10B981"), min_width=1.1, min_height=1.1),
                rio.Column(
                    rio.Text(
                        "Stored on this machine",
                        font_size=0.72,
                        font_weight="bold",
                        fill=rio.Color.from_hex("#10B981"),
                    ),
                    rio.Text(
                        "Your account, stocks and cycles live in a local SQLite database.",
                        font_size=0.65,
                        fill=COLOR_TEXT_DIM,
                    ),
                    spacing=0.02,
                    grow_x=True,
                ),
                spacing=0.3,
                margin=0.35,
                align_y=0.5,
                grow_x=True,
            ),
            corner_radius=0.4,
            color="hud",
            grow_x=True,
        )

        modal_body = rio.Column(
            header,
            rio.Separator(),
            tab_switcher,
            feedback_banner if feedback_banner else rio.Spacer(),
            form_content,
            disclaimer_card,
            spacing=0.4,
            margin=0.8 if is_mobile else 1.2,
            grow_x=True,
        )

        return rio.Card(
            modal_body,
            corner_radius=0.8,
            color="neutral",
            # A fixed width keeps the dialog a dialog. `grow_x` made it stretch
            # to the full viewport width on wide screens. The signup tab needs
            # more room so the avatar labels are not clipped.
            min_width=26.0 if not is_mobile else 17.0,
            grow_x=False,
        )
