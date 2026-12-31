"""Editable monospace text / multi-line Python & SQL code input widget."""

from __future__ import annotations

import pygame

from src.ui import theme
from src.ui.base_widget import BaseWidget


class TextEditor(BaseWidget):
    """Lightweight single-line or multi-line editor supporting Tab and paste."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        font: pygame.font.Font,
        *,
        text: str = "",
        multiline: bool = True,
        placeholder: str = "",
    ) -> None:
        super().__init__(rect)
        self._font = font
        self.multiline = multiline
        self.placeholder = placeholder
        self.focused: bool = True
        self._lines: list[str] = text.split("\n") if text else [""]
        self._cursor_row: int = len(self._lines) - 1
        self._cursor_col: int = len(self._lines[-1])
        self._scroll_y: int = 0
        self._blink_timer: float = 0.0

    @property
    def text(self) -> str:
        return "\n".join(self._lines)

    @text.setter
    def text(self, value: str) -> None:
        self._lines = value.split("\n") if value else [""]
        self._cursor_row = len(self._lines) - 1
        self._cursor_col = len(self._lines[-1])
        self._scroll_y = 0

    def _insert_text(self, chunk: str) -> None:
        chunk = chunk.replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    ")
        if not self.multiline:
            chunk = chunk.replace("\n", " ")
        parts = chunk.split("\n")
        current = self._lines[self._cursor_row]
        before = current[: self._cursor_col]
        after = current[self._cursor_col :]
        if len(parts) == 1:
            self._lines[self._cursor_row] = before + parts[0] + after
            self._cursor_col += len(parts[0])
        else:
            self._lines[self._cursor_row] = before + parts[0]
            for offset, middle in enumerate(parts[1:-1], start=1):
                self._lines.insert(self._cursor_row + offset, middle)
            end_row = self._cursor_row + len(parts) - 1
            self._lines.insert(end_row, parts[-1] + after)
            self._cursor_row = end_row
            self._cursor_col = len(parts[-1])

    def handle_event(self, event: pygame.event.Event) -> bool:
        if not self.visible or not self.enabled:
            return False

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.focused = self.rect.collidepoint(event.pos)
            return self.focused

        if not self.focused or event.type != pygame.KEYDOWN:
            return False

        self._blink_timer = 0.0
        mods = int(getattr(event, "mod", 0))
        if mods == 0 and pygame.display.get_init():
            mods = pygame.key.get_mods()

        # Clipboard paste (Ctrl+V)
        if event.key == pygame.K_v and (mods & pygame.KMOD_CTRL):
            try:
                if not pygame.scrap.get_init():
                    pygame.scrap.init()
                raw = pygame.scrap.get(pygame.SCRAP_TEXT)
                if raw:
                    decoded = raw.decode("utf-8", errors="ignore").rstrip("\x00")
                    self._insert_text(decoded)
            except pygame.error:
                pass
            return True

        if event.key == pygame.K_BACKSPACE:
            if self._cursor_col > 0:
                line = self._lines[self._cursor_row]
                self._lines[self._cursor_row] = (
                    line[: self._cursor_col - 1] + line[self._cursor_col :]
                )
                self._cursor_col -= 1
            elif self._cursor_row > 0 and self.multiline:
                prev_len = len(self._lines[self._cursor_row - 1])
                self._lines[self._cursor_row - 1] += self._lines.pop(self._cursor_row)
                self._cursor_row -= 1
                self._cursor_col = prev_len
            return True

        if event.key == pygame.K_DELETE:
            line = self._lines[self._cursor_row]
            if self._cursor_col < len(line):
                self._lines[self._cursor_row] = (
                    line[: self._cursor_col] + line[self._cursor_col + 1 :]
                )
            elif self._cursor_row < len(self._lines) - 1 and self.multiline:
                self._lines[self._cursor_row] += self._lines.pop(self._cursor_row + 1)
            return True

        if event.key == pygame.K_LEFT:
            if self._cursor_col > 0:
                self._cursor_col -= 1
            elif self._cursor_row > 0:
                self._cursor_row -= 1
                self._cursor_col = len(self._lines[self._cursor_row])
            return True

        if event.key == pygame.K_RIGHT:
            if self._cursor_col < len(self._lines[self._cursor_row]):
                self._cursor_col += 1
            elif self._cursor_row < len(self._lines) - 1:
                self._cursor_row += 1
                self._cursor_col = 0
            return True

        if event.key == pygame.K_UP and self.multiline and self._cursor_row > 0:
            self._cursor_row -= 1
            self._cursor_col = min(self._cursor_col, len(self._lines[self._cursor_row]))
            return True

        if event.key == pygame.K_DOWN and self.multiline:
            if self._cursor_row < len(self._lines) - 1:
                self._cursor_row += 1
                self._cursor_col = min(self._cursor_col, len(self._lines[self._cursor_row]))
            return True

        if event.key == pygame.K_HOME:
            self._cursor_col = 0
            return True

        if event.key == pygame.K_END:
            self._cursor_col = len(self._lines[self._cursor_row])
            return True

        if event.key == pygame.K_TAB and self.multiline:
            self._insert_text("    ")
            return True

        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if not self.multiline:
                return False  # Let parent screen handle Enter as submit
            line = self._lines[self._cursor_row]
            indent = len(line) - len(line.lstrip(" "))
            before = line[: self._cursor_col]
            after = line[self._cursor_col :]
            if before.rstrip().endswith(":"):
                indent += 4
            self._lines[self._cursor_row] = before
            self._lines.insert(self._cursor_row + 1, (" " * indent) + after)
            self._cursor_row += 1
            self._cursor_col = indent
            return True

        if event.unicode and event.unicode.isprintable():
            self._insert_text(event.unicode)
            return True

        return False

    def update(self, dt: float) -> None:
        self._blink_timer = (self._blink_timer + dt) % 1.0

    def draw(self, surface: pygame.Surface) -> None:
        bg = (14, 17, 25)
        border = theme.BORDER_GOLD if self.focused else theme.BORDER_SUBTLE
        border_w = 2 if self.focused else 1
        pygame.draw.rect(surface, bg, self.rect, border_radius=6)
        pygame.draw.rect(surface, border, self.rect, width=border_w, border_radius=6)

        line_h = self._font.get_linesize() + 4
        gutter_w = 40 if self.multiline else 0
        pad_x = 12
        pad_y = 10

        # Auto-scroll vertically so active cursor line is always visible
        visible_rows = max(1, (self.rect.height - 2 * pad_y) // line_h)
        if self._cursor_row < self._scroll_y:
            self._scroll_y = self._cursor_row
        elif self._cursor_row >= self._scroll_y + visible_rows:
            self._scroll_y = self._cursor_row - visible_rows + 1

        if gutter_w:
            pygame.draw.line(
                surface,
                (44, 50, 66),
                (self.rect.left + gutter_w, self.rect.top + 6),
                (self.rect.left + gutter_w, self.rect.bottom - 6),
                1,
            )

        old_clip = surface.get_clip()
        surface.set_clip(self.rect.inflate(-6, -6))

        if len(self._lines) == 1 and self._lines[0] == "" and self.placeholder:
            ph = self._font.render(self.placeholder, True, theme.TEXT_MUTED)
            surface.blit(ph, (self.rect.left + gutter_w + pad_x, self.rect.top + pad_y))
        else:
            for vis_idx in range(visible_rows):
                row_idx = self._scroll_y + vis_idx
                if row_idx >= len(self._lines):
                    break
                y = self.rect.top + pad_y + vis_idx * line_h
                if gutter_w:
                    num = self._font.render(f"{row_idx + 1:2d}", True, (92, 100, 118))
                    surface.blit(num, (self.rect.left + 8, y))
                txt = self._font.render(self._lines[row_idx], True, theme.TEXT_PRIMARY)
                surface.blit(txt, (self.rect.left + gutter_w + pad_x, y))

        # Blinking caret
        if self.focused and self._blink_timer < 0.55:
            vis_row = self._cursor_row - self._scroll_y
            if 0 <= vis_row < visible_rows:
                prefix = self._lines[self._cursor_row][: self._cursor_col]
                cx = self.rect.left + gutter_w + pad_x + self._font.size(prefix)[0]
                cy = self.rect.top + pad_y + vis_row * line_h
                pygame.draw.line(surface, theme.BORDER_GOLD, (cx, cy), (cx, cy + line_h - 4), 2)

        surface.set_clip(old_clip)
