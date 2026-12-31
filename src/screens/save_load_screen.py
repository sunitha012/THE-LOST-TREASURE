"""Save / Load & New Game slot management screen (3 independent SQLite slots)."""

from __future__ import annotations

import pygame

from config.settings import VIRTUAL_HEIGHT, VIRTUAL_SIZE, VIRTUAL_WIDTH, GameMode
from src.core.context import GameContext
from src.screens.base_screen import BaseScreen
from src.services.game_session import GameSession
from src.ui import theme
from src.ui.button import Button
from src.ui.code_editor import TextEditor


class SaveLoadScreen(BaseScreen):
    """Manage 3 SQLite save slots: Start New Game, Save, Load, or Delete."""

    def __init__(self, context: GameContext, *, in_game: bool = False) -> None:
        super().__init__(context)
        self._in_game = in_game
        self._bg = context.assets.get_image("backgrounds/menu_bg.png", VIRTUAL_SIZE, alpha=False)
        self._title_font = context.assets.get_font(theme.FONT_DISPLAY, 36, bold=True)
        self._head_font = context.assets.get_font(theme.FONT_BODY, 18, bold=True)
        self._body_font = context.assets.get_font(theme.FONT_BODY, 15)
        self._btn_font = context.assets.get_font(theme.FONT_BODY, 16, bold=True)

        default_name = context.session.player_name if context.session else "Detective"
        self._name_input = TextEditor(
            (370, 140, 320, 42),
            self._body_font,
            text=default_name,
            multiline=False,
            placeholder="Your Detective Name",
        )
        self._selected_mode: GameMode = context.default_mode
        self._learn_btn = Button(
            (720, 140, 160, 42),
            "Learning",
            self._btn_font,
            on_click=lambda: self._set_mode(GameMode.LEARNING),
            accent=(self._selected_mode == GameMode.LEARNING),
        )
        self._chal_btn = Button(
            (896, 140, 160, 42),
            "Challenge",
            self._btn_font,
            on_click=lambda: self._set_mode(GameMode.CHALLENGE),
            accent=(self._selected_mode == GameMode.CHALLENGE),
        )
        self._back_btn = Button(
            ((VIRTUAL_WIDTH - 200) // 2, VIRTUAL_HEIGHT - 84, 200, 46),
            "Back",
            self._btn_font,
            on_click=self._go_back,
        )
        self._slot_buttons: list[Button] = []
        self._rebuild_slots()

    def _set_mode(self, mode: GameMode) -> None:
        self._selected_mode = mode
        self._learn_btn.accent = mode == GameMode.LEARNING
        self._chal_btn.accent = mode == GameMode.CHALLENGE

    def _rebuild_slots(self) -> None:
        self._slot_buttons.clear()
        mgr = self.context.save_manager
        existing = {s.slot_number: s for s in (mgr.list_slot_summaries() if mgr else [])}
        for slot_num in (1, 2, 3):
            y = 232 + (slot_num - 1) * 124
            summary = existing.get(slot_num)
            if self._in_game and self.context.session is not None:
                self._slot_buttons.append(
                    Button(
                        (760, y + 32, 160, 42),
                        "Save Here",
                        self._btn_font,
                        on_click=lambda sn=slot_num: self._save_to_slot(sn),
                        accent=True,
                    )
                )
            else:
                self._slot_buttons.append(
                    Button(
                        (760, y + 32, 160, 42),
                        "New Game" if summary is None else "Load Slot",
                        self._btn_font,
                        on_click=lambda sn=slot_num, has=summary is not None: (
                            self._load_slot(sn) if has else self._new_game(sn)
                        ),
                        accent=True,
                    )
                )
            if summary is not None:
                self._slot_buttons.append(
                    Button(
                        (936, y + 32, 120, 42),
                        "Delete",
                        self._btn_font,
                        on_click=lambda sn=slot_num: self._delete_slot(sn),
                    )
                )

    def _new_game(self, slot_num: int) -> None:
        assert self.context.save_manager is not None and self.context.loader is not None
        name = self._name_input.text.strip() or "Detective"
        state = self.context.save_manager.create_new_game(name, self._selected_mode, slot_num)
        self.context.session = GameSession(self.context.save_manager, self.context.loader, state)
        self.context.has_saved_game = True
        self.context.audio.play_sfx("audio/sfx/click.wav")
        from src.screens.story_intro_screen import StoryIntroScreen

        self.context.screens.replace(StoryIntroScreen(self.context), transition=True)

    def _load_slot(self, slot_num: int) -> None:
        assert self.context.save_manager is not None and self.context.loader is not None
        state = self.context.save_manager.load_slot(slot_num)
        if state is None:
            return
        self.context.session = GameSession(self.context.save_manager, self.context.loader, state)
        self.context.has_saved_game = True
        self.context.audio.play_sfx("audio/sfx/click.wav")
        from src.screens.room_screen import RoomScreen

        self.context.screens.replace(
            RoomScreen(self.context, self.context.session.current_level_id),
            transition=True,
        )

    def _save_to_slot(self, slot_num: int) -> None:
        assert self.context.session is not None and self.context.save_manager is not None
        self.context.session.slot_number = slot_num
        self.context.session.save()
        self.context.has_saved_game = True
        self.context.audio.play_sfx("audio/sfx/clue.wav")
        self.context.show_toast(f"Game saved to Slot {slot_num}!")
        self._rebuild_slots()

    def _delete_slot(self, slot_num: int) -> None:
        assert self.context.save_manager is not None
        self.context.save_manager.delete_slot(slot_num)
        self.context.has_saved_game = self.context.save_manager.has_any_save()
        self.context.audio.play_sfx("audio/sfx/click.wav")
        self._rebuild_slots()

    def _go_back(self) -> None:
        self.context.screens.pop(transition=False)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._go_back()
            return
        if not self._in_game:
            self._name_input.handle_event(event)
            self._learn_btn.handle_event(event)
            self._chal_btn.handle_event(event)
        if self._back_btn.handle_event(event):
            return
        for btn in self._slot_buttons:
            if btn.handle_event(event):
                return

    def update(self, dt: float) -> None:
        if not self._in_game:
            self._name_input.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._bg, (0, 0))
        veil = pygame.Surface(VIRTUAL_SIZE, pygame.SRCALPHA)
        veil.fill((6, 8, 12, 212))
        surface.blit(veil, (0, 0))

        heading = "Save Investigation" if self._in_game else "Save Slots & New Game"
        t_surf = self._title_font.render(heading, True, theme.TEXT_GOLD)
        surface.blit(t_surf, t_surf.get_rect(center=(VIRTUAL_WIDTH // 2, 74)))

        if not self._in_game:
            lbl = self._head_font.render("Detective Name:", True, theme.TEXT_PRIMARY)
            surface.blit(lbl, (198, 149))
            self._name_input.draw(surface)
            self._learn_btn.draw(surface)
            self._chal_btn.draw(surface)

        mgr = self.context.save_manager
        existing = {s.slot_number: s for s in (mgr.list_slot_summaries() if mgr else [])}
        for slot_num in (1, 2, 3):
            y = 232 + (slot_num - 1) * 124
            card = pygame.Rect(198, y, 884, 102)
            pygame.draw.rect(surface, theme.BG_PANEL, card, border_radius=10)
            pygame.draw.rect(surface, theme.BORDER_GOLD_DIM, card, width=1, border_radius=10)

            summary = existing.get(slot_num)
            if summary is None:
                title = f"Slot {slot_num} — Empty"
                info = "Click New Game to start investigating here."
            else:
                title = f"{summary.label}  ({summary.player_name})"
                info = (
                    f"Mode: {summary.mode.value.title()}  •  "
                    f"Score: {summary.total_score}  •  "
                    f"Updated: {summary.updated_at}"
                )
            surface.blit(self._head_font.render(title, True, theme.TEXT_GOLD), (226, y + 22))
            surface.blit(self._body_font.render(info, True, theme.TEXT_MUTED), (226, y + 56))

        for btn in self._slot_buttons:
            btn.draw(surface)
        self._back_btn.draw(surface)
