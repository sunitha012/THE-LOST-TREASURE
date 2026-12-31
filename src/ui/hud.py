"""Top gameplay HUD bar displaying progress, score, mode, and quick actions."""

from __future__ import annotations

from collections.abc import Callable

import pygame

from config.settings import VIRTUAL_WIDTH, GameMode
from src.services.game_session import GameSession
from src.ui import theme
from src.ui.button import Button


class TopHUD:
    """Compact persistent header rendered above rooms and gameplay screens."""

    HEIGHT = 56

    def __init__(
        self,
        title_font: pygame.font.Font,
        small_font: pygame.font.Font,
        *,
        on_journal: Callable[[], None],
        on_map: Callable[[], None],
        on_save: Callable[[], None],
        on_menu: Callable[[], None],
    ) -> None:
        self._title_font = title_font
        self._small_font = small_font

        btn_y = 10
        btn_h = 36
        self._buttons: list[Button] = [
            Button((VIRTUAL_WIDTH - 418, btn_y, 94, btn_h), "Journal", small_font, on_journal),
            Button((VIRTUAL_WIDTH - 314, btn_y, 90, btn_h), "Map", small_font, on_map),
            Button((VIRTUAL_WIDTH - 214, btn_y, 92, btn_h), "Save", small_font, on_save),
            Button((VIRTUAL_WIDTH - 112, btn_y, 94, btn_h), "Menu", small_font, on_menu),
        ]

    def handle_event(self, event: pygame.event.Event) -> bool:
        for btn in self._buttons:
            if btn.handle_event(event):
                return True
        return False

    def draw(self, surface: pygame.Surface, session: GameSession, level_title: str) -> None:
        bar = pygame.Surface((VIRTUAL_WIDTH, self.HEIGHT), pygame.SRCALPHA)
        bar.fill((12, 15, 22, 232))
        surface.blit(bar, (0, 0))
        pygame.draw.line(
            surface,
            theme.BORDER_GOLD_DIM,
            (0, self.HEIGHT - 1),
            (VIRTUAL_WIDTH, self.HEIGHT - 1),
            1,
        )

        # Left: Level title
        ch = ((session.current_level_id - 1) // 3) + 1
        title_surf = self._title_font.render(level_title, True, theme.TEXT_GOLD)
        surface.blit(title_surf, (20, 14))

        # Middle: Score, Clues, Mode chip
        stats_text = (
            f"Score: {session.total_score}   |   "
            f"Clues: {len(session.inventory.clues)}   |   "
            f"Ch {ch} • {session.completed_count}/15"
        )
        stats_surf = self._small_font.render(stats_text, True, theme.TEXT_PRIMARY)
        surface.blit(stats_surf, (410, 19))

        is_learn = session.mode == GameMode.LEARNING
        mode_color = theme.TEXT_EMERALD if is_learn else theme.TEXT_AMBER
        mode_lbl = "LEARNING" if is_learn else "CHALLENGE"
        chip = pygame.Rect(730, 14, 114, 28)
        pygame.draw.rect(surface, (20, 24, 34), chip, border_radius=14)
        pygame.draw.rect(surface, mode_color, chip, width=1, border_radius=14)
        m_surf = self._small_font.render(mode_lbl, True, mode_color)
        surface.blit(m_surf, m_surf.get_rect(center=chip.center))

        for btn in self._buttons:
            btn.draw(surface)
