"""Unit tests for Phase 2 core engine services and UI widgets."""

from __future__ import annotations

from pathlib import Path

import pygame
import pytest

from src.core.asset_manager import AssetManager
from src.core.audio_manager import AudioManager
from src.core.context import GameContext, compute_letterbox_transform, window_to_virtual
from src.core.screen_manager import ScreenManager
from src.screens.base_screen import BaseScreen
from src.ui.button import Button
from src.ui.slider import Slider
from src.ui.text_utils import wrap_text


@pytest.fixture(scope="module", autouse=True)
def init_pygame_headless() -> None:
    """Initialize Pygame font module without opening a real window."""
    pygame.font.init()


class _DummyScreen(BaseScreen):
    def __init__(self, context: GameContext, name: str) -> None:
        super().__init__(context)
        self.name = name
        self.entered = 0
        self.exited = 0
        self.updates = 0
        self.events_seen: list[pygame.event.Event] = []

    def on_enter(self) -> None:
        self.entered += 1

    def on_exit(self) -> None:
        self.exited += 1

    def handle_event(self, event: pygame.event.Event) -> None:
        self.events_seen.append(event)

    def update(self, dt: float) -> None:
        self.updates += 1

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill((10, 10, 10))


def _make_context(tmp_path: Path) -> GameContext:
    return GameContext(
        assets=AssetManager(tmp_path),
        audio=AudioManager(tmp_path, enabled=False),
        screens=ScreenManager(fade_duration=0.1),
        quit_callback=lambda: None,
    )


def test_letterbox_and_mouse_mapping() -> None:
    # Exact 16:9 match -> scale 1.0, zero offsets.
    scale, ox, oy, sw, sh = compute_letterbox_transform((1280, 720))
    assert scale == pytest.approx(1.0)
    assert (ox, oy, sw, sh) == (0, 0, 1280, 720)
    assert window_to_virtual((640, 360), (1280, 720)) == (640, 360)

    # Ultrawide window -> horizontal pillarbox bars.
    scale, ox, oy, sw, sh = compute_letterbox_transform((1920, 720))
    assert ox == 320 and oy == 0
    assert window_to_virtual((320, 0), (1920, 720)) == (0, 0)
    assert window_to_virtual((960, 360), (1920, 720)) == (640, 360)
    # Click inside left black bar clamps safely to 0.
    assert window_to_virtual((10, 360), (1920, 720))[0] == 0


def test_asset_manager_placeholder_and_cache(tmp_path: Path) -> None:
    manager = AssetManager(assets_dir=tmp_path)
    first = manager.get_image("backgrounds/missing_room.png", (320, 180))
    second = manager.get_image("backgrounds/missing_room.png", (320, 180))
    assert first.get_size() == (320, 180)
    assert first is second  # Returned from cache

    manager.clear_image_cache("backgrounds/")
    third = manager.get_image("backgrounds/missing_room.png", (320, 180))
    assert third is not first


def test_audio_manager_clamping_and_mute(tmp_path: Path) -> None:
    audio = AudioManager(assets_dir=tmp_path, enabled=False)
    audio.music_volume = 1.8
    audio.sfx_volume = -0.4
    assert audio.music_volume == 1.0
    assert audio.sfx_volume == 0.0
    assert audio.muted is False
    assert audio.toggle_mute() is True
    assert audio.muted is True


def test_screen_manager_stack_and_fade(tmp_path: Path) -> None:
    ctx = _make_context(tmp_path)
    sm = ctx.screens
    s1 = _DummyScreen(ctx, "one")
    s2 = _DummyScreen(ctx, "two")

    sm.set_initial(s1)
    assert sm.current is s1
    assert s1.entered == 1
    assert sm.is_transitioning

    # Complete initial fade-in.
    sm.update(0.2)
    assert not sm.is_transitioning

    # Push overlay without transition.
    sm.push(s2, transition=False)
    assert sm.current is s2
    assert sm.stack_depth == 2

    # Pop with fade transition.
    sm.pop(transition=True)
    assert sm.is_transitioning
    sm.update(0.15)  # Finish fade-out -> pop happens
    assert sm.current is s1
    assert s2.exited == 1
    sm.update(0.15)  # Finish fade-in
    assert not sm.is_transitioning


def test_wrap_text_respects_width_and_newlines() -> None:
    font = pygame.font.SysFont("consolas", 18)
    lines = wrap_text("One two three four five six seven eight\nSecond line", font, 180)
    assert len(lines) >= 3
    assert lines[-1] == "Second line"
    for line in lines:
        assert font.size(line)[0] <= 180 or " " not in line


def test_button_hover_click_and_disabled() -> None:
    font = pygame.font.SysFont("segoeui", 18)
    clicks = 0

    def handle_click() -> None:
        nonlocal clicks
        clicks += 1

    btn = Button((100, 100, 200, 50), "Play", font, on_click=handle_click)
    btn.handle_event(pygame.event.Event(pygame.MOUSEMOTION, {"pos": (150, 125)}))
    assert btn.hovered is True

    # Press & release inside triggers click once.
    btn.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": (150, 125), "button": 1}))
    btn.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, {"pos": (150, 125), "button": 1}))
    assert clicks == 1

    # Disabled button ignores clicks.
    btn.enabled = False
    btn.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": (150, 125), "button": 1}))
    btn.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, {"pos": (150, 125), "button": 1}))
    assert clicks == 1


def test_slider_drag_updates_normalized_value() -> None:
    seen: list[float] = []
    slider = Slider((100, 50, 200, 20), value=0.2, on_change=seen.append)

    slider.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": (200, 60), "button": 1}))
    assert slider.value == pytest.approx(0.5)

    slider.handle_event(pygame.event.Event(pygame.MOUSEMOTION, {"pos": (350, 60)}))
    assert slider.value == pytest.approx(1.0)

    slider.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, {"pos": (350, 60), "button": 1}))
    assert len(seen) == 2
