"""Custom exception hierarchy for THE LOST TREASURE.

Using dedicated exception classes makes error handling clearer than
catching bare `Exception` everywhere.
"""


class GameError(Exception):
    """Base exception for all game-specific errors."""


class AssetLoadError(GameError):
    """Raised when an image, font, or audio file cannot be loaded."""


class DatabaseError(GameError):
    """Raised when a SQLite query, migration, or save operation fails."""


class LevelDataError(GameError):
    """Raised when a level or suspect JSON file is missing or invalid."""


class CodeExecutionError(GameError):
    """Raised when player-submitted code fails safety checks or times out."""
