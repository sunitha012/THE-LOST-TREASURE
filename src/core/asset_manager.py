"""Asset loading, caching, and placeholder fallback manager.

Keeping all image and font loading here avoids reading files from disk
every frame and ensures missing artwork produces a clear labeled placeholder
instead of crashing the game.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pygame

from config.settings import (
    ASSETS_DIR,
    COLOR_BG_PANEL,
    COLOR_BORDER,
    COLOR_GOLD,
    COLOR_TEXT_MUTED,
)

logger = logging.getLogger("the_lost_treasure.assets")


class AssetManager:
    """Lazy-loads and caches image surfaces and Pygame fonts."""

    def __init__(self, assets_dir: Path | None = None) -> None:
        self._assets_dir: Path = assets_dir or ASSETS_DIR
        self._images: dict[tuple[str, tuple[int, int] | None], pygame.Surface] = {}
        self._fonts: dict[tuple[str, int, bool], pygame.font.Font] = {}

    def get_image(
        self,
        relative_path: str,
        size: tuple[int, int] | None = None,
        *,
        alpha: bool = True,
    ) -> pygame.Surface:
        """Load an image relative to `assets/` or return a labeled placeholder."""
        cache_key = (relative_path, size)
        if cache_key in self._images:
            return self._images[cache_key]

        full_path = self._assets_dir / relative_path
        surface: pygame.Surface
        if full_path.exists():
            try:
                loaded = pygame.image.load(str(full_path))
                if pygame.display.get_surface() is not None:
                    loaded = loaded.convert_alpha() if alpha else loaded.convert()
                if size is not None and loaded.get_size() != size:
                    loaded = pygame.transform.smoothscale(loaded, size)
                surface = loaded
                logger.debug("Loaded asset: %s", relative_path)
            except pygame.error as exc:
                logger.warning(
                    "Failed to load asset '%s': %s. Using placeholder.",
                    relative_path,
                    exc,
                )
                surface = self.create_placeholder_surface(
                    label=Path(relative_path).stem,
                    size=size or (256, 256),
                )
        else:
            logger.warning("Asset not found: '%s'. Using placeholder.", relative_path)
            surface = self.create_placeholder_surface(
                label=Path(relative_path).stem,
                size=size or (256, 256),
            )

        self._images[cache_key] = surface
        return surface

    def create_placeholder_surface(
        self,
        label: str,
        size: tuple[int, int] = (256, 256),
    ) -> pygame.Surface:
        """Build a clean, clearly marked placeholder surface for missing art."""
        width, height = max(32, size[0]), max(32, size[1])
        surface = pygame.Surface((width, height), pygame.SRCALPHA)
        surface.fill((*COLOR_BG_PANEL, 235))

        pygame.draw.rect(surface, COLOR_BORDER, (0, 0, width, height), width=2, border_radius=6)
        # Subtle diagonal hatching hint so placeholders are immediately recognizable.
        step = 32
        for x in range(-height, width, step):
            pygame.draw.line(surface, (42, 48, 64, 140), (x, 0), (x + height, height), 1)

        if pygame.font.get_init():
            tag_font = self.get_font("consolas", max(12, min(18, height // 14)))
            title_font = self.get_font("georgia", max(14, min(28, height // 10)), bold=True)

            tag_surf = tag_font.render("[PLACEHOLDER]", True, COLOR_GOLD)
            tag_rect = tag_surf.get_rect(center=(width // 2, height // 2 - 14))
            surface.blit(tag_surf, tag_rect)

            label_surf = title_font.render(label.replace("_", " ").title(), True, COLOR_TEXT_MUTED)
            label_rect = label_surf.get_rect(center=(width // 2, height // 2 + 16))
            surface.blit(label_surf, label_rect)

        return surface

    def get_font(self, name: str, size: int, *, bold: bool = False) -> pygame.font.Font:
        """Return a cached font, checking `assets/fonts/` before falling back to system fonts."""
        cache_key = (name.lower(), size, bold)
        if cache_key in self._fonts:
            return self._fonts[cache_key]

        font_path = self._assets_dir / "fonts" / name
        if font_path.exists():
            font = pygame.font.Font(str(font_path), size)
            font.set_bold(bold)
        else:
            font = pygame.font.SysFont(name, size, bold=bold)

        self._fonts[cache_key] = font
        return font

    def clear_image_cache(self, prefix: str | None = None) -> None:
        """Release cached images (all, or only keys starting with `prefix`)."""
        if prefix is None:
            self._images.clear()
            return
        to_remove = [key for key in self._images if key[0].startswith(prefix)]
        for key in to_remove:
            del self._images[key]
