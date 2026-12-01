"""Application theme.

A single accent, an explicit surface ramp, and palettes built by hand rather
than derived. `Theme.from_colors` computes `background_variant` by *lightening*
the base colour, which on a dark theme turns every text input into a pale grey
box that reads as disabled. Every palette here is stated outright so the input
fields, cards and hover states are the colours intended.

Typography carries the character: a geometric display face for headings and
numbers, and a humanist sans for body copy. Numbers use a tabular monospace so
columns of figures line up.
"""

from __future__ import annotations

import rio

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------

# Dark: a deep blue-black canvas with a warm-neutral surface ramp. The accent is
# a single amber-gold, which reads as "market" rather than the teal/indigo that
# every dashboard template uses.
_DARK = {
    "canvas": "#0A0E14",
    "surface": "#111823",
    "surface_raised": "#18212E",
    "surface_hover": "#1E2938",
    "border": "#243040",
    "border_strong": "#334155",
    "text": "#EEF2F7",
    "text_muted": "#94A3B8",
    "text_dim": "#64748B",
    "accent": "#F5B544",
    "accent_soft": "#3A2E14",
    "up": "#3DDC97",
    "down": "#FF6B81",
}

# Light: warm paper, not clinical white. Same accent, darkened for contrast.
_LIGHT = {
    "canvas": "#FAF8F5",
    "surface": "#FFFFFF",
    "surface_raised": "#F4F1EC",
    "surface_hover": "#EDE9E2",
    "border": "#E2DDD5",
    "border_strong": "#CFC8BD",
    "text": "#14181F",
    "text_muted": "#5A6472",
    "text_dim": "#8A94A3",
    "accent": "#B45309",
    "accent_soft": "#FDF0DC",
    "up": "#047857",
    "down": "#BE123C",
}


def _c(hex_value: str) -> rio.Color:
    return rio.Color.from_hex(hex_value)


def _palette(
    background: str,
    variant: str,
    active: str,
    foreground: str,
) -> rio.theme.Palette:
    """Builds a palette with every state stated explicitly.

    `Palette.from_color` derives `background_variant` by lightening, which is
    wrong for a dark theme: it produces a pale grey that makes inputs look
    disabled.
    """
    return rio.theme.Palette(
        background=_c(background),
        background_variant=_c(variant),
        background_active=_c(active),
        foreground=_c(foreground),
    )


def _build(p: dict[str, str], *, mode: str) -> rio.Theme:
    """Assembles a theme from one palette dictionary."""
    display = rio.Font.from_google_fonts("Space Grotesk")
    body = rio.Font.from_google_fonts("Inter")
    mono = rio.Font.from_google_fonts("JetBrains Mono")

    text_color = _c(p["text"])
    heading_style = rio.TextStyle(
        font=display,
        fill=text_color,
        font_size=2.3,
        italic=False,
        font_weight="normal",
        underlined=False,
        strikethrough=False,
        all_caps=False,
    )

    # `Theme.__init__` is blocked; `_create_new` is the supported constructor.
    return rio.Theme._create_new(
        primary_palette=_palette(p["accent"], p["accent_soft"], p["accent"], p["canvas"]),
        secondary_palette=_palette(p["surface_raised"], p["surface_hover"], p["border_strong"], p["text"]),
        background_palette=_palette(p["canvas"], p["surface"], p["surface_raised"], p["text"]),
        # `neutral` is the card surface. Its `background_variant` is what a
        # TextInput paints itself with, so it must be a *surface* colour, not a
        # lightened tint.
        neutral_palette=_palette(p["surface"], p["surface_raised"], p["surface_hover"], p["text"]),
        hud_palette=_palette(p["surface_raised"], p["surface_hover"], p["border_strong"], p["text"]),
        disabled_palette=_palette(p["surface"], p["surface"], p["surface"], p["text_dim"]),
        success_palette=_palette(p["up"], p["up"], p["up"], p["canvas"]),
        warning_palette=_palette(p["accent"], p["accent"], p["accent"], p["canvas"]),
        danger_palette=_palette(p["down"], p["down"], p["down"], p["canvas"]),
        corner_radius_small=0.35,
        corner_radius_medium=0.6,
        corner_radius_large=0.9,
        shadow_color=rio.Color.from_hex("#00000055" if mode == "dark" else "#00000018"),
        monospace_font=mono,
        heading1_style=heading_style,
        heading2_style=heading_style.replace(font_size=1.7),
        heading3_style=heading_style.replace(font_size=1.2),
        text_style=heading_style.replace(font=body, font_size=1.0),
    )


def create_dark_theme() -> rio.Theme:
    return _build(_DARK, mode="dark")


def create_light_theme() -> rio.Theme:
    return _build(_LIGHT, mode="light")


def create_app_theme() -> tuple[rio.Theme, rio.Theme]:
    """Returns the (light, dark) theme pair for the Rio application."""
    return (create_light_theme(), create_dark_theme())


# ---------------------------------------------------------------------------
# Tokens for custom fills
# ---------------------------------------------------------------------------
COLOR_BG_DARK = _c(_DARK["canvas"])
COLOR_SURFACE_CARD = _c(_DARK["surface"])
COLOR_SURFACE_RAISED = _c(_DARK["surface_raised"])
COLOR_SURFACE_HOVER = _c(_DARK["surface_hover"])
COLOR_BORDER = _c(_DARK["border"])
COLOR_BORDER_STRONG = _c(_DARK["border_strong"])
COLOR_TEXT_PRIMARY = _c(_DARK["text"])
COLOR_TEXT_MUTED = _c(_DARK["text_muted"])
COLOR_TEXT_DIM = _c(_DARK["text_dim"])

COLOR_ACCENT = _c(_DARK["accent"])
COLOR_ACCENT_SOFT = _c(_DARK["accent_soft"])

COLOR_UP_STRONG = _c(_DARK["up"])
COLOR_UP_LIGHT = _c("#7BEBC0")
COLOR_DOWN_STRONG = _c(_DARK["down"])
COLOR_DOWN_LIGHT = _c("#FFA3B0")
COLOR_NEUTRAL = _c(_DARK["text_muted"])


def get_change_color(percentage_change: float) -> rio.Color:
    """Emerald for a gain, rose for a loss, slate for flat."""
    if percentage_change > 0.0:
        return COLOR_UP_STRONG
    if percentage_change < 0.0:
        return COLOR_DOWN_STRONG
    return COLOR_NEUTRAL


def get_bucket_color(bucket: str) -> rio.Color:
    """Colour for a cycle bucket classification."""
    b = bucket.lower()
    if "upside" in b:
        return COLOR_UP_STRONG
    if "downside" in b:
        return COLOR_DOWN_STRONG
    return COLOR_NEUTRAL
