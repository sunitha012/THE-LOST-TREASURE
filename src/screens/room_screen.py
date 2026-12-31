"""Point-and-click Room Exploration screen for all 15 mystery levels."""

from __future__ import annotations

import math

import pygame

from config.settings import VIRTUAL_HEIGHT, VIRTUAL_SIZE, VIRTUAL_WIDTH
from src.core.context import GameContext
from src.models.clue import Clue, InventoryItem
from src.models.level import Hotspot, LevelData
from src.screens.base_screen import BaseScreen
from src.ui import theme
from src.ui.hud import TopHUD
from src.ui.modal import ModalDialog


class RoomScreen(BaseScreen):
    """Interactive room scene with hoverable clues, items, suspects, and mystery box."""

    def __init__(self, context: GameContext, level_id: int) -> None:
        super().__init__(context)
        assert context.loader is not None and context.session is not None
        self.level_id: int = level_id
        self.level: LevelData = context.loader.load_level(level_id)
        self.session = context.session
        self.session.current_level_id = level_id

        self._bg: pygame.Surface = context.assets.get_image(
            self.level.background_key,
            VIRTUAL_SIZE,
            alpha=False,
        )
        self._title_font = context.assets.get_font(theme.FONT_DISPLAY, 24, bold=True)
        self._modal_title_font = context.assets.get_font(theme.FONT_DISPLAY, 26, bold=True)
        self._body_font = context.assets.get_font(theme.FONT_BODY, 17)
        self._small_font = context.assets.get_font(theme.FONT_BODY, 15, bold=True)
        self._mono_font = context.assets.get_font(theme.FONT_MONO, 13)

        self._hud = TopHUD(
            self._title_font,
            self._small_font,
            on_journal=self._open_journal,
            on_map=self._open_map,
            on_save=self._open_save_load,
            on_menu=self._open_main_menu,
        )

        self._hovered_id: str | None = None
        self._modal: ModalDialog | None = None
        self._elapsed: float = 0.0
        self._sprite_cache: dict[str, pygame.Surface] = {}

        for spot in self.level.hotspots:
            if spot.sprite_key:
                _, _, rw, rh = spot.rect
                self._sprite_cache[spot.hotspot_id] = context.assets.get_image(
                    f"{spot.sprite_key}.png",
                    (rw, rh),
                    alpha=True,
                )

    def on_enter(self) -> None:
        self.context.audio.play_music("audio/music/mystery_ambient.wav")
        # Show brief room intro modal on first visit to a freshly unlocked room.
        if self.session.level_status.get(self.level_id) == "unlocked":
            self._modal = ModalDialog(
                f"Lv {self.level.level_id}: {self.level.title}",
                self.level.intro_text,
                self._modal_title_font,
                self._body_font,
                self._small_font,
                primary_label="Investigate",
                on_primary=self._close_modal,
                width=700,
                height=290,
            )

    def _close_modal(self) -> None:
        self._modal = None

    def _open_journal(self) -> None:
        from src.screens.inventory_journal_screen import InventoryJournalScreen

        self.context.audio.play_sfx("audio/sfx/click.wav")
        self.context.screens.push(InventoryJournalScreen(self.context), transition=False)

    def _open_map(self) -> None:
        from src.screens.chapter_map_screen import ChapterMapScreen

        self.context.audio.play_sfx("audio/sfx/click.wav")
        self.context.screens.push(ChapterMapScreen(self.context), transition=True)

    def _open_save_load(self) -> None:
        from src.screens.save_load_screen import SaveLoadScreen

        self.context.audio.play_sfx("audio/sfx/click.wav")
        self.context.screens.push(SaveLoadScreen(self.context, in_game=True), transition=False)

    def _open_main_menu(self) -> None:
        from src.screens.main_menu_screen import MainMenuScreen

        self.context.audio.play_sfx("audio/sfx/click.wav")
        self.session.save()
        self.context.has_saved_game = True
        self.context.screens.replace(MainMenuScreen(self.context), transition=True)

    def _open_puzzle_box(self) -> None:
        from src.screens.puzzle_screen import PuzzleScreen

        self.context.audio.play_sfx("audio/sfx/click.wav")
        self.context.screens.replace(PuzzleScreen(self.context, self.level_id), transition=True)

    def _open_suspect(self, suspect_id: str) -> None:
        from src.screens.dialogue_screen import DialogueScreen

        self.context.audio.play_sfx("audio/sfx/click.wav")
        self.context.screens.push(
            DialogueScreen(self.context, suspect_id, self.level_id),
            transition=True,
        )

    def _on_hotspot_click(self, spot: Hotspot) -> None:
        if spot.kind == "box":
            self._open_puzzle_box()
            return

        if spot.kind == "suspect" and spot.suspect_id:
            self._open_suspect(spot.suspect_id)
            return

        if spot.decision_key and spot.decision_value:
            self.session.set_decision(spot.decision_key, spot.decision_value, self.level_id)
            self.context.audio.play_sfx("audio/sfx/clue.wav")
            self._modal = ModalDialog(
                spot.label,
                f"{spot.inspect_text}\n\n[Decision recorded in your case file.]",
                self._modal_title_font,
                self._body_font,
                self._small_font,
                accent_color=theme.TEXT_AMBER,
                primary_label="Continue",
                on_primary=self._close_modal,
            )
            return

        if spot.kind == "clue" and spot.clue_id:
            is_new = self.session.add_clue(
                Clue(
                    clue_id=spot.clue_id,
                    level_id=self.level_id,
                    title=spot.clue_title or spot.label,
                    description=spot.clue_description or spot.inspect_text,
                    is_critical=spot.is_critical_clue,
                )
            )
            self.context.audio.play_sfx("audio/sfx/clue.wav")
            tag = "NEW CLUE ADDED (+25 pts)" if is_new else "Already in Journal"
            self._modal = ModalDialog(
                f"{spot.clue_title or spot.label}",
                f"{spot.inspect_text}\n\n[{tag}]",
                self._modal_title_font,
                self._body_font,
                self._small_font,
                accent_color=theme.TEXT_EMERALD if is_new else theme.BORDER_GOLD,
                primary_label="Close",
                on_primary=self._close_modal,
            )
            return

        if spot.kind == "item" and spot.item_id:
            is_new = self.session.add_item(
                InventoryItem(
                    item_id=spot.item_id,
                    level_id=self.level_id,
                    name=spot.item_name or spot.label,
                    description=spot.item_description or spot.inspect_text,
                )
            )
            self.context.audio.play_sfx("audio/sfx/clue.wav")
            tag = "ITEM COLLECTED (+20 pts)" if is_new else "Already in Inventory"
            self._modal = ModalDialog(
                f"{spot.item_name or spot.label}",
                f"{spot.inspect_text}\n\n[{tag}]",
                self._modal_title_font,
                self._body_font,
                self._small_font,
                accent_color=theme.TEXT_GOLD,
                primary_label="Keep",
                on_primary=self._close_modal,
            )
            return

        self.context.audio.play_sfx("audio/sfx/click.wav")
        self._modal = ModalDialog(
            spot.label,
            spot.inspect_text,
            self._modal_title_font,
            self._body_font,
            self._small_font,
            primary_label="Close",
            on_primary=self._close_modal,
        )

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._modal is not None:
            self._modal.handle_event(event)
            return

        if self._hud.handle_event(event):
            return

        if event.type == pygame.MOUSEMOTION:
            self._hovered_id = None
            for spot in self.level.hotspots:
                if pygame.Rect(spot.rect).collidepoint(event.pos):
                    self._hovered_id = spot.hotspot_id
                    break
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for spot in self.level.hotspots:
                if pygame.Rect(spot.rect).collidepoint(event.pos):
                    self._on_hotspot_click(spot)
                    return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_j:
                self._open_journal()
            elif event.key == pygame.K_m:
                self._open_map()
            elif event.key == pygame.K_ESCAPE:
                self._open_map()

    def update(self, dt: float) -> None:
        self._elapsed += dt
        self.session.total_time_sec += dt

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._bg, (0, 0))
        self._hud.draw(surface, self.session, f"Lv {self.level.level_id}: {self.level.title}")

        # Draw interactive objects and subtle hover glow
        pulse = 0.5 + 0.5 * math.sin(self._elapsed * 3.0)
        hovered_spot: Hotspot | None = None

        for spot in self.level.hotspots:
            rect = pygame.Rect(spot.rect)
            is_hovered = spot.hotspot_id == self._hovered_id
            if is_hovered:
                hovered_spot = spot

            collected = (
                (spot.clue_id and self.session.inventory.has_clue(spot.clue_id))
                or (spot.item_id and self.session.inventory.has_item(spot.item_id))
            )
            accused_here = (
                spot.decision_key is not None
                and self.session.decisions.get(spot.decision_key) == spot.decision_value
            )

            sprite = self._sprite_cache.get(spot.hotspot_id)
            if sprite is not None:
                surface.blit(sprite, rect.topleft)

            # Determine outline accent
            if spot.kind == "box":
                outline = theme.BORDER_GOLD
            elif spot.kind == "suspect":
                outline = (152, 200, 232)
            elif accused_here:
                outline = theme.TEXT_AMBER
            elif collected:
                outline = theme.TEXT_EMERALD
            else:
                outline = theme.BORDER_GOLD_DIM

            if is_hovered:
                glow = pygame.Surface((rect.width + 16, rect.height + 16), pygame.SRCALPHA)
                pygame.draw.rect(
                    glow,
                    (*outline, int(70 + 40 * pulse)),
                    glow.get_rect(),
                    border_radius=12,
                )
                surface.blit(glow, (rect.x - 8, rect.y - 8))

            pygame.draw.rect(
                surface,
                outline,
                rect,
                width=3 if is_hovered else 2,
                border_radius=10,
            )

            # Compact label pill directly below each object
            tag_text = spot.label
            if collected:
                tag_text = f"[OK] {spot.label}"
            elif accused_here:
                tag_text = f"[!] {spot.label}"
            elif spot.kind == "box":
                box = self.session.get_box(self.level_id)
                tag_text = f"{spot.label} ({box.solved_count + box.bypassed_count}/5)"

            tag_surf = self._mono_font.render(tag_text, True, theme.TEXT_PRIMARY)
            pill = tag_surf.get_rect(center=(rect.centerx, rect.bottom + 18)).inflate(16, 8)
            pill_bg = pygame.Surface(pill.size, pygame.SRCALPHA)
            pygame.draw.rect(pill_bg, (12, 16, 24, 215), pill_bg.get_rect(), border_radius=8)
            pygame.draw.rect(pill_bg, outline, pill_bg.get_rect(), width=1, border_radius=8)
            surface.blit(pill_bg, pill.topleft)
            surface.blit(tag_surf, tag_surf.get_rect(center=pill.center))

        # Bottom objective bar
        obj_rect = pygame.Rect(40, VIRTUAL_HEIGHT - 68, VIRTUAL_WIDTH - 80, 48)
        obj_bg = pygame.Surface(obj_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(obj_bg, (12, 16, 24, 224), obj_bg.get_rect(), border_radius=8)
        pygame.draw.rect(obj_bg, theme.BORDER_SUBTLE, obj_bg.get_rect(), width=1, border_radius=8)
        surface.blit(obj_bg, obj_rect.topleft)

        footer_msg = (
            f"OBJECTIVE: {self.level.objective_text}"
            if hovered_spot is None
            else f"CLICK TO INTERACT: {hovered_spot.label} ({hovered_spot.kind.upper()})"
        )
        obj_surf = self._small_font.render(footer_msg, True, theme.TEXT_GOLD)
        surface.blit(obj_surf, obj_surf.get_rect(midleft=(obj_rect.left + 20, obj_rect.centery)))

        if self._modal is not None:
            self._modal.draw(surface)
