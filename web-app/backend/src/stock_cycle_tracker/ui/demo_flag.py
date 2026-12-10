"""The demo-login feature flag.

Lives in its own module so both the app frame and the landing page can read it
without importing each other.
"""

from __future__ import annotations

import os


def demo_login_enabled() -> bool:
    """True only when ENABLE_DEMO_LOGIN=1 is set.

    Demo login is off by default so a production deployment never ships a
    working back door.
    """
    return os.environ.get("ENABLE_DEMO_LOGIN", "").strip() == "1"
