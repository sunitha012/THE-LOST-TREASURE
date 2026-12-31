"""Text measurement and word-wrapping helpers for Pygame."""

from __future__ import annotations

import pygame


def wrap_text(text: str, font: pygame.font.Font, max_width: int) -> list[str]:
    """Split `text` into lines that fit within `max_width` pixels.

    Preserves explicit newline characters (`\\n`).
    """
    if max_width <= 0:
        return [text]

    lines: list[str] = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        if not words or paragraph == "":
            lines.append("")
            continue

        current_line = words[0]
        for word in words[1:]:
            candidate = f"{current_line} {word}"
            if font.size(candidate)[0] <= max_width:
                current_line = candidate
            else:
                lines.append(current_line)
                current_line = word
        lines.append(current_line)

    return lines


def draw_wrapped_text(
    surface: pygame.Surface,
    text: str,
    font: pygame.font.Font,
    color: tuple[int, int, int],
    rect: pygame.Rect,
    *,
    line_spacing: int = 8,
    align: str = "left",
) -> int:
    """Render wrapped text inside `rect` and return the final bottom y coordinate."""
    lines = wrap_text(text, font, rect.width)
    line_height = font.get_linesize() + line_spacing
    y = rect.y

    for line in lines:
        if line:
            rendered = font.render(line, True, color)
            if align == "center":
                dest = rendered.get_rect(centerx=rect.centerx, y=y)
            elif align == "right":
                dest = rendered.get_rect(right=rect.right, y=y)
            else:
                dest = rendered.get_rect(x=rect.x, y=y)
            surface.blit(rendered, dest)
        y += line_height

    return y
