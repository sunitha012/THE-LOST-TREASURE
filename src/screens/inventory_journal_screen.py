"""Tabbed Inventory & Clue Journal overlay screen."""

from __future__ import annotations

import pygame

from config.settings import VIRTUAL_HEIGHT, VIRTUAL_SIZE, VIRTUAL_WIDTH
from src.core.context import GameContext
from src.screens.base_screen import BaseScreen
from src.ui import theme
from src.ui.button import Button
from src.ui.text_utils import draw_wrapped_text


class InventoryJournalScreen(BaseScreen):
    """Displays collected clues (Journal), Inventory items, and suspect notes."""

    def __init__(self, context: GameContext) -> None:
        super().__init__(context)
        assert context.session is not None
        self.session = context.session
        self._tab: str = "clues"  # "clues" | "items"
        self._selected_idx: int = 0

        self._title_font = context.assets.get_font(theme.FONT_DISPLAY, 34, bold=True)
        self._heading_font = context.assets.get_font(theme.FONT_BODY, 18, bold=True)
        self._body_font = context.assets.get_font(theme.FONT_BODY, 16)
        self._btn_font = context.assets.get_font(theme.FONT_BODY, 16, bold=True)

        self._clues_tab_btn = Button(
            (110, 110, 220, 42),
            f"Clues ({len(self.session.inventory.clues)})",
            self._btn_font,
            on_click=lambda: self._switch_tab("clues"),
            accent=True,
        )
        self._items_tab_btn = Button(
            (346, 110, 220, 42),
            f"Inventory ({len(self.session.inventory.items)})",
            self._btn_font,
            on_click=lambda: self._switch_tab("items"),
            accent=False,
        )
        self._close_btn = Button(
            (VIRTUAL_WIDTH - 240, 110, 130, 42),
            "Close",
            self._btn_font,
            on_click=lambda: self.context.screens.pop(transition=False),
        )
        self._item_buttons: list[Button] = []
        self._rebuild_list()

    def _switch_tab(self, tab: str) -> None:
        self._tab = tab
        self._selected_idx = 0
        self._clues_tab_btn.accent = tab == "clues"
        self._items_tab_btn.accent = tab == "items"
        self._rebuild_list()

    def _rebuild_list(self) -> None:
        self._item_buttons.clear()
        entries = (
            self.session.inventory.clues
            if self._tab == "clues"
            else self.session.inventory.items
        )
        for idx, entry in enumerate(entries[:9]):
            label = entry.title if self._tab == "clues" else entry.name
            btn = Button(
                (110, 180 + idx * 50, 430, 42),
                label[:34],
                self._body_font,
                on_click=lambda i=idx: setattr(self, "_selected_idx", i),
                accent=(idx == self._selected_idx),
            )
            self._item_buttons.append(btn)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_j):
            self.context.screens.pop(transition=False)
            return
        for ctrl in (self._clues_tab_btn, self._items_tab_btn, self._close_btn):
            if ctrl.handle_event(event):
                return
        for btn in self._item_buttons:
            if btn.handle_event(event):
                self._rebuild_list()
                return

    def update(self, dt: float) -> None:  # noqa: ARG002
        pass

    def draw(self, surface: pygame.Surface) -> None:
        veil = pygame.Surface(VIRTUAL_SIZE, pygame.SRCALPHA)
        veil.fill((6, 8, 12, 232))
        surface.blit(veil, (0, 0))

        panel = pygame.Rect(80, 48, VIRTUAL_WIDTH - 160, VIRTUAL_HEIGHT - 96)
        pygame.draw.rect(surface, theme.BG_PANEL, panel, border_radius=12)
        pygame.draw.rect(surface, theme.BORDER_GOLD_DIM, panel, width=2, border_radius=12)

        t_surf = self._title_font.render("Detective's Journal & Inventory", True, theme.TEXT_GOLD)
        surface.blit(t_surf, (110, 62))

        self._clues_tab_btn.draw(surface)
        self._items_tab_btn.draw(surface)
        self._close_btn.draw(surface)

        # Right-hand detail card
        detail = pygame.Rect(574, 180, 594, 444)
        pygame.draw.rect(surface, (14, 18, 26), detail, border_radius=10)
        pygame.draw.rect(surface, theme.BORDER_SUBTLE, detail, width=1, border_radius=10)

        entries = (
            self.session.inventory.clues
            if self._tab == "clues"
            else self.session.inventory.items
        )
        if not entries:
            msg = (
                "No clues recorded yet. Click glowing objects inside rooms to collect evidence."
                if self._tab == "clues"
                else "Inventory is empty. Explore Blackwood Manor to pick up keys and items."
            )
            draw_wrapped_text(
                surface,
                msg,
                self._body_font,
                theme.TEXT_MUTED,
                detail.inflate(-48, -48),
                align="center",
            )
        else:
            for btn in self._item_buttons:
                btn.draw(surface)
            entry = entries[min(self._selected_idx, len(entries) - 1)]
            heading = entry.title if self._tab == "clues" else entry.name
            h_surf = self._heading_font.render(heading, True, theme.TEXT_GOLD)
            surface.blit(h_surf, (detail.left + 26, detail.top + 28))

            tag_text = f"Found in Level {entry.level_id}"
            if self._tab == "clues" and entry.is_critical:
                tag_text += "   •   CRITICAL EVIDENCE"
            tag_color = (
                theme.TEXT_EMERALD
                if self._tab == "clues" and entry.is_critical
                else theme.TEXT_MUTED
            )
            tag_surf = self._body_font.render(tag_text, True, tag_color)
            surface.blit(tag_surf, (detail.left + 26, detail.top + 60))
            pygame.draw.line(
                surface,
                theme.BORDER_SUBTLE,
                (detail.left + 26, detail.top + 96),
                (detail.right - 26, detail.top + 96),
                1,
            )
            draw_wrapped_text(
                surface,
                entry.description,
                self._body_font,
                theme.TEXT_PRIMARY,
                pygame.Rect(detail.left + 26, detail.top + 118, detail.width - 52, 260),
                line_spacing=8,
            )
