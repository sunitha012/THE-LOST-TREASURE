"""Main Menu screen with atmospheric backdrop, dust particles, and menu actions."""

from __future__ import annotations

import math
import random

import pygame

from config.settings import (
    GAME_SUBTITLE,
    GAME_TITLE,
    VIRTUAL_HEIGHT,
    VIRTUAL_SIZE,
    VIRTUAL_WIDTH,
    GameMode,
)
from src.core.context import GameContext
from src.screens.base_screen import BaseScreen
from src.screens.settings_screen import SettingsScreen
from src.screens.story_intro_screen import StoryIntroScreen
from src.ui import theme
from src.ui.button import Button


class MainMenuScreen(BaseScreen):
    """Landing screen offering New Game, Continue, Dashboard, Settings, and Quit."""

    def __init__(self, context: GameContext) -> None:
        super().__init__(context)
        self._elapsed: float = 0.0
        self._bg_surface: pygame.Surface = context.assets.get_image(
            "backgrounds/menu_bg.png",
            VIRTUAL_SIZE,
            alpha=False,
        )

        # Fonts resolved & cached via AssetManager.
        self._title_font = context.assets.get_font(theme.FONT_DISPLAY, 62, bold=True)
        self._subtitle_font = context.assets.get_font(theme.FONT_DISPLAY, 24)
        self._btn_font = context.assets.get_font(theme.FONT_BODY, 21, bold=True)
        self._small_font = context.assets.get_font(theme.FONT_MONO, 14)

        # Subtle floating lantern dust particles for cinematic atmosphere.
        rng = random.Random(1998)
        self._particles: list[list[float]] = [
            [
                rng.uniform(0, VIRTUAL_WIDTH),
                rng.uniform(0, VIRTUAL_HEIGHT),
                rng.uniform(8.0, 22.0),   # upward drift speed
                rng.uniform(1.0, 2.8),    # radius
                rng.uniform(0.0, math.tau),  # sway phase
            ]
            for _ in range(34)
        ]

        self._buttons: list[Button] = self._build_buttons()

    def _build_buttons(self) -> list[Button]:
        btn_w = 320
        btn_h = 50
        gap = 14
        x = (VIRTUAL_WIDTH - btn_w) // 2
        start_y = 330

        def on_new_game() -> None:
            self.context.audio.play_sfx("audio/sfx/click.wav")
            if self.context.save_manager is not None:
                from src.screens.save_load_screen import SaveLoadScreen

                self.context.screens.push(
                    SaveLoadScreen(self.context, in_game=False),
                    transition=True,
                )
            else:
                self.context.screens.replace(StoryIntroScreen(self.context), transition=True)

        def on_continue() -> None:
            self.context.audio.play_sfx("audio/sfx/click.wav")
            if self.context.save_manager is None or self.context.loader is None:
                return
            state = self.context.save_manager.load_latest()
            if state is None:
                self.context.show_toast("No saved game found yet — click New Game to start.")
                return
            from src.screens.room_screen import RoomScreen
            from src.services.game_session import GameSession

            self.context.session = GameSession(
                self.context.save_manager,
                self.context.loader,
                state,
            )
            self.context.screens.replace(
                RoomScreen(self.context, self.context.session.current_level_id),
                transition=True,
            )

        def on_dashboard() -> None:
            self.context.audio.play_sfx("audio/sfx/click.wav")
            if (
                self.context.session is None
                and self.context.save_manager is not None
                and self.context.loader is not None
            ):
                state = self.context.save_manager.load_latest()
                if state is not None:
                    from src.services.game_session import GameSession

                    self.context.session = GameSession(
                        self.context.save_manager,
                        self.context.loader,
                        state,
                    )
            from src.screens.dashboard_screen import DashboardScreen

            self.context.screens.push(DashboardScreen(self.context), transition=True)

        def on_settings() -> None:
            self.context.audio.play_sfx("audio/sfx/click.wav")
            self.context.screens.push(SettingsScreen(self.context), transition=True)

        def on_quit() -> None:
            self.context.quit_callback()

        has_save = (
            self.context.save_manager.has_any_save()
            if self.context.save_manager is not None
            else self.context.has_saved_game
        )
        self.context.has_saved_game = has_save

        return [
            Button(
                (x, start_y, btn_w, btn_h),
                "New Game",
                self._btn_font,
                on_click=on_new_game,
                accent=True,
            ),
            Button(
                (x, start_y + (btn_h + gap), btn_w, btn_h),
                "Continue Game",
                self._btn_font,
                on_click=on_continue,
                enabled=has_save,
                badge="NO SAVE" if not has_save else "RESUME",
                badge_font=self._small_font,
            ),
            Button(
                (x, start_y + 2 * (btn_h + gap), btn_w, btn_h),
                "Player Dashboard",
                self._btn_font,
                on_click=on_dashboard,
                enabled=True,
            ),
            Button(
                (x, start_y + 3 * (btn_h + gap), btn_w, btn_h),
                "Settings",
                self._btn_font,
                on_click=on_settings,
            ),
            Button(
                (x, start_y + 4 * (btn_h + gap), btn_w, btn_h),
                "Quit",
                self._btn_font,
                on_click=on_quit,
            ),
        ]

    def on_enter(self) -> None:
        self.context.audio.play_music("audio/music/mystery_ambient.wav")
        self._buttons = self._build_buttons()

    def handle_event(self, event: pygame.event.Event) -> None:
        for button in self._buttons:
            if button.handle_event(event):
                return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
            self.context.screens.replace(StoryIntroScreen(self.context), transition=True)

    def update(self, dt: float) -> None:
        self._elapsed += dt
        for p in self._particles:
            p[1] -= p[2] * dt
            p[0] += math.sin(self._elapsed * 0.8 + p[4]) * 8.0 * dt
            if p[1] < -10:
                p[1] = VIRTUAL_HEIGHT + 10

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._bg_surface, (0, 0))
        self._draw_particles(surface)
        self._draw_outer_frame(surface)
        self._draw_header(surface)
        self._draw_mode_chip(surface)

        for button in self._buttons:
            button.draw(surface)

        footer = "15 Levels  •  5 Chapters  •  3 Endings  •  Press ESC to exit"
        footer_surf = self._small_font.render(footer, True, theme.TEXT_MUTED)
        surface.blit(footer_surf, footer_surf.get_rect(center=(VIRTUAL_WIDTH // 2, 676)))

    def _draw_particles(self, surface: pygame.Surface) -> None:
        for x, y, _, radius, phase in self._particles:
            alpha = int(45 + 35 * (0.5 + 0.5 * math.sin(self._elapsed * 1.4 + phase)))
            glow_size = int(radius * 4) + 4
            glow = pygame.Surface((glow_size, glow_size), pygame.SRCALPHA)
            pygame.draw.circle(
                glow,
                (*theme.BORDER_GOLD, alpha),
                (glow_size // 2, glow_size // 2),
                max(1, int(radius)),
            )
            surface.blit(glow, (int(x) - glow_size // 2, int(y) - glow_size // 2))

    def _draw_outer_frame(self, surface: pygame.Surface) -> None:
        rect = pygame.Rect(34, 34, VIRTUAL_WIDTH - 68, VIRTUAL_HEIGHT - 68)
        pygame.draw.rect(surface, (72, 78, 96), rect, width=1, border_radius=8)

    def _draw_header(self, surface: pygame.Surface) -> None:
        cx = VIRTUAL_WIDTH // 2
        eyebrow = self._small_font.render(
            "BLACKWOOD ARCHIVE  •  CASE FILE 1998",
            True,
            theme.TEXT_MUTED,
        )
        surface.blit(eyebrow, eyebrow.get_rect(center=(cx, 126)))

        # Title with soft dark drop shadow.
        shadow = self._title_font.render(GAME_TITLE, True, (6, 8, 12))
        surface.blit(shadow, shadow.get_rect(center=(cx + 3, 185 + 3)))
        title = self._title_font.render(GAME_TITLE, True, theme.TEXT_GOLD)
        surface.blit(title, title.get_rect(center=(cx, 185)))

        # Ornamental gold rule with center diamond.
        line_y = 236
        pygame.draw.line(surface, theme.BORDER_GOLD_DIM, (cx - 170, line_y), (cx - 18, line_y), 1)
        pygame.draw.line(surface, theme.BORDER_GOLD_DIM, (cx + 18, line_y), (cx + 170, line_y), 1)
        diamond = [(cx, line_y - 6), (cx + 6, line_y), (cx, line_y + 6), (cx - 6, line_y)]
        pygame.draw.polygon(surface, theme.BORDER_GOLD, diamond)

        subtitle = self._subtitle_font.render(GAME_SUBTITLE, True, theme.TEXT_PRIMARY)
        surface.blit(subtitle, subtitle.get_rect(center=(cx, 272)))

    def _draw_mode_chip(self, surface: pygame.Surface) -> None:
        is_learning = self.context.default_mode == GameMode.LEARNING
        label = f"MODE: {'LEARNING' if is_learning else 'CHALLENGE'}"
        color = theme.TEXT_EMERALD if is_learning else theme.TEXT_AMBER
        chip_rect = pygame.Rect(VIRTUAL_WIDTH - 240, 52, 184, 34)
        pygame.draw.rect(surface, (20, 24, 34), chip_rect, border_radius=17)
        pygame.draw.rect(surface, color, chip_rect, width=1, border_radius=17)
        txt = self._small_font.render(label, True, color)
        surface.blit(txt, txt.get_rect(center=chip_rect.center))
