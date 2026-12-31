"""Styled interactive button widget with hover, press, and disabled states."""

from __future__ import annotations

from collections.abc import Callable

import pygame

from src.ui import theme
from src.ui.base_widget import BaseWidget


class Button(BaseWidget):
    """Clickable button styled for THE LOST TREASURE's dark mystery aesthetic."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        label: str,
        font: pygame.font.Font,
        on_click: Callable[[], None] | None = None,
        *,
        enabled: bool = True,
        accent: bool = False,
        badge: str | None = None,
        badge_font: pygame.font.Font | None = None,
    ) -> None:
        super().__init__(rect, enabled=enabled)
        self.label: str = label
        self._font: pygame.font.Font = font
        self._on_click: Callable[[], None] | None = on_click
        self.accent: bool = accent
        self.badge: str | None = badge
        self._badge_font: pygame.font.Font | None = badge_font
        self._pressed: bool = False

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Update hover/press state and invoke `on_click` on clean mouse release."""
        if not self.visible:
            return False

        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
            return False

        if not self.enabled:
            self._pressed = False
            return False

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self._pressed = True
                return True

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            was_pressed = self._pressed
            self._pressed = False
            if was_pressed and self.rect.collidepoint(event.pos):
                if self._on_click is not None:
                    self._on_click()
                return True

        return False

    def draw(self, surface: pygame.Surface) -> None:
        """Draw button background, accent border, label, and optional status badge."""
        if not self.visible:
            return

        if not self.enabled:
            bg = theme.BG_BUTTON_DISABLED
            border = (52, 58, 72)
            text_color = theme.TEXT_DISABLED
        elif self._pressed:
            bg = theme.BG_BUTTON_PRESSED
            border = theme.BORDER_GOLD
            text_color = theme.TEXT_GOLD
        elif self.hovered:
            bg = theme.BG_BUTTON_HOVER
            border = theme.BORDER_GOLD
            text_color = theme.TEXT_GOLD if self.accent else theme.TEXT_PRIMARY
        else:
            bg = (36, 40, 56) if self.accent else theme.BG_BUTTON
            border = theme.BORDER_GOLD_DIM if self.accent else theme.BORDER_SUBTLE
            text_color = theme.TEXT_GOLD if self.accent else theme.TEXT_PRIMARY

        # Soft drop shadow for depth.
        shadow_rect = self.rect.move(0, 3)
        shadow_surf = pygame.Surface(shadow_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(
            shadow_surf,
            (0, 0, 0, 90),
            shadow_surf.get_rect(),
            border_radius=theme.RADIUS_SM,
        )
        surface.blit(shadow_surf, shadow_rect.topleft)

        pygame.draw.rect(surface, bg, self.rect, border_radius=theme.RADIUS_SM)
        pygame.draw.rect(
            surface,
            border,
            self.rect,
            width=2 if (self.hovered or self.accent) else 1,
            border_radius=theme.RADIUS_SM,
        )

        # Left gold indicator tick on hover for crisp tactile feedback.
        if self.enabled and self.hovered:
            tick = pygame.Rect(self.rect.x + 10, self.rect.centery - 9, 3, 18)
            pygame.draw.rect(surface, theme.BORDER_GOLD, tick, border_radius=2)

        label_surf = self._font.render(self.label, True, text_color)
        label_rect = label_surf.get_rect(center=self.rect.center)
        if self.badge and self._badge_font is not None:
            label_rect.centerx = self.rect.x + (self.rect.width // 2) - 24
        surface.blit(label_surf, label_rect)

        if self.badge and self._badge_font is not None:
            badge_surf = self._badge_font.render(self.badge, True, theme.TEXT_MUTED)
            badge_rect = badge_surf.get_rect(
                midright=(self.rect.right - 14, self.rect.centery)
            )
            surface.blit(badge_surf, badge_rect)
