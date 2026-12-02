"""Sign-in and sign-up validation.

The dialog validates before it calls the service, so an empty form produces a
specific message instead of a round trip. The rules live in pure functions so
they can be tested without a Rio session.
"""

from __future__ import annotations

import pytest

from stock_cycle_tracker.ui.components.auth_modal import validate_signin, validate_signup


@pytest.mark.parametrize(
    ("identifier", "password", "expected"),
    [
        ("", "secret", "Enter your username or email."),
        ("   ", "secret", "Enter your username or email."),
        ("pratham", "", "Enter your password."),
        ("pratham", "secret", None),
    ],
)
def test_validate_signin(identifier: str, password: str, expected: str | None) -> None:
    assert validate_signin(identifier, password) == expected


@pytest.mark.parametrize(
    ("full_name", "username", "email", "password", "expected"),
    [
        ("", "pratham", "p@example.com", "secret123", "Enter your display name."),
        ("Pratham", "", "p@example.com", "secret123", "Choose a username."),
        ("Pratham", "pratham", "", "secret123", "Enter your email address."),
        ("Pratham", "pratham", "p@example.com", "12345", "Your password needs at least 6 characters."),
        ("Pratham", "pratham", "p@example.com", "secret123", None),
    ],
)
def test_validate_signup(
    full_name: str,
    username: str,
    email: str,
    password: str,
    expected: str | None,
) -> None:
    assert validate_signup(full_name, username, email, password) == expected
