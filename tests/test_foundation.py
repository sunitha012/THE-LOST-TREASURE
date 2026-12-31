"""Phase 1 smoke tests verifying config, mode rules, logging, and exceptions."""

from __future__ import annotations

import logging
from pathlib import Path

from config.logging_config import setup_logging
from config.settings import (
    MODE_RULES,
    SKIP_POINTS_AWARDED,
    TOTAL_CHAPTERS,
    TOTAL_LEVELS,
    VIRTUAL_HEIGHT,
    VIRTUAL_WIDTH,
    GameMode,
)
from src.core.exceptions import (
    AssetLoadError,
    CodeExecutionError,
    DatabaseError,
    GameError,
    LevelDataError,
)


def test_game_structure_constants() -> None:
    """Confirm 5 chapters x 3 levels = 15 total levels and 16:9 canvas."""
    assert TOTAL_CHAPTERS == 5
    assert TOTAL_LEVELS == 15
    assert VIRTUAL_WIDTH / VIRTUAL_HEIGHT == 16 / 9


def test_mode_rules_contract() -> None:
    """Learning mode is untimed/unlimited; Challenge mode enforces limits."""
    learning = MODE_RULES[GameMode.LEARNING]
    challenge = MODE_RULES[GameMode.CHALLENGE]

    assert learning.time_limit_seconds is None
    assert learning.max_hints_per_level is None
    assert learning.max_skips_per_level is None

    assert challenge.time_limit_seconds is not None and challenge.time_limit_seconds > 0
    assert challenge.max_hints_per_level == 2
    assert challenge.max_skips_per_level == 1
    assert challenge.require_attempt_before_skip is True
    assert SKIP_POINTS_AWARDED == 0


def test_custom_exception_hierarchy() -> None:
    """All domain exceptions inherit from GameError."""
    for exc_cls in (AssetLoadError, DatabaseError, LevelDataError, CodeExecutionError):
        assert issubclass(exc_cls, GameError)


def test_logging_creates_log_file(tmp_path: Path) -> None:
    """Logger writes cleanly to a file in the requested directory."""
    # Reset handlers so this test writes to tmp_path cleanly.
    root = logging.getLogger()
    for handler in root.handlers[:]:
        handler.close()
        root.removeHandler(handler)

    logger = setup_logging(level=logging.INFO, log_dir=tmp_path)
    logger.info("Phase 1 test log entry")

    log_file = tmp_path / "game.log"
    assert log_file.exists()
    assert "Phase 1 test log entry" in log_file.read_text(encoding="utf-8")
