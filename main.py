"""Entry point for THE LOST TREASURE."""

from __future__ import annotations

import sys

from config.logging_config import setup_logging


def main() -> int:
    """Initialize logging, verify required libraries, and start the game."""
    logger = setup_logging()
    logger.info("Starting THE LOST TREASURE...")

    try:
        from src.core.game import Game
    except ModuleNotFoundError as exc:
        logger.error("Missing required package: %s", exc.name)
        print(
            f"\n[SETUP NEEDED] Missing Python package: '{exc.name}'.\n"
            "Install dependencies inside your virtual environment with:\n"
            "    pip install -r requirements-dev.txt\n"
        )
        return 1

    try:
        game = Game()
        game.run()
    except Exception:
        logger.exception("Fatal error during game execution.")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
