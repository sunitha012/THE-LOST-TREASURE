"""Interactive Chapter & Level Map showing all 5 chapters and 15 levels."""

from __future__ import annotations

import pygame

from config.settings import VIRTUAL_HEIGHT, VIRTUAL_SIZE, VIRTUAL_WIDTH
from src.core.context import GameContext
from src.screens.base_screen import BaseScreen
from src.ui import theme
from src.ui.button import Button

CHAPTER_TITLES = {
    1: "Chapter 1: Mansion Mystery",
    2: "Chapter 2: Secrets of the Past",
    3: "Chapter 3: Three Suspects",
    4: "Chapter 4: Hidden Island",
    5: "Chapter 5: Final Revelation",
}


class ChapterMapScreen(BaseScreen):
    """Allows players to enter any unlocked level across Chapters 1–5."""

    def __init__(self, context: GameContext) -> None:
        super().__init__(context)
        self._bg = context.assets.get_image("backgrounds/menu_bg.png", VIRTUAL_SIZE, alpha=False)
        self._title_font = context.assets.get_font(theme.FONT_DISPLAY, 36, bold=True)
        self._ch_font = context.assets.get_font(theme.FONT_BODY, 17, bold=True)
        self._btn_font = context.assets.get_font(theme.FONT_BODY, 15, bold=True)
        self._small_font = context.assets.get_font(theme.FONT_MONO, 13)

        self._level_buttons: list[tuple[int, Button, pygame.Rect]] = []
        self._build_grid()

        self._back_btn = Button(
            (46, VIRTUAL_HEIGHT - 68, 170, 42),
            "Back",
            self._btn_font,
            on_click=self._go_back,
        )
        self._dash_btn = Button(
            (VIRTUAL_WIDTH - 236, VIRTUAL_HEIGHT - 68, 190, 42),
            "Player Dashboard",
            self._btn_font,
            on_click=self._open_dashboard,
        )

    def _build_grid(self) -> None:
        self._level_buttons.clear()
        session = self.context.session
        loader = self.context.loader
        if session is None or loader is None:
            return

        start_y = 112
        row_h = 98
        card_w = 340
        card_h = 56
        gap_x = 34
        start_x = (VIRTUAL_WIDTH - (3 * card_w + 2 * gap_x)) // 2

        for ch in range(1, 6):
            y = start_y + (ch - 1) * row_h + 26
            for col in range(3):
                lid = (ch - 1) * 3 + col + 1
                lvl = loader.load_level(lid)
                x = start_x + col * (card_w + gap_x)
                rect = pygame.Rect(x, y, card_w, card_h)
                unlocked = session.is_level_unlocked(lid)
                completed = session.is_level_completed(lid)
                box = session.get_box(lid)

                if completed:
                    badge = f"{box.solved_count}/5 PERFECT" if box.bypassed_count == 0 else "DONE"
                elif unlocked:
                    badge = f"{box.solved_count + box.bypassed_count}/5"
                else:
                    badge = "LOCKED"

                btn = Button(
                    rect,
                    f"Lv {lid}: {lvl.title}",
                    self._btn_font,
                    on_click=lambda level_id=lid: self._enter_level(level_id),
                    enabled=unlocked,
                    accent=(lid == session.current_level_id and unlocked),
                    badge=badge,
                    badge_font=self._small_font,
                )
                self._level_buttons.append((lid, btn, rect))

    def _enter_level(self, level_id: int) -> None:
        from src.screens.room_screen import RoomScreen

        self.context.audio.play_sfx("audio/sfx/click.wav")
        if self.context.session is not None:
            self.context.session.current_level_id = level_id
            self.context.session.save()
        self.context.screens.replace(RoomScreen(self.context, level_id), transition=True)

    def _open_dashboard(self) -> None:
        from src.screens.dashboard_screen import DashboardScreen

        self.context.audio.play_sfx("audio/sfx/click.wav")
        self.context.screens.push(DashboardScreen(self.context), transition=True)

    def _go_back(self) -> None:
        self.context.audio.play_sfx("audio/sfx/click.wav")
        if self.context.screens.stack_depth > 1:
            self.context.screens.pop(transition=True)
        elif self.context.session is not None:
            from src.screens.room_screen import RoomScreen

            self.context.screens.replace(
                RoomScreen(self.context, self.context.session.current_level_id),
                transition=True,
            )
        else:
            from src.screens.main_menu_screen import MainMenuScreen

            self.context.screens.replace(MainMenuScreen(self.context), transition=True)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._go_back()
            return
        if self._back_btn.handle_event(event) or self._dash_btn.handle_event(event):
            return
        for _, btn, _ in self._level_buttons:
            if btn.handle_event(event):
                return

    def update(self, dt: float) -> None:  # noqa: ARG002
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._bg, (0, 0))
        veil = pygame.Surface(VIRTUAL_SIZE, pygame.SRCALPHA)
        veil.fill((8, 10, 16, 200))
        surface.blit(veil, (0, 0))

        title = self._title_font.render("Investigation Map — 5 Chapters", True, theme.TEXT_GOLD)
        surface.blit(title, title.get_rect(center=(VIRTUAL_WIDTH // 2, 54)))

        session = self.context.session
        if session is not None:
            sub = (
                f"Detective: {session.player_name}   •   "
                f"Completed: {session.completed_count}/15   •   "
                f"Score: {session.total_score}"
            )
            sub_surf = self._small_font.render(sub, True, theme.TEXT_MUTED)
            surface.blit(sub_surf, sub_surf.get_rect(center=(VIRTUAL_WIDTH // 2, 88)))

        start_y = 112
        row_h = 98
        start_x = (VIRTUAL_WIDTH - (3 * 340 + 2 * 34)) // 2
        for ch in range(1, 6):
            ch_surf = self._ch_font.render(CHAPTER_TITLES[ch], True, theme.TEXT_PRIMARY)
            surface.blit(ch_surf, (start_x, start_y + (ch - 1) * row_h))

        for lid, btn, rect in self._level_buttons:
            btn.draw(surface)
            if session is not None and session.is_level_completed(lid):
                pygame.draw.rect(surface, theme.TEXT_EMERALD, rect, width=1, border_radius=6)

        self._back_btn.draw(surface)
        self._dash_btn.draw(surface)
