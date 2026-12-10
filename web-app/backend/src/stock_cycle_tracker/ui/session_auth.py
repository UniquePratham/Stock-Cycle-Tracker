"""Session-backed authentication.

The signed-in user is identified by an **httponly** cookie. The cookie holds an
opaque session token; the server keeps only a SHA-256 hash of that token, so a
leaked database row cannot be replayed as a login.

This module has no UI framework in it. The cookie is read from and written to a
FastAPI `Request`/`Response`, which is the only place a cookie exists.
"""

from __future__ import annotations

import hashlib
import secrets
from typing import Optional

from fastapi import Request, Response

from stock_cycle_tracker.domain.user import User
from stock_cycle_tracker.ui.state import ServiceContainer

SESSION_TTL_DAYS = 365
COOKIE_NAME = "sct_session"


def _hash_token(token: str) -> str:
    """Returns the SHA-256 hex digest of a session token.

    Only this hash is stored, so the raw token exists solely in the user's
    cookie.
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(user: User) -> str:
    """Creates a session row for `user` and returns the raw token."""
    container = ServiceContainer.get()
    token = secrets.token_urlsafe(32)
    container.repository.create_session(
        user_id=user.id,
        token_hash=_hash_token(token),
        ttl_days=SESSION_TTL_DAYS,
    )
    return token


def user_for_token(token: Optional[str]) -> Optional[User]:
    """Resolves a raw session token to its user, or None if invalid/expired."""
    if not token:
        return None
    container = ServiceContainer.get()
    user_id = container.repository.get_session_user_id(_hash_token(token))
    if user_id is None:
        return None
    return container.auth_service.get_user_by_id(user_id)


def destroy_session(token: Optional[str]) -> None:
    """Deletes the session row for a token, so the cookie stops working."""
    if not token:
        return
    container = ServiceContainer.get()
    container.repository.delete_session(_hash_token(token))


def session_token(request: Request) -> Optional[str]:
    """Reads the session token out of the httponly cookie."""
    return request.cookies.get(COOKIE_NAME)


def current_user(request: Request) -> Optional[User]:
    """Returns the signed-in user for this request, or None.

    The token is resolved against the database on every call, so a deleted
    account loses access immediately.
    """
    return user_for_token(session_token(request))


def store_session_token(response: Response, token: str, secure: bool = True) -> None:
    """Writes the session cookie.

    `httponly` keeps it out of reach of the page's JavaScript, and
    `samesite=lax` lets it survive a top-level navigation back from Google.

    `secure` must be false on plain HTTP: a browser silently drops a Secure
    cookie set over `http://`, so the login appears to succeed and the next
    request is anonymous. The caller passes whether the request was HTTPS.
    """
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=secure,
        max_age=SESSION_TTL_DAYS * 24 * 60 * 60,
        path="/",
    )


def clear_session_token(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/")
