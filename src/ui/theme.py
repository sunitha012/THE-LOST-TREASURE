"""Visual theme tokens for UI components.

Centralizing colors, font families, and sizing lets us restyle the entire
game from one file.
"""

from __future__ import annotations

from config.settings import (
    COLOR_AMBER,
    COLOR_BG_DEEP,
    COLOR_BG_PANEL,
    COLOR_BORDER,
    COLOR_CRIMSON,
    COLOR_EMERALD,
    COLOR_GOLD,
    COLOR_TEXT_MUTED,
    COLOR_TEXT_PRIMARY,
)

# Color tokens
BG_DEEP = COLOR_BG_DEEP
BG_PANEL = COLOR_BG_PANEL
BG_PANEL_ALPHA = (18, 22, 32, 228)
BG_BUTTON = (26, 31, 44)
BG_BUTTON_HOVER = (42, 49, 68)
BG_BUTTON_PRESSED = (20, 24, 34)
BG_BUTTON_DISABLED = (20, 22, 30)

BORDER_SUBTLE = COLOR_BORDER
BORDER_GOLD = COLOR_GOLD
BORDER_GOLD_DIM = (132, 110, 66)

TEXT_PRIMARY = COLOR_TEXT_PRIMARY
TEXT_MUTED = COLOR_TEXT_MUTED
TEXT_GOLD = COLOR_GOLD
TEXT_DISABLED = (96, 102, 116)
TEXT_EMERALD = COLOR_EMERALD
TEXT_AMBER = COLOR_AMBER
TEXT_CRIMSON = COLOR_CRIMSON

# Font names (resolved via AssetManager, falling back to Windows system fonts)
FONT_DISPLAY = "georgia"
FONT_BODY = "segoeui"
FONT_MONO = "consolas"

# Spacing & radii
RADIUS_SM = 6
RADIUS_MD = 10
BUTTON_HEIGHT = 50
BUTTON_PADDING_X = 24
