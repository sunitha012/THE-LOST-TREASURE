"""Main Game class owning the Pygame window, clock, services, and main loop."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pygame

from config.settings import (
    DATA_DIR,
    DB_PATH,
    GAME_SUBTITLE,
    GAME_TITLE,
    MAX_DELTA_TIME,
    TARGET_FPS,
    VIRTUAL_HEIGHT,
    VIRTUAL_SIZE,
    VIRTUAL_WIDTH,
)
from src.core.asset_manager import AssetManager
from src.core.audio_manager import AudioManager
from src.core.context import GameContext, compute_letterbox_transform, window_to_virtual
from src.core.screen_manager import ScreenManager
from src.data_access.database import Database
from src.data_access.level_loader import LevelLoader
from src.data_access.save_manager import SaveManager
from src.screens.main_menu_screen import MainMenuScreen
from src.services.question_engine import QuestionEngine
from src.ui import theme

logger = logging.getLogger("the_lost_treasure.game")

_MOUSE_EVENTS = (
    pygame.MOUSEMOTION,
    pygame.MOUSEBUTTONDOWN,
    pygame.MOUSEBUTTONUP,
)


class Game:
    """Encapsulates the Pygame lifecycle, dependency wiring, and fixed-rate loop."""

    def __init__(
        self,
        width: int = VIRTUAL_WIDTH,
        height: int = VIRTUAL_HEIGHT,
        *,
        enable_audio: bool = True,
        db_path: Path | str | None = None,
    ) -> None:
        self._window_size: tuple[int, int] = (width, height)
        self._running: bool = False

        pygame.init()
        pygame.display.set_caption(f"{GAME_TITLE} — {GAME_SUBTITLE}")

        self._window: pygame.Surface = pygame.display.set_mode(
            self._window_size,
            pygame.RESIZABLE,
        )
        # Draw everything onto a 1280x720 virtual canvas, then scale cleanly to fit.
        self._canvas: pygame.Surface = pygame.Surface(VIRTUAL_SIZE)
        self._clock: pygame.time.Clock = pygame.time.Clock()

        # Core persistence & content services
        self.db = Database(db_path or DB_PATH)
        self.save_manager = SaveManager(self.db)
        if self.save_manager.questions.count() == 0:
            q_file = DATA_DIR / "questions" / "questions_bank.json"
            if q_file.exists():
                self.save_manager.questions.upsert_many(
                    json.loads(q_file.read_text(encoding="utf-8"))
                )
        self.loader = LevelLoader()
        self.question_engine = QuestionEngine()
        persisted = self.save_manager.load_audio_and_mode_settings()

        # Core engine services wired into a single shared context.
        self.assets = AssetManager()
        self.audio = AudioManager(
            enabled=enable_audio,
            music_volume=persisted["music_volume"],
            sfx_volume=persisted["sfx_volume"],
        )
        self.audio.muted = persisted["muted"]
        self.screens = ScreenManager(fade_duration=0.22)
        self.context = GameContext(
            assets=self.assets,
            audio=self.audio,
            screens=self.screens,
            quit_callback=self.request_quit,
            default_mode=persisted["default_mode"],
            has_saved_game=self.save_manager.has_any_save(),
            save_manager=self.save_manager,
            loader=self.loader,
            question_engine=self.question_engine,
        )
        self._toast_font = self.assets.get_font(theme.FONT_BODY, 16, bold=True)
        self.screens.set_initial(MainMenuScreen(self.context))

        logger.info("Game initialized (%dx%d virtual canvas).", VIRTUAL_WIDTH, VIRTUAL_HEIGHT)

    def request_quit(self) -> None:
        """Signal the main loop to exit gracefully at the end of this frame."""
        self._running = False

    def run(self) -> None:
        """Start the main event -> update -> render loop."""
        self._running = True
        logger.info("Entering main game loop.")
        try:
            while self._running:
                raw_dt = self._clock.tick(TARGET_FPS) / 1000.0
                dt = min(raw_dt, MAX_DELTA_TIME)

                self._handle_events()
                self._update(dt)
                self._render()
        finally:
            self.shutdown()

    def _translate_event(self, event: pygame.event.Event) -> pygame.event.Event:
        """Remap mouse positions from window pixels into 1280x720 canvas space."""
        if event.type in _MOUSE_EVENTS and hasattr(event, "pos"):
            mapped_pos = window_to_virtual(event.pos, self._window.get_size(), VIRTUAL_SIZE)
            attrs = event.dict.copy()
            attrs["pos"] = mapped_pos
            return pygame.event.Event(event.type, attrs)
        return event

    def _handle_events(self) -> None:
        """Process window events and forward translated input to the active screen."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._running = False
            elif event.type == pygame.VIDEORESIZE:
                self._window_size = (max(640, event.w), max(360, event.h))
                self._window = pygame.display.set_mode(self._window_size, pygame.RESIZABLE)
            elif (
                event.type == pygame.KEYDOWN
                and event.key == pygame.K_ESCAPE
                and self.screens.stack_depth <= 1
                and isinstance(self.screens.current, MainMenuScreen)
            ):
                self._running = False
            else:
                self.screens.handle_event(self._translate_event(event))

    def _update(self, dt: float) -> None:
        """Update active screen transitions, animations, and toast notifications."""
        self.context.update_toast(dt)
        self.screens.update(dt)

    def _render(self) -> None:
        """Render active screen onto the virtual canvas and scale into the window."""
        self.screens.draw(self._canvas)
        self._draw_toast(self._canvas)
        self._blit_scaled_canvas()
        pygame.display.flip()

    def _draw_toast(self, surface: pygame.Surface) -> None:
        """Render a brief notification pill if `context.status_toast` is non-empty."""
        message = self.context.status_toast
        if not message:
            return
        text_surf = self._toast_font.render(message, True, theme.TEXT_GOLD)
        pill_rect = text_surf.get_rect(center=(VIRTUAL_WIDTH // 2, VIRTUAL_HEIGHT - 44)).inflate(
            36, 18
        )
        pill = pygame.Surface(pill_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(pill, (16, 20, 28, 238), pill.get_rect(), border_radius=20)
        pygame.draw.rect(pill, theme.BORDER_GOLD_DIM, pill.get_rect(), width=1, border_radius=20)
        surface.blit(pill, pill_rect.topleft)
        surface.blit(text_surf, text_surf.get_rect(center=pill_rect.center))

    def _blit_scaled_canvas(self) -> None:
        """Scale the 16:9 virtual canvas cleanly into the window with letterboxing."""
        _, offset_x, offset_y, scaled_w, scaled_h = compute_letterbox_transform(
            self._window.get_size(),
            VIRTUAL_SIZE,
        )
        scaled_surface = pygame.transform.smoothscale(self._canvas, (scaled_w, scaled_h))
        self._window.fill((0, 0, 0))
        self._window.blit(scaled_surface, (offset_x, offset_y))

    def shutdown(self) -> None:
        """Cleanly release Pygame and database resources."""
        logger.info("Shutting down game cleanly.")
        self.audio.stop_music(fade_ms=0)
        self.db.close()
        pygame.quit()
