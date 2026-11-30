"""Application theme.

One accent hue (teal), a single surface ramp, and generous corner radii. The
previous palette mixed electric blue, indigo, emerald, amber and rose at equal
weight, which made every screen read as a dashboard template rather than a
product.
"""

from __future__ import annotations

import rio


def create_dark_theme() -> rio.Theme:
    """Dark theme: a near-black canvas with a single teal accent."""
    return rio.Theme.from_colors(
        mode="dark",
        primary_color=rio.Color.from_hex("#2DD4BF"),      # Teal 400 — the one accent
        secondary_color=rio.Color.from_hex("#5EEAD4"),    # Teal 300
        background_color=rio.Color.from_hex("#080B11"),   # Near-black canvas
        neutral_color=rio.Color.from_hex("#111721"),      # Card surface
        hud_color=rio.Color.from_hex("#1B2431"),          # Elevated / border
        success_color=rio.Color.from_hex("#34D399"),      # Emerald
        warning_color=rio.Color.from_hex("#FBBF24"),      # Amber
        danger_color=rio.Color.from_hex("#FB7185"),       # Rose
        text_color=rio.Color.from_hex("#E8EEF6"),         # Off-white
        corner_radius_small=0.5,
        corner_radius_medium=0.9,
        corner_radius_large=1.4,
        font=rio.Font.ROBOTO,
        monospace_font=rio.Font.ROBOTO_MONO,
    )


def create_light_theme() -> rio.Theme:
    """Light theme: a warm off-white canvas with the same teal accent."""
    return rio.Theme.from_colors(
        mode="light",
        primary_color=rio.Color.from_hex("#0D9488"),      # Teal 600
        secondary_color=rio.Color.from_hex("#14B8A6"),    # Teal 500
        background_color=rio.Color.from_hex("#F7F9FB"),   # Warm off-white
        neutral_color=rio.Color.from_hex("#FFFFFF"),      # Card surface
        hud_color=rio.Color.from_hex("#E6EBF1"),          # Elevated / border
        success_color=rio.Color.from_hex("#059669"),
        warning_color=rio.Color.from_hex("#D97706"),
        danger_color=rio.Color.from_hex("#E11D48"),
        text_color=rio.Color.from_hex("#0C1420"),
        corner_radius_small=0.5,
        corner_radius_medium=0.9,
        corner_radius_large=1.4,
        font=rio.Font.ROBOTO,
        monospace_font=rio.Font.ROBOTO_MONO,
    )


def create_app_theme() -> tuple[rio.Theme, rio.Theme]:
    """Returns dual (light, dark) theme pair for the Rio application."""
    return (create_light_theme(), create_dark_theme())


# ---------------------------------------------------------------------------
# Palette tokens for custom fills
# ---------------------------------------------------------------------------
COLOR_BG_DARK = rio.Color.from_hex("#080B11")
COLOR_SURFACE_CARD = rio.Color.from_hex("#111721")
COLOR_SURFACE_HOVER = rio.Color.from_hex("#1B2431")
COLOR_BORDER = rio.Color.from_hex("#243040")
COLOR_TEXT_PRIMARY = rio.Color.from_hex("#E8EEF6")
COLOR_TEXT_MUTED = rio.Color.from_hex("#93A2B8")
COLOR_TEXT_DIM = rio.Color.from_hex("#64748B")

# The single accent, used for emphasis rather than decoration.
COLOR_ACCENT = rio.Color.from_hex("#2DD4BF")
COLOR_ACCENT_SOFT = rio.Color.from_hex("#134E4A")

# Bullish / Bearish tokens
COLOR_UP_STRONG = rio.Color.from_hex("#34D399")    # Emerald
COLOR_UP_LIGHT = rio.Color.from_hex("#6EE7B7")
COLOR_DOWN_STRONG = rio.Color.from_hex("#FB7185")  # Rose
COLOR_DOWN_LIGHT = rio.Color.from_hex("#FDA4AF")
COLOR_NEUTRAL = rio.Color.from_hex("#93A2B8")      # Slate


def get_change_color(percentage_change: float) -> rio.Color:
    """Returns emerald for positive change, rose for negative, slate for neutral."""
    if percentage_change > 0.0:
        return COLOR_UP_STRONG
    elif percentage_change < 0.0:
        return COLOR_DOWN_STRONG
    return COLOR_NEUTRAL


def get_bucket_color(bucket: str) -> rio.Color:
    """Returns color based on bucket classification."""
    b = bucket.lower()
    if "upside" in b:
        return COLOR_UP_STRONG
    elif "downside" in b:
        return COLOR_DOWN_STRONG
    return COLOR_NEUTRAL
