"""Shared runtime context and coordinate scaling helpers.

Passing a single `GameContext` object into screens keeps constructors clean
and avoids scattering global variables across the codebase.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from config.settings import VIRTUAL_HEIGHT, VIRTUAL_WIDTH, GameMode
from src.core.asset_manager import AssetManager
from src.core.audio_manager import AudioManager
from src.core.screen_manager import ScreenManager

if TYPE_CHECKING:
    from src.data_access.level_loader import LevelLoader
    from src.data_access.save_manager import SaveManager
    from src.services.game_session import GameSession
    from src.services.question_engine import QuestionEngine


def compute_letterbox_transform(
    window_size: tuple[int, int],
    virtual_size: tuple[int, int] = (VIRTUAL_WIDTH, VIRTUAL_HEIGHT),
) -> tuple[float, int, int, int, int]:
    """Return `(scale, offset_x, offset_y, scaled_w, scaled_h)` for 16:9 letterboxing."""
    win_w, win_h = max(1, window_size[0]), max(1, window_size[1])
    virt_w, virt_h = virtual_size
    scale = min(win_w / virt_w, win_h / virt_h)
    scaled_w = max(1, int(virt_w * scale))
    scaled_h = max(1, int(virt_h * scale))
    offset_x = (win_w - scaled_w) // 2
    offset_y = (win_h - scaled_h) // 2
    return scale, offset_x, offset_y, scaled_w, scaled_h


def window_to_virtual(
    pos: tuple[int, int],
    window_size: tuple[int, int],
    virtual_size: tuple[int, int] = (VIRTUAL_WIDTH, VIRTUAL_HEIGHT),
) -> tuple[int, int]:
    """Convert a mouse position from OS window pixels into virtual canvas coordinates."""
    scale, offset_x, offset_y, _, _ = compute_letterbox_transform(window_size, virtual_size)
    virt_x = int((pos[0] - offset_x) / scale)
    virt_y = int((pos[1] - offset_y) / scale)
    virt_x = max(0, min(virtual_size[0] - 1, virt_x))
    virt_y = max(0, min(virtual_size[1] - 1, virt_y))
    return virt_x, virt_y


@dataclass
class GameContext:
    """Dependency container shared across screens and UI widgets."""

    assets: AssetManager
    audio: AudioManager
    screens: ScreenManager
    quit_callback: Callable[[], None]
    default_mode: GameMode = GameMode.LEARNING
    has_saved_game: bool = False
    save_manager: SaveManager | None = None
    loader: LevelLoader | None = None
    question_engine: QuestionEngine | None = None
    session: GameSession | None = None
    status_toast: str = ""
    _toast_timer: float = field(default=0.0, init=False)

    def show_toast(self, message: str, duration: float = 2.6) -> None:
        """Display a brief non-blocking status banner at the bottom of the screen."""
        self.status_toast = message
        self._toast_timer = duration

    def update_toast(self, dt: float) -> None:
        if self._toast_timer > 0.0:
            self._toast_timer = max(0.0, self._toast_timer - dt)
            if self._toast_timer == 0.0:
                self.status_toast = ""
