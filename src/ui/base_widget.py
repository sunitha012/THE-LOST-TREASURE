"""Abstract base class for reusable UI widgets."""

from __future__ import annotations

from abc import ABC, abstractmethod

import pygame


class BaseWidget(ABC):
    """Shared contract for interactive UI elements (buttons, sliders, inputs)."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        *,
        enabled: bool = True,
        visible: bool = True,
    ) -> None:
        self.rect: pygame.Rect = pygame.Rect(rect)
        self.enabled: bool = enabled
        self.visible: bool = visible
        self.hovered: bool = False

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Process a Pygame event. Return True if the widget consumed it."""
        return False

    def update(self, dt: float) -> None:  # noqa: B027
        """Update animations or hover transitions."""

    @abstractmethod
    def draw(self, surface: pygame.Surface) -> None:
        """Render the widget onto `surface`."""
