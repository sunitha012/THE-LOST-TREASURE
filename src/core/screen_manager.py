"""Screen manager handling the active scene stack and fade transitions."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import pygame

from config.settings import VIRTUAL_SIZE

if TYPE_CHECKING:
    from src.screens.base_screen import BaseScreen

logger = logging.getLogger("the_lost_treasure.screens")


class ScreenManager:
    """Manages active screens polymorphically with smooth fade transitions."""

    def __init__(self, fade_duration: float = 0.25) -> None:
        self._stack: list[BaseScreen] = []
        self._fade_duration: float = max(0.05, fade_duration)
        self._transition_phase: str | None = None  # "out" | "in" | None
        self._transition_alpha: float = 0.0
        self._pending_action: tuple[str, BaseScreen | None] | None = None
        self._fade_surface: pygame.Surface | None = None

    @property
    def current(self) -> BaseScreen | None:
        """Return the top (active) screen, or None if the stack is empty."""
        return self._stack[-1] if self._stack else None

    @property
    def stack_depth(self) -> int:
        return len(self._stack)

    @property
    def is_transitioning(self) -> bool:
        return self._transition_phase is not None

    def set_initial(self, screen: BaseScreen) -> None:
        """Immediately activate the first screen with a short fade-in."""
        self._stack = [screen]
        screen.on_enter()
        self._transition_phase = "in"
        self._transition_alpha = 255.0
        logger.info("Initial screen set: %s", screen.__class__.__name__)

    def replace(self, screen: BaseScreen, *, transition: bool = True) -> None:
        """Replace the entire stack with a new screen."""
        if not transition or not self._stack:
            self._apply_replace(screen)
            return
        self._start_transition("replace", screen)

    def push(self, screen: BaseScreen, *, transition: bool = False) -> None:
        """Push an overlay screen onto the stack (e.g., Settings or Pause)."""
        if not transition:
            self._apply_push(screen)
            return
        self._start_transition("push", screen)

    def pop(self, *, transition: bool = False) -> None:
        """Close the top screen and return to the previous one."""
        if len(self._stack) <= 1:
            return
        if not transition:
            self._apply_pop()
            return
        self._start_transition("pop", None)

    def _start_transition(self, action: str, screen: BaseScreen | None) -> None:
        self._pending_action = (action, screen)
        self._transition_phase = "out"
        self._transition_alpha = 0.0

    def _apply_replace(self, screen: BaseScreen) -> None:
        while self._stack:
            self._stack.pop().on_exit()
        self._stack.append(screen)
        screen.on_enter()
        logger.info("Switched screen to: %s", screen.__class__.__name__)

    def _apply_push(self, screen: BaseScreen) -> None:
        self._stack.append(screen)
        screen.on_enter()
        logger.info("Pushed screen: %s", screen.__class__.__name__)

    def _apply_pop(self) -> None:
        popped = self._stack.pop()
        popped.on_exit()
        logger.info("Popped screen: %s -> back to %s", popped.__class__.__name__, self.current)

    def handle_event(self, event: pygame.event.Event) -> None:
        """Forward input events to the active screen when not mid-fade."""
        if self._transition_phase is not None:
            return
        active = self.current
        if active is not None:
            active.handle_event(event)

    def update(self, dt: float) -> None:
        """Advance fade transitions and update the active screen."""
        if self._transition_phase == "out":
            step = (255.0 / self._fade_duration) * dt
            self._transition_alpha = min(255.0, self._transition_alpha + step)
            if self._transition_alpha >= 255.0 and self._pending_action is not None:
                action, screen = self._pending_action
                self._pending_action = None
                if action == "replace" and screen is not None:
                    self._apply_replace(screen)
                elif action == "push" and screen is not None:
                    self._apply_push(screen)
                elif action == "pop":
                    self._apply_pop()
                self._transition_phase = "in"
        elif self._transition_phase == "in":
            step = (255.0 / self._fade_duration) * dt
            self._transition_alpha = max(0.0, self._transition_alpha - step)
            if self._transition_alpha <= 0.0:
                self._transition_phase = None

        active = self.current
        if active is not None:
            active.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the active screen (plus fade veil if transitioning)."""
        active = self.current
        if active is not None:
            active.draw(surface)

        if self._transition_phase is not None and self._transition_alpha > 0.0:
            if self._fade_surface is None or self._fade_surface.get_size() != VIRTUAL_SIZE:
                self._fade_surface = pygame.Surface(VIRTUAL_SIZE)
                self._fade_surface.fill((6, 8, 12))
            self._fade_surface.set_alpha(int(self._transition_alpha))
            surface.blit(self._fade_surface, (0, 0))
