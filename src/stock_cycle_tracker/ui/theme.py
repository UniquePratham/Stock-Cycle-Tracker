"""Design tokens and Rio themes.

Light-first. The product is a research workstation: a light canvas with hairline
borders reads as a document, which is what a table of reference dates should
feel like. A dark theme carries the same tokens, so every screen works in both
modes instead of one being an afterthought.

Colours are exposed through `tokens(session)` rather than module-level
constants. A constant is frozen to a single palette, which is exactly how the
previous light mode ended up painting dark surfaces with dark text: every view
imported the dark values directly.

Semantics, not decoration:

* `accent` marks the one thing to act on. It is never used for a large fill.
* `up` / `down` mean market performance and nothing else.
* `border` is a hairline. Depth comes from the surface ramp, not shadows.
"""

from __future__ import annotations

from dataclasses import dataclass

import rio

# ---------------------------------------------------------------------------
# Palettes
# ---------------------------------------------------------------------------

_LIGHT = {
    "canvas": "#F5F7FA",
    "surface": "#FFFFFF",
    "surface_raised": "#F8FAFC",
    "surface_hover": "#EEF2F6",
    "border": "#E5EAF0",
    "border_strong": "#CBD5E1",
    "text": "#172033",
    "text_muted": "#64748B",
    "text_dim": "#94A3B8",
    "accent": "#2563A6",
    "accent_soft": "#E8F0F9",
    "up": "#159B77",
    "down": "#D95757",
    "nav": "#111C2E",
    "nav_text": "#C7D2E0",
    "nav_active": "#1E2E45",
    "shadow": "#0F172A1F",
}

_DARK = {
    "canvas": "#0B1220",
    "surface": "#111A2B",
    "surface_raised": "#162034",
    "surface_hover": "#1C2942",
    "border": "#22304A",
    "border_strong": "#33456A",
    "text": "#E8EEF7",
    "text_muted": "#94A3B8",
    "text_dim": "#64748B",
    "accent": "#4C8FD6",
    "accent_soft": "#16283F",
    "up": "#2FBF8F",
    "down": "#F0736F",
    "nav": "#0A111E",
    "nav_text": "#A9B8CC",
    "nav_active": "#16233A",
    "shadow": "#00000066",
}


def _c(hex_value: str) -> rio.Color:
    return rio.Color.from_hex(hex_value)


@dataclass(frozen=True)
class Tokens:
    """Every colour a screen may use, resolved for the active theme."""

    is_dark: bool
    canvas: rio.Color
    surface: rio.Color
    surface_raised: rio.Color
    surface_hover: rio.Color
    border: rio.Color
    border_strong: rio.Color
    text: rio.Color
    text_muted: rio.Color
    text_dim: rio.Color
    accent: rio.Color
    accent_soft: rio.Color
    up: rio.Color
    down: rio.Color
    nav: rio.Color
    nav_text: rio.Color
    nav_active: rio.Color
    shadow: rio.Color

    @property
    def neutral(self) -> rio.Color:
        """The colour for a value that is neither a gain nor a loss."""
        return self.text_muted


def _build_tokens(p: dict[str, str], *, is_dark: bool) -> Tokens:
    return Tokens(
        is_dark=is_dark,
        canvas=_c(p["canvas"]),
        surface=_c(p["surface"]),
        surface_raised=_c(p["surface_raised"]),
        surface_hover=_c(p["surface_hover"]),
        border=_c(p["border"]),
        border_strong=_c(p["border_strong"]),
        text=_c(p["text"]),
        text_muted=_c(p["text_muted"]),
        text_dim=_c(p["text_dim"]),
        accent=_c(p["accent"]),
        accent_soft=_c(p["accent_soft"]),
        up=_c(p["up"]),
        down=_c(p["down"]),
        nav=_c(p["nav"]),
        nav_text=_c(p["nav_text"]),
        nav_active=_c(p["nav_active"]),
        shadow=_c(p["shadow"]),
    )


LIGHT_TOKENS = _build_tokens(_LIGHT, is_dark=False)
DARK_TOKENS = _build_tokens(_DARK, is_dark=True)


def tokens(session: rio.Session) -> Tokens:
    """The token set for the theme this session is currently rendering with."""
    try:
        is_light = bool(getattr(session.theme, "is_light_theme", False))
    except Exception:
        is_light = True
    return LIGHT_TOKENS if is_light else DARK_TOKENS


def is_dark(session: rio.Session) -> bool:
    return tokens(session).is_dark


# ---------------------------------------------------------------------------
# Rio themes
# ---------------------------------------------------------------------------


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
    body = rio.Font.from_google_fonts("Inter")
    mono = rio.Font.from_google_fonts("JetBrains Mono")

    text_color = _c(p["text"])
    heading_style = rio.TextStyle(
        font=body,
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
        corner_radius_small=0.3,
        corner_radius_medium=0.45,
        corner_radius_large=0.6,
        shadow_color=_c(p["shadow"]),
        monospace_font=mono,
        heading1_style=heading_style,
        heading2_style=heading_style.replace(font_size=1.7),
        heading3_style=heading_style.replace(font_size=1.2),
        text_style=heading_style.replace(font_size=1.0),
    )


def create_dark_theme() -> rio.Theme:
    return _build(_DARK, mode="dark")


def create_light_theme() -> rio.Theme:
    return _build(_LIGHT, mode="light")


def create_app_theme() -> tuple[rio.Theme, rio.Theme]:
    """Returns the (light, dark) theme pair for the Rio application."""
    return (create_light_theme(), create_dark_theme())


# ---------------------------------------------------------------------------
# Semantic colour helpers
# ---------------------------------------------------------------------------


def get_change_color(percentage_change: float, t: Tokens) -> rio.Color:
    """Green for a gain, red for a loss, muted for flat."""
    if percentage_change > 0.0:
        return t.up
    if percentage_change < 0.0:
        return t.down
    return t.neutral


def get_bucket_color(bucket: str, t: Tokens) -> rio.Color:
    """Colour for a cycle bucket classification."""
    lowered = bucket.lower()
    if "upside" in lowered:
        return t.up
    if "downside" in lowered:
        return t.down
    return t.neutral


def change_arrow(percentage_change: float) -> str:
    """A direction glyph, so performance is not signalled by colour alone."""
    if percentage_change > 0.0:
        return "material/arrow-upward"
    if percentage_change < 0.0:
        return "material/arrow-downward"
    return "material/remove"
