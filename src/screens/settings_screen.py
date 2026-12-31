"""Settings screen for audio levels, mute toggle, and default question mode."""

from __future__ import annotations

import pygame

from config.settings import VIRTUAL_HEIGHT, VIRTUAL_SIZE, VIRTUAL_WIDTH, GameMode
from src.core.context import GameContext
from src.screens.base_screen import BaseScreen
from src.ui import theme
from src.ui.button import Button
from src.ui.slider import Slider
from src.ui.text_utils import draw_wrapped_text


class SettingsScreen(BaseScreen):
    """Overlay screen allowing players to adjust audio and default mode rules."""

    def __init__(self, context: GameContext) -> None:
        super().__init__(context)
        self._bg_surface: pygame.Surface = context.assets.get_image(
            "backgrounds/menu_bg.png",
            VIRTUAL_SIZE,
            alpha=False,
        )
        self._title_font = context.assets.get_font(theme.FONT_DISPLAY, 38, bold=True)
        self._heading_font = context.assets.get_font(theme.FONT_BODY, 19, bold=True)
        self._body_font = context.assets.get_font(theme.FONT_BODY, 16)
        self._btn_font = context.assets.get_font(theme.FONT_BODY, 18, bold=True)
        self._mono_font = context.assets.get_font(theme.FONT_MONO, 16)

        self._panel_rect = pygame.Rect((VIRTUAL_WIDTH - 760) // 2, 86, 760, 548)

        # Sliders
        slider_x = self._panel_rect.left + 250
        slider_w = 340
        self._music_slider = Slider(
            (slider_x, 206, slider_w, 24),
            value=context.audio.music_volume,
            on_change=self._on_music_change,
        )
        self._sfx_slider = Slider(
            (slider_x, 270, slider_w, 24),
            value=context.audio.sfx_volume,
            on_change=self._on_sfx_change,
        )

        # Buttons
        self._mute_btn = Button(
            (self._panel_rect.left + 48, 326, 220, 44),
            self._mute_label(),
            self._btn_font,
            on_click=self._on_toggle_mute,
        )
        self._learning_btn = Button(
            (self._panel_rect.left + 48, 434, 318, 48),
            "Learning Mode",
            self._btn_font,
            on_click=lambda: self._set_mode(GameMode.LEARNING),
            accent=(context.default_mode == GameMode.LEARNING),
        )
        self._challenge_btn = Button(
            (self._panel_rect.left + 394, 434, 318, 48),
            "Challenge Mode",
            self._btn_font,
            on_click=lambda: self._set_mode(GameMode.CHALLENGE),
            accent=(context.default_mode == GameMode.CHALLENGE),
        )
        self._back_btn = Button(
            ((VIRTUAL_WIDTH - 220) // 2, self._panel_rect.bottom - 72, 220, 46),
            "Back to Menu",
            self._btn_font,
            on_click=self._go_back,
        )

    def _mute_label(self) -> str:
        return "Audio: MUTED" if self.context.audio.muted else "Audio: ON"

    def _on_music_change(self, value: float) -> None:
        self.context.audio.music_volume = value

    def _on_sfx_change(self, value: float) -> None:
        self.context.audio.sfx_volume = value

    def _on_toggle_mute(self) -> None:
        self.context.audio.toggle_mute()
        self._mute_btn.label = self._mute_label()

    def _set_mode(self, mode: GameMode) -> None:
        self.context.default_mode = mode
        self._learning_btn.accent = mode == GameMode.LEARNING
        self._challenge_btn.accent = mode == GameMode.CHALLENGE

    def _go_back(self) -> None:
        if self.context.save_manager is not None:
            self.context.save_manager.save_audio_and_mode_settings(
                music_volume=self.context.audio.music_volume,
                sfx_volume=self.context.audio.sfx_volume,
                muted=self.context.audio.muted,
                default_mode=self.context.default_mode,
            )
        self.context.screens.pop(transition=True)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._go_back()
            return

        for widget in (
            self._music_slider,
            self._sfx_slider,
            self._mute_btn,
            self._learning_btn,
            self._challenge_btn,
            self._back_btn,
        ):
            widget.handle_event(event)

    def update(self, dt: float) -> None:
        # Settings has no animated elements yet.
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._bg_surface, (0, 0))
        veil = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        veil.fill((6, 8, 12, 185))
        surface.blit(veil, (0, 0))

        # Modal panel card.
        panel = pygame.Surface(self._panel_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel, theme.BG_PANEL_ALPHA, panel.get_rect(), border_radius=12)
        pygame.draw.rect(
            panel,
            theme.BORDER_GOLD_DIM,
            panel.get_rect(),
            width=2,
            border_radius=12,
        )
        surface.blit(panel, self._panel_rect.topleft)

        title = self._title_font.render("Settings", True, theme.TEXT_GOLD)
        surface.blit(title, title.get_rect(center=(VIRTUAL_WIDTH // 2, 134)))

        # Audio section
        left_x = self._panel_rect.left + 48
        music_lbl = self._heading_font.render("Music Volume", True, theme.TEXT_PRIMARY)
        surface.blit(music_lbl, (left_x, 202))
        self._music_slider.draw(surface)
        music_pct = self._mono_font.render(
            f"{int(round(self._music_slider.value * 100)):3d}%",
            True,
            theme.TEXT_GOLD,
        )
        surface.blit(music_pct, (self._music_slider.rect.right + 22, 206))

        sfx_lbl = self._heading_font.render("SFX Volume", True, theme.TEXT_PRIMARY)
        surface.blit(sfx_lbl, (left_x, 266))
        self._sfx_slider.draw(surface)
        sfx_pct = self._mono_font.render(
            f"{int(round(self._sfx_slider.value * 100)):3d}%",
            True,
            theme.TEXT_GOLD,
        )
        surface.blit(sfx_pct, (self._sfx_slider.rect.right + 22, 270))

        self._mute_btn.draw(surface)

        # Divider
        pygame.draw.line(
            surface,
            theme.BORDER_SUBTLE,
            (left_x, 392),
            (self._panel_rect.right - 48, 392),
            1,
        )

        # Mode selector
        mode_heading = self._heading_font.render("Default Question Mode", True, theme.TEXT_PRIMARY)
        surface.blit(mode_heading, (left_x, 404))
        self._learning_btn.draw(surface)
        self._challenge_btn.draw(surface)

        if self.context.default_mode == GameMode.LEARNING:
            desc = (
                "Learning Mode: No strict timer, unlimited hints, detailed explanations, "
                "and unlimited Skip & Learn (skipped questions logged for review)."
            )
            desc_color = theme.TEXT_EMERALD
        else:
            desc = (
                "Challenge Mode: 120s timer per question, max 2 hints/level, "
                "max 1 skip/level after 1 real attempt, and bonus speed scoring."
            )
            desc_color = theme.TEXT_AMBER

        draw_wrapped_text(
            surface,
            desc,
            self._body_font,
            desc_color,
            pygame.Rect(left_x, 496, self._panel_rect.width - 96, 62),
            line_spacing=4,
            align="center",
        )

        self._back_btn.draw(surface)
