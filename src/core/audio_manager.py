"""Audio playback manager for background music and sound effects.

Degrades gracefully to silent mode if the system has no audio device or if
audio files have not been added yet.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pygame

from config.settings import ASSETS_DIR

logger = logging.getLogger("the_lost_treasure.audio")


class AudioManager:
    """Controls music and SFX volumes, muting, and safe audio playback."""

    def __init__(
        self,
        assets_dir: Path | None = None,
        *,
        music_volume: float = 0.55,
        sfx_volume: float = 0.75,
        enabled: bool = True,
    ) -> None:
        self._assets_dir: Path = assets_dir or ASSETS_DIR
        self._music_volume: float = self._clamp(music_volume)
        self._sfx_volume: float = self._clamp(sfx_volume)
        self._muted: bool = False
        self._sfx_cache: dict[str, pygame.mixer.Sound] = {}
        self._mixer_ready: bool = False

        if enabled:
            self._init_mixer()

    def _init_mixer(self) -> None:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            self._mixer_ready = True
            self._apply_music_volume()
            logger.info("AudioManager initialized.")
        except pygame.error as exc:
            self._mixer_ready = False
            logger.warning("Audio device unavailable; running silently (%s).", exc)

    @staticmethod
    def _clamp(value: float) -> float:
        return max(0.0, min(1.0, float(value)))

    @property
    def music_volume(self) -> float:
        return self._music_volume

    @music_volume.setter
    def music_volume(self, value: float) -> None:
        self._music_volume = self._clamp(value)
        self._apply_music_volume()

    @property
    def sfx_volume(self) -> float:
        return self._sfx_volume

    @sfx_volume.setter
    def sfx_volume(self, value: float) -> None:
        self._sfx_volume = self._clamp(value)
        for sound in self._sfx_cache.values():
            sound.set_volume(0.0 if self._muted else self._sfx_volume)

    @property
    def muted(self) -> bool:
        return self._muted

    @muted.setter
    def muted(self, value: bool) -> None:
        self._muted = bool(value)
        self._apply_music_volume()
        for sound in self._sfx_cache.values():
            sound.set_volume(0.0 if self._muted else self._sfx_volume)

    def toggle_mute(self) -> bool:
        """Flip mute state and return the new state."""
        self.muted = not self._muted
        return self._muted

    def _apply_music_volume(self) -> None:
        if self._mixer_ready:
            pygame.mixer.music.set_volume(0.0 if self._muted else self._music_volume)

    def play_music(self, relative_path: str, *, loop: bool = True, fade_ms: int = 800) -> bool:
        """Start looping background music if the file exists and mixer is ready."""
        if not self._mixer_ready:
            return False
        full_path = self._assets_dir / relative_path
        if not full_path.exists():
            logger.debug("Music file not present yet: %s", relative_path)
            return False
        try:
            pygame.mixer.music.load(str(full_path))
            self._apply_music_volume()
            pygame.mixer.music.play(loops=-1 if loop else 0, fade_ms=fade_ms)
            return True
        except pygame.error as exc:
            logger.warning("Could not play music '%s': %s", relative_path, exc)
            return False

    def stop_music(self, *, fade_ms: int = 400) -> None:
        if self._mixer_ready:
            pygame.mixer.music.fadeout(fade_ms)

    def play_sfx(self, relative_path: str) -> bool:
        """Play a short sound effect (cached after first load)."""
        if not self._mixer_ready or self._muted:
            return False
        sound = self._sfx_cache.get(relative_path)
        if sound is None:
            full_path = self._assets_dir / relative_path
            if not full_path.exists():
                return False
            try:
                sound = pygame.mixer.Sound(str(full_path))
                self._sfx_cache[relative_path] = sound
            except pygame.error as exc:
                logger.warning("Could not load SFX '%s': %s", relative_path, exc)
                return False

        sound.set_volume(self._sfx_volume)
        sound.play()
        return True
