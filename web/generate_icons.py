"""Generate crisp gold-and-midnight PWA app icons (192x192 & 512x512)."""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

OUT_DIR = Path(__file__).resolve().parent.parent / "web" / "static" / "icons"


def _draw_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (12, 14, 20, 255))
    d = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2
    r_outer = int(size * 0.42)
    r_mid = int(size * 0.34)
    gold = (212, 175, 95, 255)
    gold_dim = (132, 110, 66, 255)
    sapphire = (76, 136, 210, 255)

    # Rounded background badge
    d.rounded_rectangle(
        (int(size * 0.04), int(size * 0.04), int(size * 0.96), int(size * 0.96)),
        radius=int(size * 0.2),
        fill=(18, 22, 34, 255),
        outline=gold,
        width=max(3, size // 48),
    )

    # Compass rings
    outer_box = (cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer)
    mid_box = (cx - r_mid, cy - r_mid, cx + r_mid, cy + r_mid)
    d.ellipse(outer_box, outline=gold_dim, width=max(2, size // 64))
    d.ellipse(mid_box, outline=gold, width=max(2, size // 72))

    # Four-point compass star
    star_len = int(size * 0.30)
    star_w = int(size * 0.08)
    for angle in (0, 90, 180, 270):
        rad = math.radians(angle)
        tip_x = cx + math.cos(rad) * star_len
        tip_y = cy + math.sin(rad) * star_len
        left_x = cx + math.cos(rad + math.pi / 2) * star_w
        left_y = cy + math.sin(rad + math.pi / 2) * star_w
        right_x = cx + math.cos(rad - math.pi / 2) * star_w
        right_y = cy + math.sin(rad - math.pi / 2) * star_w
        d.polygon([(tip_x, tip_y), (left_x, left_y), (cx, cy)], fill=gold)
        d.polygon([(tip_x, tip_y), (right_x, right_y), (cx, cy)], fill=gold_dim)

    # Central sapphire ("Heart of the Kingdom")
    gem_r = int(size * 0.09)
    d.polygon(
        [(cx, cy - gem_r), (cx + gem_r, cy), (cx, cy + gem_r), (cx - gem_r, cy)],
        fill=sapphire,
        outline=(234, 230, 220, 255),
    )
    return img


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for sz in (192, 512):
        _draw_icon(sz).save(OUT_DIR / f"icon-{sz}.png", "PNG")
        print(f"Generated {OUT_DIR / f'icon-{sz}.png'}")


if __name__ == "__main__":
    main()
