"""Player Dashboard showing score, accuracy by topic, achievements, and review list."""

from __future__ import annotations

import pygame

from config.settings import VIRTUAL_HEIGHT, VIRTUAL_SIZE, VIRTUAL_WIDTH
from src.core.context import GameContext
from src.screens.base_screen import BaseScreen
from src.ui import theme
from src.ui.button import Button


class DashboardScreen(BaseScreen):
    """Analytics dashboard backed by live SQLite question_attempts aggregations."""

    def __init__(self, context: GameContext) -> None:
        super().__init__(context)
        self._bg = context.assets.get_image("backgrounds/menu_bg.png", VIRTUAL_SIZE, alpha=False)
        self._title_font = context.assets.get_font(theme.FONT_DISPLAY, 36, bold=True)
        self._head_font = context.assets.get_font(theme.FONT_BODY, 19, bold=True)
        self._body_font = context.assets.get_font(theme.FONT_BODY, 15)
        self._small_font = context.assets.get_font(theme.FONT_MONO, 13)
        self._btn_font = context.assets.get_font(theme.FONT_BODY, 16, bold=True)

        self._back_btn = Button(
            ((VIRTUAL_WIDTH - 200) // 2, VIRTUAL_HEIGHT - 74, 200, 44),
            "Back",
            self._btn_font,
            on_click=lambda: self.context.screens.pop(transition=True),
        )

        self._cat_stats: list[tuple[str, int, int, int]] = []
        self._skipped_count: int = 0
        self._ach_defs: list[dict[str, object]] = []
        if context.save_manager is not None and context.session is not None:
            rows = context.save_manager.saves.get_category_stats(context.session.save_id)
            self._cat_stats = [
                (
                    str(r["category"]),
                    int(r["correct"] or 0),
                    int(r["total"] or 0),
                    int(r["skipped"] or 0),
                )
                for r in rows
            ]
            self._skipped_count = len(
                context.save_manager.saves.get_skipped_questions(context.session.save_id)
            )
        if context.loader is not None:
            self._ach_defs = context.loader.load_achievements()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.context.screens.pop(transition=True)
            return
        self._back_btn.handle_event(event)

    def update(self, dt: float) -> None:  # noqa: ARG002
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._bg, (0, 0))
        veil = pygame.Surface(VIRTUAL_SIZE, pygame.SRCALPHA)
        veil.fill((6, 8, 12, 218))
        surface.blit(veil, (0, 0))

        t_surf = self._title_font.render("Player Dashboard", True, theme.TEXT_GOLD)
        surface.blit(t_surf, t_surf.get_rect(center=(VIRTUAL_WIDTH // 2, 54)))

        session = self.context.session
        if session is None:
            msg = self._head_font.render(
                "Start or load a game to view your detective stats and achievements.",
                True,
                theme.TEXT_MUTED,
            )
            surface.blit(msg, msg.get_rect(center=(VIRTUAL_WIDTH // 2, VIRTUAL_HEIGHT // 2)))
            self._back_btn.draw(surface)
            return

        # Top summary KPI cards
        kpis = [
            ("SCORE", str(session.total_score), theme.TEXT_GOLD),
            ("LEVELS", f"{session.completed_count}/15", theme.TEXT_EMERALD),
            ("CLUES", str(len(session.inventory.clues)), (156, 206, 232)),
            ("BEST STREAK", str(session.best_streak), theme.TEXT_AMBER),
            ("REVIEW LATER", str(self._skipped_count), theme.TEXT_CRIMSON),
        ]
        for idx, (lbl, val, col) in enumerate(kpis):
            rect = pygame.Rect(68 + idx * 232, 98, 214, 84)
            pygame.draw.rect(surface, theme.BG_PANEL, rect, border_radius=10)
            pygame.draw.rect(surface, col, rect, width=1, border_radius=10)
            l_surf = self._small_font.render(lbl, True, theme.TEXT_MUTED)
            v_surf = self._title_font.render(val, True, col)
            surface.blit(l_surf, (rect.left + 16, rect.top + 12))
            surface.blit(v_surf, (rect.left + 16, rect.top + 34))

        # Left panel: Accuracy by Category
        left_panel = pygame.Rect(68, 204, 548, 412)
        pygame.draw.rect(surface, theme.BG_PANEL, left_panel, border_radius=10)
        pygame.draw.rect(surface, theme.BORDER_SUBTLE, left_panel, width=1, border_radius=10)
        surface.blit(
            self._head_font.render("Accuracy by Topic", True, theme.TEXT_GOLD),
            (left_panel.left + 22, left_panel.top + 16),
        )
        if not self._cat_stats:
            empty_msg = "Answer mystery box questions to build stats!"
            surface.blit(
                self._body_font.render(empty_msg, True, theme.TEXT_MUTED),
                (left_panel.left + 22, left_panel.top + 66),
            )
        else:
            for i, (cat, correct, total, skipped) in enumerate(self._cat_stats[:8]):
                y = left_panel.top + 62 + i * 42
                pct = int((correct / total) * 100) if total > 0 else 0
                txt = f"{cat}: {correct}/{total} ({pct}%)"
                if skipped:
                    txt += f" • {skipped} skip"
                txt_surf = self._small_font.render(txt, True, theme.TEXT_PRIMARY)
                surface.blit(txt_surf, (left_panel.left + 22, y))
                bar_bg = pygame.Rect(left_panel.left + 22, y + 18, left_panel.width - 44, 10)
                pygame.draw.rect(surface, (36, 42, 56), bar_bg, border_radius=5)
                if pct > 0:
                    fill_w = int(bar_bg.width * (pct / 100))
                    bar_fg = pygame.Rect(bar_bg.left, bar_bg.top, fill_w, 10)
                    bar_color = theme.TEXT_EMERALD if pct >= 70 else theme.TEXT_AMBER
                    pygame.draw.rect(surface, bar_color, bar_fg, border_radius=5)

        # Right panel: Achievements
        right_panel = pygame.Rect(640, 204, 572, 412)
        pygame.draw.rect(surface, theme.BG_PANEL, right_panel, border_radius=10)
        pygame.draw.rect(surface, theme.BORDER_SUBTLE, right_panel, width=1, border_radius=10)
        surface.blit(
            self._head_font.render(
                f"Achievements ({len(session.achievements)}/{len(self._ach_defs)})",
                True,
                theme.TEXT_GOLD,
            ),
            (right_panel.left + 22, right_panel.top + 16),
        )
        for idx, ach in enumerate(self._ach_defs[:10]):
            col = idx % 2
            row = idx // 2
            rect = pygame.Rect(
                right_panel.left + 20 + col * 270,
                right_panel.top + 56 + row * 68,
                258,
                58,
            )
            unlocked = str(ach["id"]) in session.achievements
            pygame.draw.rect(
                surface,
                (28, 34, 48) if unlocked else (16, 19, 28),
                rect,
                border_radius=8,
            )
            pygame.draw.rect(
                surface,
                theme.BORDER_GOLD if unlocked else theme.BORDER_SUBTLE,
                rect,
                width=1,
                border_radius=8,
            )
            prefix = "[+] " if unlocked else "[ ] "
            title_c = theme.TEXT_GOLD if unlocked else theme.TEXT_MUTED
            surface.blit(
                self._body_font.render(prefix + str(ach["title"]), True, title_c),
                (rect.left + 10, rect.top + 8),
            )
            desc_raw = str(ach["description"])
            desc_fit = desc_raw if len(desc_raw) <= 28 else desc_raw[:25] + "..."
            surface.blit(
                self._small_font.render(desc_fit, True, theme.TEXT_MUTED),
                (rect.left + 10, rect.top + 32),
            )

        self._back_btn.draw(surface)
