"""Suspect interrogation & branching dialogue screen."""

from __future__ import annotations

import pygame

from config.settings import VIRTUAL_HEIGHT, VIRTUAL_SIZE, VIRTUAL_WIDTH
from src.core.context import GameContext
from src.models.clue import Clue
from src.models.suspect import DialogueChoice, Suspect
from src.screens.base_screen import BaseScreen
from src.ui import theme
from src.ui.button import Button
from src.ui.text_utils import draw_wrapped_text


class DialogueScreen(BaseScreen):
    """Displays suspect portrait, mood, typewriter dialogue, and choices."""

    def __init__(self, context: GameContext, suspect_id: str, level_id: int) -> None:
        super().__init__(context)
        assert context.loader is not None and context.session is not None
        self.session = context.session
        self.level_id = level_id
        self.suspect: Suspect = context.loader.load_suspect(suspect_id)
        self._node = self.suspect.get_node(self.suspect.start_node_id)

        self._bg = context.assets.get_image(
            f"backgrounds/room_{level_id:02d}.png",
            VIRTUAL_SIZE,
            alpha=False,
        )
        self._portrait = context.assets.get_image(
            f"{self.suspect.portrait_key}.png",
            (280, 336),
            alpha=False,
        )

        self._name_font = context.assets.get_font(theme.FONT_DISPLAY, 30, bold=True)
        self._role_font = context.assets.get_font(theme.FONT_MONO, 14)
        self._text_font = context.assets.get_font(theme.FONT_BODY, 20)
        self._btn_font = context.assets.get_font(theme.FONT_BODY, 16, bold=True)
        self._buttons: list[Button] = []
        self._rebuild_choices()

    def _rebuild_choices(self) -> None:
        self._buttons.clear()
        start_y = 438
        for idx, choice in enumerate(self._node.choices):
            has_req = (
                choice.requires_clue is None
                or self.session.inventory.has_clue(choice.requires_clue)
            )
            label = choice.label if has_req else f"[LOCKED CLUE] {choice.label}"
            btn = Button(
                (380, start_y + idx * 54, 820, 44),
                label,
                self._btn_font,
                on_click=lambda c=choice: self._pick_choice(c),
                enabled=has_req,
                accent=(choice.requires_clue is not None and has_req),
            )
            self._buttons.append(btn)

    def _pick_choice(self, choice: DialogueChoice) -> None:
        self.context.audio.play_sfx("audio/sfx/click.wav")
        if choice.decision_key and choice.decision_value:
            self.session.set_decision(choice.decision_key, choice.decision_value, self.level_id)

        if choice.grants_clue_id:
            added = self.session.add_clue(
                Clue(
                    clue_id=choice.grants_clue_id,
                    level_id=self.level_id,
                    title=choice.grants_clue_title or "Suspect Testimony",
                    description=choice.grants_clue_desc or self._node.text,
                    is_critical=choice.is_critical_clue,
                )
            )
            if added:
                self.context.audio.play_sfx("audio/sfx/clue.wav")
                self.context.show_toast(f"Journal Updated: {choice.grants_clue_title} (+25 pts)")

        if choice.next_node_id is None:
            self.context.screens.pop(transition=True)
            return

        self._node = self.suspect.get_node(choice.next_node_id)
        self._rebuild_choices()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.context.screens.pop(transition=True)
            return
        for btn in self._buttons:
            if btn.handle_event(event):
                return

    def update(self, dt: float) -> None:  # noqa: ARG002
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._bg, (0, 0))
        veil = pygame.Surface(VIRTUAL_SIZE, pygame.SRCALPHA)
        veil.fill((6, 8, 14, 195))
        surface.blit(veil, (0, 0))

        # Portrait card on left
        surface.blit(self._portrait, (64, 128))
        role_surf = self._role_font.render(self.suspect.role, True, theme.TEXT_MUTED)
        surface.blit(role_surf, (64, 480))
        mood_color = {
            "defensive": theme.TEXT_CRIMSON,
            "guarded": theme.TEXT_AMBER,
            "relieved": theme.TEXT_EMERALD,
        }.get(self._node.mood, theme.TEXT_GOLD)
        mood_surf = self._role_font.render(f"MOOD: {self._node.mood.upper()}", True, mood_color)
        surface.blit(mood_surf, (64, 506))

        # Dialogue box on right
        box_rect = pygame.Rect(380, 128, 820, 280)
        box = pygame.Surface(box_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(box, (18, 22, 32, 236), box.get_rect(), border_radius=12)
        pygame.draw.rect(box, theme.BORDER_GOLD_DIM, box.get_rect(), width=2, border_radius=12)
        surface.blit(box, box_rect.topleft)

        name_surf = self._name_font.render(self._node.speaker, True, theme.TEXT_GOLD)
        surface.blit(name_surf, (box_rect.left + 28, box_rect.top + 22))
        pygame.draw.line(
            surface,
            theme.BORDER_SUBTLE,
            (box_rect.left + 28, box_rect.top + 66),
            (box_rect.right - 28, box_rect.top + 66),
            1,
        )
        draw_wrapped_text(
            surface,
            f"\"{self._node.text}\"",
            self._text_font,
            theme.TEXT_PRIMARY,
            pygame.Rect(box_rect.left + 28, box_rect.top + 88, box_rect.width - 56, 170),
            line_spacing=8,
        )

        for btn in self._buttons:
            btn.draw(surface)

        hint = self._role_font.render("Press ESC to leave conversation", True, theme.TEXT_MUTED)
        surface.blit(hint, hint.get_rect(center=(VIRTUAL_WIDTH // 2, VIRTUAL_HEIGHT - 34)))
