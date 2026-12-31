"""Abstract base class for all game screens."""

from __future__ import annotations

from abc import ABC, abstractmethod

import pygame

from src.core.context import GameContext


class BaseScreen(ABC):
    """Polymorphic contract managed by `ScreenManager`.

    Every concrete screen (Main Menu, Settings, Room, Puzzle, etc.) inherits
    from `BaseScreen` and implements `handle_event`, `update`, and `draw`.
    """

    def __init__(self, context: GameContext) -> None:
        self.context: GameContext = context

    def on_enter(self) -> None:  # noqa: B027
        """Called when this screen becomes active."""

    def on_exit(self) -> None:  # noqa: B027
        """Called when this screen is replaced or popped."""

    @abstractmethod
    def handle_event(self, event: pygame.event.Event) -> None:
        """Process a Pygame event in virtual canvas coordinates."""

    @abstractmethod
    def update(self, dt: float) -> None:
        """Advance screen state by `dt` seconds."""

    @abstractmethod
    def draw(self, surface: pygame.Surface) -> None:
        """Render the screen onto the 1280x720 virtual canvas."""
