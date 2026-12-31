"""Story Introduction screen presenting the 1998 mystery and 2026 letter."""

from __future__ import annotations

import pygame

from config.settings import VIRTUAL_HEIGHT, VIRTUAL_SIZE, VIRTUAL_WIDTH
from src.core.context import GameContext
from src.screens.base_screen import BaseScreen
from src.ui import theme
from src.ui.button import Button
from src.ui.text_utils import draw_wrapped_text

STORY_BEATS: list[tuple[str, str]] = [
    (
        "1998  —  BLACKWOOD MANOR",
        "In the autumn of 1998, renowned explorer Alexander Blackwood vanished "
        "without a trace while searching for a legendary reliquary known as "
        "'The Heart of the Kingdom.' The official report called it an accident at sea.",
    ),
    (
        "WHAT HE LEFT BEHIND",
        "Inside his sealed study lay four fragments of an unfinished trail:\n"
        "an old treasure map, a mysterious diary, a locked wooden box, "
        "and a letter naming three people he trusted — Richard, Eleanor, and Victor.",
    ),
    (
        "2026  —  THE ANONYMOUS LETTER",
        "Twenty-eight years later, a wax-sealed envelope arrives at your door. "
        "Inside is a single line written in trembling ink:\n\n"
        "\"The treasure is not lost. Someone is hiding the truth. "
        "Find the truth before they find you.\"",
    ),
    (
        "YOUR INVESTIGATION BEGINS",
        "Search 15 rooms across 5 chapters, question all three suspects, "
        "and solve clue, aptitude, math, SQL, English, and Python locks "
        "to uncover Alexander Blackwood's final secret.",
    ),
]


class StoryIntroScreen(BaseScreen):
    """Multi-beat narrative intro with typewriter reveal and skip/continue buttons."""

    CHARS_PER_SEC: float = 58.0

    def __init__(self, context: GameContext) -> None:
        super().__init__(context)
        self._bg_surface: pygame.Surface = context.assets.get_image(
            "backgrounds/intro_bg.png",
            VIRTUAL_SIZE,
            alpha=False,
        )
        self._chapter_font = context.assets.get_font(theme.FONT_MONO, 16)
        self._body_font = context.assets.get_font(theme.FONT_DISPLAY, 24)
        self._btn_font = context.assets.get_font(theme.FONT_BODY, 18, bold=True)
        self._small_font = context.assets.get_font(theme.FONT_MONO, 14)

        self._beat_index: int = 0
        self._chars_visible: float = 0.0

        self._next_btn = Button(
            (VIRTUAL_WIDTH - 280, VIRTUAL_HEIGHT - 104, 210, 46),
            "Continue",
            self._btn_font,
            on_click=self._advance,
            accent=True,
        )
        self._menu_btn = Button(
            (70, VIRTUAL_HEIGHT - 104, 210, 46),
            "Back to Menu",
            self._btn_font,
            on_click=self._return_to_menu,
        )

    def _current_text(self) -> str:
        return STORY_BEATS[self._beat_index][1]

    def _is_fully_revealed(self) -> bool:
        return int(self._chars_visible) >= len(self._current_text())

    def _advance(self) -> None:
        if not self._is_fully_revealed():
            self._chars_visible = float(len(self._current_text()))
            return
        if self._beat_index < len(STORY_BEATS) - 1:
            self._beat_index += 1
            self._chars_visible = 0.0
            if self._beat_index == len(STORY_BEATS) - 1:
                self._next_btn.label = "Begin Investigation"
        else:
            self._start_level_one()

    def _start_level_one(self) -> None:
        if self.context.save_manager is None or self.context.loader is None:
            self._return_to_menu()
            return
        if self.context.session is None:
            from src.services.game_session import GameSession

            state = self.context.save_manager.create_new_game(
                "Detective",
                self.context.default_mode,
                slot_number=1,
            )
            self.context.session = GameSession(
                self.context.save_manager,
                self.context.loader,
                state,
            )
            self.context.has_saved_game = True
        from src.screens.room_screen import RoomScreen

        self.context.screens.replace(RoomScreen(self.context, 1), transition=True)

    def _return_to_menu(self) -> None:
        # Local import avoids circular module dependency with MainMenuScreen.
        from src.screens.main_menu_screen import MainMenuScreen

        self.context.screens.replace(MainMenuScreen(self.context), transition=True)

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._menu_btn.handle_event(event) or self._next_btn.handle_event(event):
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._return_to_menu()
            elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                self._advance()

    def update(self, dt: float) -> None:
        text_len = len(self._current_text())
        if self._chars_visible < text_len:
            self._chars_visible = min(
                float(text_len),
                self._chars_visible + self.CHARS_PER_SEC * dt,
            )

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._bg_surface, (0, 0))

        # Parchment-tinted dark reading panel.
        card_rect = pygame.Rect(140, 128, VIRTUAL_WIDTH - 280, 420)
        card = pygame.Surface(card_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(card, (16, 18, 26, 224), card.get_rect(), border_radius=12)
        pygame.draw.rect(card, theme.BORDER_GOLD_DIM, card.get_rect(), width=2, border_radius=12)
        surface.blit(card, card_rect.topleft)

        heading, full_text = STORY_BEATS[self._beat_index]
        head_surf = self._chapter_font.render(heading, True, theme.TEXT_GOLD)
        surface.blit(head_surf, head_surf.get_rect(center=(VIRTUAL_WIDTH // 2, card_rect.top + 56)))

        pygame.draw.line(
            surface,
            theme.BORDER_SUBTLE,
            (card_rect.left + 80, card_rect.top + 88),
            (card_rect.right - 80, card_rect.top + 88),
            1,
        )

        visible_text = full_text[: int(self._chars_visible)]
        draw_wrapped_text(
            surface,
            visible_text,
            self._body_font,
            theme.TEXT_PRIMARY,
            pygame.Rect(card_rect.left + 72, card_rect.top + 124, card_rect.width - 144, 240),
            line_spacing=10,
            align="center",
        )

        # Progress pips
        pip_y = card_rect.bottom - 36
        total = len(STORY_BEATS)
        start_x = VIRTUAL_WIDTH // 2 - ((total - 1) * 26) // 2
        for idx in range(total):
            color = theme.BORDER_GOLD if idx == self._beat_index else theme.BORDER_SUBTLE
            radius = 6 if idx == self._beat_index else 4
            pygame.draw.circle(surface, color, (start_x + idx * 26, pip_y), radius)

        hint = self._small_font.render(
            "Press SPACE / ENTER or click Continue  •  ESC for Menu",
            True,
            theme.TEXT_MUTED,
        )
        surface.blit(hint, hint.get_rect(center=(VIRTUAL_WIDTH // 2, VIRTUAL_HEIGHT - 80)))

        self._menu_btn.draw(surface)
        self._next_btn.draw(surface)
