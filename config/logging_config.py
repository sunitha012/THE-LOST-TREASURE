"""Logging configuration for THE LOST TREASURE.

Logs warnings and debug information to both the console and a rotating
log file under `logs/game.log` so crashes are easy to diagnose.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from config.settings import LOGS_DIR


def setup_logging(level: int = logging.INFO, log_dir: Path | None = None) -> logging.Logger:
    """Configure root logging once and return the application logger."""
    target_dir = log_dir or LOGS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    log_file = target_dir / "game.log"

    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Avoid attaching duplicate handlers if called multiple times (e.g. in tests).
    if not root_logger.handlers:
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=1_048_576,  # 1 MB per file
            backupCount=3,
            encoding="utf-8",
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)

        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)

        root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)

    return logging.getLogger("the_lost_treasure")
