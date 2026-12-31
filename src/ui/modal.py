"""Reusable dark-mystery modal dialog overlay."""

from __future__ import annotations

from collections.abc import Callable

import pygame

from config.settings import VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.ui import theme
from src.ui.button import Button
from src.ui.text_utils import draw_wrapped_text


class ModalDialog:
    """Centered overlay card with title, wrapped message, and action button(s)."""

    def __init__(
        self,
        title: str,
        message: str,
        title_font: pygame.font.Font,
        body_font: pygame.font.Font,
        btn_font: pygame.font.Font,
        *,
        accent_color: tuple[int, int, int] = theme.BORDER_GOLD,
        primary_label: str = "OK",
        on_primary: Callable[[], None] | None = None,
        secondary_label: str | None = None,
        on_secondary: Callable[[], None] | None = None,
        width: int = 660,
        height: int = 310,
    ) -> None:
        self.title = title
        self.message = message
        self._title_font = title_font
        self._body_font = body_font
        self._accent = accent_color
        self._rect = pygame.Rect(
            (VIRTUAL_WIDTH - width) // 2,
            (VIRTUAL_HEIGHT - height) // 2,
            width,
            height,
        )
        self._buttons: list[Button] = []
        btn_y = self._rect.bottom - 66
        if secondary_label is not None:
            self._buttons.append(
                Button(
                    (self._rect.centerx - 210, btn_y, 195, 44),
                    secondary_label,
                    btn_font,
                    on_click=on_secondary,
                )
            )
            self._buttons.append(
                Button(
                    (self._rect.centerx + 15, btn_y, 195, 44),
                    primary_label,
                    btn_font,
                    on_click=on_primary,
                    accent=True,
                )
            )
        else:
            self._buttons.append(
                Button(
                    (self._rect.centerx - 105, btn_y, 210, 44),
                    primary_label,
                    btn_font,
                    on_click=on_primary,
                    accent=True,
                )
            )
        self._on_primary = on_primary

    def handle_event(self, event: pygame.event.Event) -> bool:
        for btn in self._buttons:
            if btn.handle_event(event):
                return True
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_ESCAPE):
            if self._on_primary is not None:
                self._on_primary()
            return True
        # Consume mouse clicks while modal is open so background hotspots don't fire.
        return event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)

    def draw(self, surface: pygame.Surface) -> None:
        veil = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        veil.fill((6, 8, 12, 185))
        surface.blit(veil, (0, 0))

        card = pygame.Surface(self._rect.size, pygame.SRCALPHA)
        pygame.draw.rect(card, (18, 22, 32, 248), card.get_rect(), border_radius=12)
        pygame.draw.rect(card, self._accent, card.get_rect(), width=2, border_radius=12)
        surface.blit(card, self._rect.topleft)

        t_surf = self._title_font.render(self.title, True, self._accent)
        surface.blit(
            t_surf,
            t_surf.get_rect(center=(self._rect.centerx, self._rect.top + 42)),
        )
        pygame.draw.line(
            surface,
            theme.BORDER_SUBTLE,
            (self._rect.left + 40, self._rect.top + 70),
            (self._rect.right - 40, self._rect.top + 70),
            1,
        )
        draw_wrapped_text(
            surface,
            self.message,
            self._body_font,
            theme.TEXT_PRIMARY,
            pygame.Rect(
                self._rect.left + 44,
                self._rect.top + 92,
                self._rect.width - 88,
                self._rect.height - 172,
            ),
            line_spacing=6,
            align="center",
        )
        for btn in self._buttons:
            btn.draw(surface)
