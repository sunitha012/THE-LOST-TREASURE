"""Five-digit Mystery Box Puzzle screen supporting all educational question formats."""

from __future__ import annotations

import pygame

from config.settings import MODE_RULES, TOTAL_LEVELS, VIRTUAL_HEIGHT, VIRTUAL_SIZE, VIRTUAL_WIDTH
from src.core.context import GameContext
from src.models.puzzle import DigitState, MysteryBox
from src.models.question import Question
from src.screens.base_screen import BaseScreen
from src.ui import theme
from src.ui.button import Button
from src.ui.code_editor import TextEditor
from src.ui.modal import ModalDialog
from src.ui.text_utils import draw_wrapped_text


class PuzzleScreen(BaseScreen):
    """Unlocks a level's 5-digit mystery box by answering 5 escalating questions."""

    def __init__(self, context: GameContext, level_id: int) -> None:
        super().__init__(context)
        assert (
            context.loader is not None
            and context.save_manager is not None
            and context.session is not None
            and context.question_engine is not None
        )
        self.level_id = level_id
        self.session = context.session
        self.level = context.loader.load_level(level_id)
        self.box: MysteryBox = self.session.get_box(level_id)
        self.questions: list[Question] = context.loader.load_level_questions(
            context.save_manager.questions,
            level_id,
        )
        self._engine = context.question_engine

        self._bg = context.assets.get_image(self.level.background_key, VIRTUAL_SIZE, alpha=False)
        self._title_font = context.assets.get_font(theme.FONT_DISPLAY, 28, bold=True)
        self._digit_font = context.assets.get_font(theme.FONT_MONO, 30, bold=True)
        self._prompt_font = context.assets.get_font(theme.FONT_BODY, 19, bold=True)
        self._code_font = context.assets.get_font(theme.FONT_MONO, 16)
        self._body_font = context.assets.get_font(theme.FONT_BODY, 16)
        self._btn_font = context.assets.get_font(theme.FONT_BODY, 16, bold=True)
        self._small_font = context.assets.get_font(theme.FONT_MONO, 13)

        # Pick first still-locked digit, else 0.
        self._active_idx: int = next(
            (i for i in range(len(self.questions)) if self.box.get_state(i) == DigitState.LOCKED),
            0,
        )
        self._selected_option: str = ""
        self._hints_shown_this_q: int = 0
        self._hint_text: str = ""
        self._feedback: str = ""
        self._feedback_color: tuple[int, int, int] = theme.TEXT_MUTED
        self._question_timer: float = 0.0
        self._modal: ModalDialog | None = None

        self._editor = TextEditor(
            (108, 376, 1064, 178),
            self._code_font,
            multiline=True,
            placeholder="Write your answer here...",
        )
        self._option_buttons: list[Button] = []
        self._digit_rects: list[pygame.Rect] = [
            pygame.Rect(390 + i * 102, 74, 86, 62) for i in range(5)
        ]

        # Action bar buttons
        btn_y = VIRTUAL_HEIGHT - 86
        self._back_btn = Button((72, btn_y, 170, 46), "Back to Room", self._btn_font, self._back)
        self._hint_btn = Button((260, btn_y, 150, 46), "Hint", self._btn_font, self._show_hint)
        self._skip_btn = Button(
            (428, btn_y, 190, 46),
            "Skip & Learn",
            self._btn_font,
            self._skip_question,
        )
        self._submit_btn = Button(
            (VIRTUAL_WIDTH - 292, btn_y, 220, 46),
            "Submit Answer",
            self._btn_font,
            self._submit_answer,
            accent=True,
        )
        self._load_slot(self._active_idx)

    @property
    def _current_question(self) -> Question:
        return self.questions[self._active_idx]

    def _load_slot(self, idx: int) -> None:
        self._active_idx = idx
        self._selected_option = ""
        self._hints_shown_this_q = 0
        self._hint_text = ""
        self._question_timer = 0.0
        q = self._current_question

        state = self.box.get_state(idx)
        if state == DigitState.SOLVED:
            self._feedback = f"Digit SOLVED ({self.box.get_digit(idx)}). Review below anytime."
            self._feedback_color = theme.TEXT_EMERALD
        elif state == DigitState.BYPASSED:
            self._feedback = f"Digit BYPASSED via Skip & Learn ({self.box.get_digit(idx)})."
            self._feedback_color = theme.TEXT_AMBER
        else:
            self._feedback = ""
            self._feedback_color = theme.TEXT_MUTED

        self._option_buttons.clear()
        if q.options:
            for opt_i, opt in enumerate(q.options):
                col = opt_i % 2
                row = opt_i // 2
                ox = 108 + col * 542
                oy = 408 + row * 68
                btn = Button(
                    (ox, oy, 522, 54),
                    opt,
                    self._body_font,
                    on_click=lambda val=opt: self._select_option(val),
                )
                self._option_buttons.append(btn)
        elif q.is_text_editor_format:
            self._editor = TextEditor(
                (108, 360, 1064, 198),
                self._code_font,
                text=q.starter_code,
                multiline=True,
            )
        else:
            self._editor = TextEditor(
                (108, 420, 620, 56),
                self._code_font,
                text="",
                multiline=False,
                placeholder="Type your answer and press Submit...",
            )

    def _select_option(self, value: str) -> None:
        self.context.audio.play_sfx("audio/sfx/click.wav")
        self._selected_option = value
        for btn in self._option_buttons:
            btn.accent = btn.label == value

    def _show_hint(self) -> None:
        q = self._current_question
        if self._hints_shown_this_q > 0:
            self._hint_text = q.hint
            return
        if not self.session.use_hint(self.level_id):
            self.context.audio.play_sfx("audio/sfx/error.wav")
            self._feedback = "No hints remaining for this level in Challenge Mode."
            self._feedback_color = theme.TEXT_CRIMSON
            return
        self._hints_shown_this_q += 1
        self._hint_text = q.hint
        self.context.audio.play_sfx("audio/sfx/click.wav")

    def _skip_question(self) -> None:
        q = self._current_question
        if self.box.get_state(self._active_idx) != DigitState.LOCKED:
            self._feedback = "This digit is already unlocked."
            return
        allowed, reason = self.session.can_skip(self.level_id, self._active_idx)
        if not allowed:
            self.context.audio.play_sfx("audio/sfx/error.wav")
            self._feedback = reason
            self._feedback_color = theme.TEXT_CRIMSON
            return

        _, completed, _ = self.session.record_question_result(
            level_id=self.level_id,
            question_id=q.question_id,
            category=q.category,
            digit_index=self._active_idx,
            digit_value=q.digit_value,
            submitted_answer="",
            is_correct=False,
            was_skipped=True,
            hints_used_on_question=self._hints_shown_this_q,
            time_spent_sec=self._question_timer,
        )
        self.context.audio.play_sfx("audio/sfx/skip.wav")
        correct_disp = q.payload.get("answer", q.explanation)
        self._modal = ModalDialog(
            "Skipped — Learn the Solution",
            f"Digit {q.digit_value} bypassed (0 pts).\n\nAnswer: {correct_disp}\n\n{q.explanation}",
            self._title_font,
            self._body_font,
            self._btn_font,
            accent_color=theme.TEXT_AMBER,
            primary_label="Continue",
            on_primary=lambda: self._after_question_modal(completed),
            height=350,
        )

    def _submit_answer(self) -> None:
        q = self._current_question
        if self.box.get_state(self._active_idx) == DigitState.SOLVED:
            self._advance_or_finish(False)
            return

        submission = self._selected_option if q.options else self._editor.text
        result = self._engine.check_answer(q, submission)

        points, completed, unlocked_badges = self.session.record_question_result(
            level_id=self.level_id,
            question_id=q.question_id,
            category=q.category,
            digit_index=self._active_idx,
            digit_value=q.digit_value,
            submitted_answer=submission,
            is_correct=result.is_correct,
            was_skipped=False,
            hints_used_on_question=self._hints_shown_this_q,
            time_spent_sec=self._question_timer,
        )

        if result.is_correct:
            self.context.audio.play_sfx("audio/sfx/unlock.wav")
            badge_line = ""
            if unlocked_badges:
                names = ", ".join(b["title"] for b in unlocked_badges)
                badge_line = f"\n\nAchievement Unlocked: {names}"
            self._modal = ModalDialog(
                f"Digit {q.digit_value} Unlocked! (+{points} pts)",
                f"{result.feedback}\n\n{q.explanation}{badge_line}",
                self._title_font,
                self._body_font,
                self._btn_font,
                accent_color=theme.TEXT_EMERALD,
                primary_label="Continue",
                on_primary=lambda: self._after_question_modal(completed),
                height=340,
            )
        else:
            self.context.audio.play_sfx("audio/sfx/error.wav")
            self._feedback = result.feedback
            self._feedback_color = theme.TEXT_CRIMSON

    def _after_question_modal(self, level_just_completed: bool) -> None:
        self._modal = None
        self._advance_or_finish(level_just_completed)

    def _advance_or_finish(self, level_just_completed: bool) -> None:
        if level_just_completed or self.box.is_unlocked:
            self.context.audio.play_sfx("audio/sfx/complete.wav")
            if self.level.is_finale or self.level_id == TOTAL_LEVELS:
                ending = self.session.evaluate_final_ending()
                from src.screens.ending_screen import EndingScreen

                self.context.screens.replace(EndingScreen(self.context, ending), transition=True)
                return

            next_id = self.level_id + 1
            self._modal = ModalDialog(
                f"Mystery Box Unlocked — Level {self.level_id} Complete!",
                f"{self.level.completion_text}\n\nBonus awarded: +200 pts.",
                self._title_font,
                self._body_font,
                self._btn_font,
                accent_color=theme.BORDER_GOLD,
                secondary_label="Chapter Map",
                on_secondary=self._go_map,
                primary_label=f"Next: Level {next_id}",
                on_primary=lambda: self._go_next_level(next_id),
                height=320,
            )
            return

        # Move automatically to next locked digit
        next_locked = next(
            (i for i in range(len(self.questions)) if self.box.get_state(i) == DigitState.LOCKED),
            None,
        )
        if next_locked is not None:
            self._load_slot(next_locked)

    def _go_next_level(self, next_id: int) -> None:
        from src.screens.room_screen import RoomScreen

        self._modal = None
        self.context.screens.replace(RoomScreen(self.context, next_id), transition=True)

    def _go_map(self) -> None:
        from src.screens.chapter_map_screen import ChapterMapScreen

        self._modal = None
        self.context.screens.replace(ChapterMapScreen(self.context), transition=True)

    def _back(self) -> None:
        from src.screens.room_screen import RoomScreen

        self.context.audio.play_sfx("audio/sfx/click.wav")
        self.context.screens.replace(RoomScreen(self.context, self.level_id), transition=True)

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._modal is not None:
            self._modal.handle_event(event)
            return

        # Clickable digit selector dials
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for idx, rect in enumerate(self._digit_rects):
                if rect.collidepoint(event.pos):
                    self.context.audio.play_sfx("audio/sfx/click.wav")
                    self._load_slot(idx)
                    return

        for btn in (self._back_btn, self._hint_btn, self._skip_btn, self._submit_btn):
            if btn.handle_event(event):
                return

        q = self._current_question
        if q.options:
            for btn in self._option_buttons:
                if btn.handle_event(event):
                    return
        else:
            handled = self._editor.handle_event(event)
            if not handled and event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                if not q.is_text_editor_format:
                    self._submit_answer()

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._back()

    def update(self, dt: float) -> None:
        self.session.total_time_sec += dt
        if self._modal is None and self.box.get_state(self._active_idx) == DigitState.LOCKED:
            self._question_timer += dt
        self._editor.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._bg, (0, 0))
        veil = pygame.Surface(VIRTUAL_SIZE, pygame.SRCALPHA)
        veil.fill((8, 10, 16, 218))
        surface.blit(veil, (0, 0))

        # Title & timer
        title_surf = self._title_font.render(self.level.box_title, True, theme.TEXT_GOLD)
        surface.blit(title_surf, title_surf.get_rect(center=(VIRTUAL_WIDTH // 2, 36)))

        rules = MODE_RULES[self.session.mode]
        if rules.time_limit_seconds is not None:
            left = max(0, int(rules.time_limit_seconds - self._question_timer))
            t_color = theme.TEXT_CRIMSON if left <= 20 else theme.TEXT_AMBER
            t_surf = self._small_font.render(f"TIME: {left:03d}s", True, t_color)
            surface.blit(t_surf, (VIRTUAL_WIDTH - 140, 28))

        # 5-digit mystery box dials
        for idx, rect in enumerate(self._digit_rects):
            state = self.box.get_state(idx)
            if state == DigitState.SOLVED:
                border, fg = theme.TEXT_EMERALD, theme.TEXT_GOLD
            elif state == DigitState.BYPASSED:
                border, fg = theme.TEXT_AMBER, theme.TEXT_AMBER
            elif idx == self._active_idx:
                border, fg = theme.BORDER_GOLD, theme.TEXT_PRIMARY
            else:
                border, fg = theme.BORDER_SUBTLE, theme.TEXT_MUTED

            pygame.draw.rect(surface, (18, 22, 34), rect, border_radius=10)
            dial_w = 3 if idx == self._active_idx else 2
            pygame.draw.rect(surface, border, rect, width=dial_w, border_radius=10)
            d_surf = self._digit_font.render(self.box.get_digit(idx), True, fg)
            surface.blit(d_surf, d_surf.get_rect(center=(rect.centerx, rect.centery - 4)))
            sub = self._small_font.render(f"Q{idx + 1}", True, theme.TEXT_MUTED)
            surface.blit(sub, sub.get_rect(center=(rect.centerx, rect.bottom - 11)))

        # Question card
        card = pygame.Rect(72, 158, VIRTUAL_WIDTH - 144, 464)
        pygame.draw.rect(surface, theme.BG_PANEL, card, border_radius=12)
        pygame.draw.rect(surface, theme.BORDER_GOLD_DIM, card, width=2, border_radius=12)

        q = self._current_question
        fmt_name = q.format.value.replace("_", " ").upper()
        meta = (
            f"DIGIT {self._active_idx + 1}/5  •  {q.category.upper()}  •  "
            f"FORMAT: {fmt_name}  •  TIER {q.difficulty}/5"
        )
        meta_surf = self._small_font.render(meta, True, theme.TEXT_GOLD)
        surface.blit(meta_surf, (card.left + 36, card.top + 20))

        bottom_y = draw_wrapped_text(
            surface,
            q.prompt,
            self._prompt_font,
            theme.TEXT_PRIMARY,
            pygame.Rect(card.left + 36, card.top + 54, card.width - 72, 92),
            line_spacing=6,
        )

        # Optional code block for Predict Output / Find Error
        if q.code_snippet:
            code_rect = pygame.Rect(card.left + 36, max(254, bottom_y + 8), card.width - 72, 134)
            pygame.draw.rect(surface, (11, 14, 21), code_rect, border_radius=8)
            pygame.draw.rect(surface, theme.BORDER_SUBTLE, code_rect, width=1, border_radius=8)
            draw_wrapped_text(
                surface,
                q.code_snippet,
                self._code_font,
                (172, 212, 240),
                code_rect.inflate(-28, -20),
                line_spacing=5,
            )

        # Input UI (options vs editor)
        if q.options:
            for btn in self._option_buttons:
                btn.draw(surface)
        else:
            self._editor.draw(surface)

        # Hint & feedback banners inside bottom of card
        if self._hint_text:
            h_surf = self._small_font.render(f"HINT: {self._hint_text}", True, (156, 206, 232))
            surface.blit(h_surf, (card.left + 36, card.bottom - 52))
        if self._feedback:
            f_surf = self._body_font.render(self._feedback[:100], True, self._feedback_color)
            surface.blit(f_surf, (card.left + 36, card.bottom - 30))

        # Action buttons
        for btn in (self._back_btn, self._hint_btn, self._skip_btn, self._submit_btn):
            btn.draw(surface)

        if self._modal is not None:
            self._modal.draw(surface)
