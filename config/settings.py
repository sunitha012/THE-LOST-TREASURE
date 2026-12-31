"""Centralized application settings and gameplay constants.

Keeping paths, resolution, colors, and mode rules in one place prevents
magic numbers from spreading across the codebase and makes tuning easy.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

def get_base_dir() -> Path:
    """Return the project root (works both from source and PyInstaller)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def get_user_data_dir() -> Path:
    """Return the writable folder used for saves and runtime logs."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return get_base_dir()


BASE_DIR: Path = get_base_dir()
USER_DATA_DIR: Path = get_user_data_dir()

DATA_DIR: Path = BASE_DIR / "data"
ASSETS_DIR: Path = BASE_DIR / "assets"
SAVES_DIR: Path = USER_DATA_DIR / "saves"
LOGS_DIR: Path = USER_DATA_DIR / "logs"

DB_PATH: Path = SAVES_DIR / "the_lost_treasure.db"

# ---------------------------------------------------------------------------
# Display & Loop
# ---------------------------------------------------------------------------

GAME_TITLE: str = "THE LOST TREASURE"
GAME_SUBTITLE: str = "The Blackwood Mystery"

VIRTUAL_WIDTH: int = 1280
VIRTUAL_HEIGHT: int = 720
VIRTUAL_SIZE: tuple[int, int] = (VIRTUAL_WIDTH, VIRTUAL_HEIGHT)

TARGET_FPS: int = 60
MAX_DELTA_TIME: float = 0.05  # Clamp dt (seconds) to avoid timer spikes

# ---------------------------------------------------------------------------
# Visual Palette (Dark Cinematic Mystery Theme)
# ---------------------------------------------------------------------------

COLOR_BG_DEEP: tuple[int, int, int] = (12, 14, 20)        # Midnight slate
COLOR_BG_PANEL: tuple[int, int, int] = (22, 26, 36)       # Dark navy card
COLOR_BORDER: tuple[int, int, int] = (64, 72, 92)         # Muted steel
COLOR_GOLD: tuple[int, int, int] = (212, 175, 95)         # Treasure gold
COLOR_AMBER: tuple[int, int, int] = (217, 138, 62)        # Bypassed / warning
COLOR_CRIMSON: tuple[int, int, int] = (186, 68, 72)       # Error / danger
COLOR_EMERALD: tuple[int, int, int] = (78, 168, 126)      # Solved / success
COLOR_TEXT_PRIMARY: tuple[int, int, int] = (234, 230, 220)  # Warm parchment white
COLOR_TEXT_MUTED: tuple[int, int, int] = (150, 156, 172)    # Secondary label gray

# ---------------------------------------------------------------------------
# Gameplay & Educational Rules
# ---------------------------------------------------------------------------

TOTAL_CHAPTERS: int = 5
LEVELS_PER_CHAPTER: int = 3
TOTAL_LEVELS: int = TOTAL_CHAPTERS * LEVELS_PER_CHAPTER
QUESTIONS_PER_LEVEL: int = 5


class GameMode(StrEnum):
    """Difficulty & educational feedback modes."""

    LEARNING = "learning"
    CHALLENGE = "challenge"


@dataclass(frozen=True)
class ModeRules:
    """Rules controlling timers, hints, scoring, and Skip & Learn."""

    time_limit_seconds: int | None       # None = no strict timer
    max_hints_per_level: int | None      # None = unlimited hints
    max_skips_per_level: int | None      # None = unlimited skips
    require_attempt_before_skip: bool
    hint_penalty_points: int
    base_question_points: int
    time_bonus_multiplier: float


MODE_RULES: dict[GameMode, ModeRules] = {
    GameMode.LEARNING: ModeRules(
        time_limit_seconds=None,
        max_hints_per_level=None,
        max_skips_per_level=None,
        require_attempt_before_skip=False,
        hint_penalty_points=10,
        base_question_points=100,
        time_bonus_multiplier=0.0,
    ),
    GameMode.CHALLENGE: ModeRules(
        time_limit_seconds=120,
        max_hints_per_level=2,
        max_skips_per_level=1,
        require_attempt_before_skip=True,
        hint_penalty_points=25,
        base_question_points=150,
        time_bonus_multiplier=1.0,
    ),
}

# Skip & Learn policy (documented in docs/story_bible.md):
# - Wrong answers NEVER unlock the passcode digit.
# - Skipping reveals the correct answer + explanation, awards 0 points,
#   and unlocks the digit with a BYPASSED flag so players never soft-lock.
SKIP_POINTS_AWARDED: int = 0
MASTER_DETECTIVE_MIN_SOLVED_RATIO: float = 0.80

# ---------------------------------------------------------------------------
# Safe Code Execution Limits
# ---------------------------------------------------------------------------

CODE_EXEC_TIMEOUT_SEC: float = 2.0
CODE_EXEC_MAX_OUTPUT_BYTES: int = 16_384
