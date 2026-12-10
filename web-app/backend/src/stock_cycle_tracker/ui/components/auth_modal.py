"""Sign-in and sign-up dialog.

One panel, not two. The previous version split the dialog into a brand rail and
a form, which made a small task feel like a landing page. Here the dialog is a
single column: a title, the fields, one primary action, and a quiet switch to
the other mode. The product identity is already in the page behind it.

Fields are labelled above the input with a helper line where the rule is not
obvious, and the password field has a visibility toggle so a typo is fixable
without retyping.
"""

from __future__ import annotations

from typing import Callable, Optional

import rio

from stock_cycle_tracker.domain.user import AVAILABLE_AVATARS, User
from stock_cycle_tracker.ui.demo_flag import demo_login_enabled
from stock_cycle_tracker.ui.design import (
    HAIRLINE,
    SIZE_H3,
    SIZE_LABEL,
    SIZE_SMALL,
    TRANSITION_BASE,
    divider,
    field_label,
    helper_text,
    notice,
)
from stock_cycle_tracker.ui.state import ServiceContainer
from stock_cycle_tracker.ui.theme import Tokens, tokens


def validate_signin(identifier: str, password: str) -> Optional[str]:
    """The first problem with a sign-in attempt, or None when it is complete.

    Pure, so the rule is testable without a Rio session and the dialog cannot
    drift from what the tests assert.
    """
    if not identifier.strip():
        return "Enter your username or email."
    if not password:
        return "Enter your password."
    return None


def validate_signup(
    full_name: str,
    username: str,
    email: str,
    password: str,
) -> Optional[str]:
    """The first problem with a sign-up attempt, or None when it is complete."""
    if not full_name.strip():
        return "Enter your display name."
    if not username.strip():
        return "Choose a username."
    if not email.strip():
        return "Enter your email address."
    if len(password) < 6:
        return "Your password needs at least 6 characters."
    return None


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
    show_password: bool = False

    # ── Behaviour ──────────────────────────────────────────────────────────

    def _set_tab(self, tab: str) -> None:
        self.active_tab = tab
        self.error_message = None
        self.success_message = None

    def _select_avatar(self, avatar_id: str) -> None:
        self.signup_avatar_id = avatar_id

    def _toggle_password(self) -> None:
        self.show_password = not self.show_password

    def _handle_signin(self) -> None:
        self.error_message = None
        self.success_message = None

        problem = validate_signin(self.signin_identifier, self.signin_password)
        if problem:
            self.error_message = problem
            return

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

        problem = validate_signup(
            self.signup_full_name,
            self.signup_username,
            self.signup_email,
            self.signup_password,
        )
        if problem:
            self.error_message = problem
            return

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
        t: Tokens,
        *,
        text: rio.ComponentProperty,
        is_secret: bool = False,
        placeholder: str = "",
        helper: Optional[str] = None,
        width: float = 20.0,
    ) -> rio.Component:
        """One labelled input.

        The border is drawn by a `Rectangle` *behind* the input rather than
        wrapping it: a wrapper sits above its child in the stack and swallows
        every click, so the field could not be focused.
        """
        input_row: list[rio.Component] = [
            rio.TextInput(
                text=text,
                is_secret=is_secret and not self.show_password,
                style="rounded",
                min_width=0.0,
                grow_x=True,
            )
        ]
        if is_secret:
            input_row.append(
                rio.IconButton(
                    icon="material/visibility_off" if self.show_password else "material/visibility",
                    style="plain-text",
                    color="neutral",
                    min_size=1.7,
                    on_press=self._toggle_password,
                    accessibility_label="Hide password" if self.show_password else "Show password",
                )
            )

        children: list[rio.Component] = [
            field_label(label, t),
            rio.Stack(
                rio.Rectangle(
                    fill=t.surface_raised,
                    stroke_width=HAIRLINE,
                    stroke_color=t.border,
                    corner_radius=0.35,
                    transition_time=TRANSITION_BASE,
                    hover_stroke_color=t.border_strong,
                    grow_x=True,
                    grow_y=True,
                ),
                rio.Row(
                    *input_row,
                    spacing=0.2,
                    align_y=0.5,
                    margin_x=0.45,
                    margin_y=0.1,
                    grow_x=True,
                ),
                grow_x=True,
                min_height=2.5,
                # A `Stack` sizes to its widest child, and a `TextInput` reports
                # a small min-content width, so the field collapsed to a stub.
                # The width has to be stated on the Stack itself.
                min_width=width,
            ),
        ]
        if helper:
            children.append(helper_text(helper, t, width=width))

        return rio.Column(*children, spacing=0.22, align_x=0.0, grow_x=True)

    def _feedback(self, t: Tokens, width: float) -> Optional[rio.Component]:
        if not (self.error_message or self.success_message):
            return None
        is_error = bool(self.error_message)
        return notice(
            self.error_message or self.success_message or "",
            t,
            tone="error" if is_error else "success",
            width=width,
        )

    def _mode_switch(self, t: Tokens) -> rio.Component:
        """A quiet line that swaps the dialog between sign-in and sign-up."""
        if self.active_tab == "signin":
            prompt = "New here?"
            action = "Create an account"
            target = "signup"
        else:
            prompt = "Already have an account?"
            action = "Sign in"
            target = "signin"

        return rio.Row(
            rio.Text(prompt, font_size=SIZE_SMALL, fill=t.text_muted),
            rio.Button(
                action,
                style="plain-text",
                color="primary",
                min_height=1.8,
                on_press=lambda: self._set_tab(target),
            ),
            spacing=0.2,
            align_y=0.5,
            align_x=0.5,
            grow_x=True,
        )

    def _signin_form(self, t: Tokens, width: float) -> rio.Component:
        children: list[rio.Component] = [
            self._field(
                "Username or email",
                t,
                text=self.bind().signin_identifier,
                width=width,
            ),
            self._field(
                "Password",
                t,
                text=self.bind().signin_password,
                is_secret=True,
                width=width,
            ),
            rio.Button(
                "Sign in",
                icon="material/arrow_forward",
                shape="rounded",
                style="major",
                color="primary",
                min_height=2.5,
                is_loading=self.is_loading,
                grow_x=True,
                on_press=self._handle_signin,
            ),
        ]

        if demo_login_enabled():
            children.extend(
                [
                    rio.Row(
                        divider(t),
                        rio.Text("or", font_size=SIZE_LABEL, fill=t.text_dim),
                        divider(t),
                        spacing=0.5,
                        align_y=0.5,
                        grow_x=True,
                    ),
                    rio.Button(
                        "Explore the demo account",
                        icon="material/bolt",
                        shape="rounded",
                        style="minor",
                        color="primary",
                        min_height=2.3,
                        grow_x=True,
                        on_press=self._handle_demo_login,
                    ),
                ]
            )

        return rio.Column(*children, spacing=0.7, grow_x=True)

    def _signup_form(self, t: Tokens, width: float, is_mobile: bool) -> rio.Component:
        avatar_cards: list[rio.Component] = []
        for avatar in AVAILABLE_AVATARS:
            is_selected = self.signup_avatar_id == avatar.id
            avatar_id = avatar.id
            avatar_cards.append(
                rio.Card(
                    rio.Column(
                        rio.Icon(
                            avatar.icon,
                            fill=rio.Color.from_hex(avatar.color_hex),
                            min_width=1.0,
                            min_height=1.0,
                        ),
                        rio.Text(
                            avatar.name,
                            font_size=0.58,
                            font_weight="bold",
                            fill=t.text if is_selected else t.text_muted,
                            align_x=0.5,
                            overflow="wrap",
                            min_width=3.2,
                        ),
                        spacing=0.15,
                        align_x=0.5,
                        align_y=0.5,
                        margin=0.35,
                    ),
                    color="primary" if is_selected else "neutral",
                    corner_radius=0.3,
                    ripple=True,
                    on_press=lambda a=avatar_id: self._select_avatar(a),
                    grow_x=True,
                )
            )

        avatar_grid = rio.Grid(
            *[avatar_cards[i : i + 4] for i in range(0, len(avatar_cards), 4)],
            column_spacing=0.3,
            row_spacing=0.3,
            grow_x=True,
        )

        identity: rio.Component
        if is_mobile:
            identity = rio.Column(
                self._field("Username", t, text=self.bind().signup_username, width=width),
                self._field("Email", t, text=self.bind().signup_email, width=width),
                spacing=0.7,
                grow_x=True,
            )
        else:
            half = max(8.0, (width - 0.6) / 2.0)
            identity = rio.Row(
                self._field("Username", t, text=self.bind().signup_username, width=half),
                self._field("Email", t, text=self.bind().signup_email, width=half),
                spacing=0.6,
                grow_x=True,
            )

        return rio.Column(
            self._field("Display name", t, text=self.bind().signup_full_name, width=width),
            identity,
            self._field(
                "Password",
                t,
                text=self.bind().signup_password,
                is_secret=True,
                helper="At least 6 characters.",
                width=width,
            ),
            rio.Column(
                field_label("Avatar", t),
                avatar_grid,
                spacing=0.3,
                grow_x=True,
            ),
            rio.Button(
                "Create account",
                icon="material/arrow_forward",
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
        t = tokens(self.session)
        is_mobile = self.session.window_width < 62.0

        # The dialog sizes itself; the field width is what sets its width.
        field_width = 17.0 if is_mobile else 21.0

        heading = "Welcome back" if self.active_tab == "signin" else "Create your account"
        subheading = (
            "Sign in to see your tracked cycles."
            if self.active_tab == "signin"
            else "Your stocks, cycles and alerts stay separate from every other account."
        )

        header = rio.Row(
            rio.Column(
                rio.Text(
                    heading,
                    font_size=SIZE_H3 + 0.4,
                    font_weight="bold",
                    fill=t.text,
                    overflow="wrap",
                    min_width=field_width - 3.0,
                    grow_x=True,
                ),
                rio.Text(
                    subheading,
                    font_size=SIZE_SMALL,
                    fill=t.text_muted,
                    overflow="wrap",
                    min_width=field_width - 3.0,
                    grow_x=True,
                ),
                spacing=0.15,
                align_x=0.0,
                grow_x=True,
            ),
            rio.IconButton(
                icon="material/close",
                style="plain-text",
                color="neutral",
                min_size=1.9,
                on_press=self.on_close,
                accessibility_label="Close dialog",
            ),
            spacing=0.5,
            align_y=0.0,
            grow_x=True,
        )

        body = (
            self._signin_form(t, field_width)
            if self.active_tab == "signin"
            else self._signup_form(t, field_width, is_mobile)
        )

        return rio.Rectangle(
            content=rio.Column(
                header,
                self._feedback(t, field_width) or rio.Column(min_height=0.0, grow_x=True),
                body,
                divider(t),
                self._mode_switch(t),
                spacing=0.8,
                margin=1.2 if is_mobile else 1.5,
                align_x=0.0,
                grow_x=True,
            ),
            fill=t.surface,
            stroke_width=HAIRLINE,
            stroke_color=t.border,
            corner_radius=0.6,
            shadow_radius=1.6,
            shadow_offset_y=0.5,
            shadow_color=t.shadow,
            # A dialog sizes itself. `grow_x` stretched it to the viewport.
            min_width=0.0 if is_mobile else 26.0,
            grow_x=is_mobile,
        )
