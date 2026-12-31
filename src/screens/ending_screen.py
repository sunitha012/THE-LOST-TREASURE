"""Final Ending screen revealing which of the 3 endings the player earned."""

from __future__ import annotations

import pygame

from config.settings import VIRTUAL_HEIGHT, VIRTUAL_SIZE, VIRTUAL_WIDTH
from src.core.context import GameContext
from src.screens.base_screen import BaseScreen
from src.services.ending_evaluator import EndingResult
from src.ui import theme
from src.ui.button import Button
from src.ui.text_utils import draw_wrapped_text


class EndingScreen(BaseScreen):
    """Displays the final narrative epilogue, ending title, and replay options."""

    def __init__(self, context: GameContext, ending: EndingResult) -> None:
        super().__init__(context)
        self.ending = ending
        self._bg = context.assets.get_image("backgrounds/room_15.png", VIRTUAL_SIZE, alpha=False)
        self._eyebrow_font = context.assets.get_font(theme.FONT_MONO, 15)
        self._title_font = context.assets.get_font(theme.FONT_DISPLAY, 54, bold=True)
        self._tag_font = context.assets.get_font(theme.FONT_DISPLAY, 24)
        self._body_font = context.assets.get_font(theme.FONT_BODY, 19)
        self._btn_font = context.assets.get_font(theme.FONT_BODY, 17, bold=True)

        self._menu_btn = Button(
            (VIRTUAL_WIDTH // 2 - 220, VIRTUAL_HEIGHT - 102, 200, 48),
            "Main Menu",
            self._btn_font,
            on_click=self._go_menu,
        )
        self._dash_btn = Button(
            (VIRTUAL_WIDTH // 2 + 20, VIRTUAL_HEIGHT - 102, 200, 48),
            "View Dashboard",
            self._btn_font,
            on_click=self._go_dash,
            accent=True,
        )

    def _go_menu(self) -> None:
        from src.screens.main_menu_screen import MainMenuScreen

        self.context.screens.replace(MainMenuScreen(self.context), transition=True)

    def _go_dash(self) -> None:
        from src.screens.dashboard_screen import DashboardScreen

        self.context.screens.push(DashboardScreen(self.context), transition=True)

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._menu_btn.handle_event(event) or self._dash_btn.handle_event(event):
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._go_menu()

    def update(self, dt: float) -> None:  # noqa: ARG002
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._bg, (0, 0))
        veil = pygame.Surface(VIRTUAL_SIZE, pygame.SRCALPHA)
        veil.fill((6, 8, 14, 210))
        surface.blit(veil, (0, 0))

        card = pygame.Rect(140, 82, VIRTUAL_WIDTH - 280, 500)
        pygame.draw.rect(surface, theme.BG_PANEL, card, border_radius=14)
        pygame.draw.rect(surface, theme.BORDER_GOLD, card, width=2, border_radius=14)

        eye_text = "CASE CLOSED — THE BLACKWOOD MYSTERY"
        eye = self._eyebrow_font.render(eye_text, True, theme.TEXT_MUTED)
        surface.blit(eye, eye.get_rect(center=(VIRTUAL_WIDTH // 2, 134)))

        t_color = {
            "master_detective": theme.TEXT_GOLD,
            "truth_seeker": (156, 206, 232),
            "treasure_hunter": theme.TEXT_AMBER,
        }.get(self.ending.ending_id, theme.TEXT_GOLD)

        title = self._title_font.render(self.ending.title, True, t_color)
        surface.blit(title, title.get_rect(center=(VIRTUAL_WIDTH // 2, 198)))

        tag = self._tag_font.render(self.ending.tagline, True, theme.TEXT_PRIMARY)
        surface.blit(tag, tag.get_rect(center=(VIRTUAL_WIDTH // 2, 250)))

        pygame.draw.line(
            surface,
            theme.BORDER_GOLD_DIM,
            (card.left + 90, 286),
            (card.right - 90, 286),
            1,
        )

        draw_wrapped_text(
            surface,
            self.ending.summary,
            self._body_font,
            theme.TEXT_PRIMARY,
            pygame.Rect(card.left + 76, 314, card.width - 152, 190),
            line_spacing=8,
            align="center",
        )

        note = self._eyebrow_font.render(self.ending.verdict_note, True, theme.TEXT_EMERALD)
        surface.blit(note, note.get_rect(center=(VIRTUAL_WIDTH // 2, card.bottom - 58)))

        if self.context.session is not None:
            s = self.context.session
            stats = (
                f"Final Score: {s.total_score}  •  "
                f"Clues: {len(s.inventory.clues)}  •  "
                f"Best Streak: {s.best_streak}  •  "
                f"Achievements: {len(s.achievements)}"
            )
            st_surf = self._eyebrow_font.render(stats, True, theme.TEXT_MUTED)
            surface.blit(st_surf, st_surf.get_rect(center=(VIRTUAL_WIDTH // 2, card.bottom - 26)))

        self._menu_btn.draw(surface)
        self._dash_btn.draw(surface)
