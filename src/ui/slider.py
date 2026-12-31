"""Horizontal draggable slider widget for audio volume controls."""

from __future__ import annotations

from collections.abc import Callable

import pygame

from src.ui import theme
from src.ui.base_widget import BaseWidget


class Slider(BaseWidget):
    """Maps a draggable knob smoothly onto the normalized range [0.0, 1.0]."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        value: float = 0.5,
        on_change: Callable[[float], None] | None = None,
        *,
        enabled: bool = True,
    ) -> None:
        super().__init__(rect, enabled=enabled)
        self._value: float = max(0.0, min(1.0, float(value)))
        self._on_change: Callable[[float], None] | None = on_change
        self._dragging: bool = False

    @property
    def value(self) -> float:
        return self._value

    @value.setter
    def value(self, new_value: float) -> None:
        clamped = max(0.0, min(1.0, float(new_value)))
        if clamped != self._value:
            self._value = clamped
            if self._on_change is not None:
                self._on_change(self._value)

    def _value_from_x(self, x: int) -> float:
        if self.rect.width <= 0:
            return 0.0
        ratio = (x - self.rect.left) / self.rect.width
        return max(0.0, min(1.0, ratio))

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle mouse click and drag gestures along the slider track."""
        if not self.visible or not self.enabled:
            self._dragging = False
            return False

        hit_area = self.rect.inflate(16, 18)

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if hit_area.collidepoint(event.pos):
                self._dragging = True
                self.value = self._value_from_x(event.pos[0])
                return True

        elif event.type == pygame.MOUSEMOTION:
            self.hovered = hit_area.collidepoint(event.pos)
            if self._dragging:
                self.value = self._value_from_x(event.pos[0])
                return True

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self._dragging:
                self._dragging = False
                return True

        return False

    def draw(self, surface: pygame.Surface) -> None:
        """Draw track, active filled portion, and gold circular handle."""
        if not self.visible:
            return

        track_h = 8
        track_rect = pygame.Rect(
            self.rect.left,
            self.rect.centery - track_h // 2,
            self.rect.width,
            track_h,
        )
        pygame.draw.rect(surface, (44, 50, 66), track_rect, border_radius=4)

        fill_w = int(self.rect.width * self._value)
        if fill_w > 0:
            fill_rect = pygame.Rect(track_rect.left, track_rect.top, fill_w, track_h)
            pygame.draw.rect(surface, theme.BORDER_GOLD, fill_rect, border_radius=4)

        knob_x = track_rect.left + fill_w
        knob_radius = 12 if (self.hovered or self._dragging) else 10
        pygame.draw.circle(surface, theme.BG_DEEP, (knob_x, track_rect.centery), knob_radius + 2)
        pygame.draw.circle(surface, theme.BORDER_GOLD, (knob_x, track_rect.centery), knob_radius)
        pygame.draw.circle(surface, theme.TEXT_PRIMARY, (knob_x, track_rect.centery), 4)
