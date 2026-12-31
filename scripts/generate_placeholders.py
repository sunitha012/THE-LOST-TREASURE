"""Generate atmospheric placeholder artwork using Pillow.

Every image written into `assets/backgrounds/` can be replaced directly with
final original or AI-generated artwork using the exact same filename and
1280x720 dimensions — no Python code changes required.

Run:
    .\\.venv\\Scripts\\python.exe scripts\\generate_placeholders.py
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

WIDTH, HEIGHT = 1280, 720
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "backgrounds"


def _vertical_gradient(
    top: tuple[int, int, int],
    bottom: tuple[int, int, int],
) -> Image.Image:
    """Create a smooth vertical RGB gradient."""
    img = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(img)
    for y in range(HEIGHT):
        t = y / (HEIGHT - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        draw.line([(0, y), (WIDTH, y)], fill=color)
    return img


def _add_radial_glow(
    base: Image.Image,
    center: tuple[int, int],
    radius: int,
    color: tuple[int, int, int],
    strength: float,
) -> Image.Image:
    """Composite a soft radial light glow over `base`."""
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    cx, cy = center
    steps = 28
    for i in range(steps, 0, -1):
        r = int(radius * (i / steps))
        alpha = int(255 * strength * ((1 - i / steps) ** 1.8) * 0.25)
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*color, alpha))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=18))
    return Image.alpha_composite(base.convert("RGBA"), overlay).convert("RGB")


def _add_vignette(base: Image.Image, intensity: int = 160) -> Image.Image:
    """Darken image corners while keeping the center crisp and luminous."""
    mask = Image.new("L", (WIDTH, HEIGHT), 255)
    dark_overlay = Image.new("RGBA", (WIDTH, HEIGHT), (4, 6, 12, 255))
    draw = ImageDraw.Draw(mask)
    # Start with dark edges (255 - intensity) and open a bright elliptical window in the center.
    edge_alpha = max(0, min(255, 255 - intensity))
    draw.rectangle((0, 0, WIDTH, HEIGHT), fill=edge_alpha)
    cx, cy = WIDTH // 2, HEIGHT // 2
    max_r = int(math.hypot(cx, cy))
    for i in range(40):
        t = i / 39
        rx = int(WIDTH * 0.72 * (1 - 0.55 * t))
        ry = int(HEIGHT * 0.78 * (1 - 0.55 * t))
        val = int(edge_alpha + (255 - edge_alpha) * t)
        draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=val)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=max_r // 12))
    return Image.composite(base.convert("RGBA"), dark_overlay, mask).convert("RGB")


def _stamp_placeholder_tag(img: Image.Image, text: str) -> Image.Image:
    """Add a discreet bottom-right marker noting the image is swappable placeholder art."""
    draw = ImageDraw.Draw(img)
    draw.text((WIDTH - 236, HEIGHT - 28), text, fill=(104, 110, 128))
    return img


def build_menu_bg() -> Image.Image:
    """Create a moonlit Blackwood Manor silhouette placeholder background."""
    img = _vertical_gradient((14, 20, 34), (26, 30, 48))
    img = _add_radial_glow(img, (1085, 138), 320, (175, 198, 240), 0.95)
    img = _add_radial_glow(img, (640, 260), 400, (212, 175, 95), 0.52)

    draw = ImageDraw.Draw(img)

    # Distant rolling hills
    hills = [
        (0, 560), (220, 505), (480, 535), (760, 490), (1040, 530), (WIDTH, 498),
        (WIDTH, HEIGHT), (0, HEIGHT),
    ]
    draw.polygon(hills, fill=(14, 17, 26))

    # Moon disc (positioned clear of the main title text)
    draw.ellipse((1040, 92, 1130, 182), fill=(220, 226, 242))
    draw.ellipse((1064, 90, 1144, 176), fill=(18, 24, 38))

    # Distant manor silhouette (left background)
    manor_color = (9, 11, 18)
    draw.rectangle((140, 425, 390, 560), fill=manor_color)
    draw.polygon([(120, 430), (265, 355), (410, 430)], fill=manor_color)
    draw.rectangle((185, 325, 225, 430), fill=manor_color)
    draw.polygon([(178, 327), (205, 285), (232, 327)], fill=manor_color)
    draw.rectangle((315, 340, 345, 430), fill=manor_color)
    draw.polygon([(308, 342), (330, 310), (352, 342)], fill=manor_color)

    # Warm lit manor windows
    for wx, wy in [(200, 362), (200, 400), (260, 460), (295, 460), (330, 460)]:
        draw.rectangle((wx, wy, wx + 12, wy + 20), fill=(228, 182, 92))

    # Low coastal mist band
    mist = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    md = ImageDraw.Draw(mist)
    md.ellipse((-180, 480, 1460, 740), fill=(130, 146, 180, 40))
    mist = mist.filter(ImageFilter.GaussianBlur(radius=42))
    img = Image.alpha_composite(img.convert("RGBA"), mist).convert("RGB")

    # Subtle compass-rose ring watermark behind menu center
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    cx, cy = WIDTH // 2, 390
    od.ellipse((cx - 260, cy - 260, cx + 260, cy + 260), outline=(212, 175, 95, 44), width=2)
    od.ellipse((cx - 228, cy - 228, cx + 228, cy + 228), outline=(212, 175, 95, 26), width=1)
    for deg in range(0, 360, 30):
        rad = math.radians(deg)
        x1 = cx + math.cos(rad) * 228
        y1 = cy + math.sin(rad) * 228
        x2 = cx + math.cos(rad) * 260
        y2 = cy + math.sin(rad) * 260
        od.line([(x1, y1), (x2, y2)], fill=(212, 175, 95, 42), width=1)
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

    img = _add_vignette(img, intensity=135)
    return _stamp_placeholder_tag(img, "PLACEHOLDER ART (menu_bg)")


def build_intro_bg() -> Image.Image:
    """Create a candlelit desk / antique map placeholder background for Story Intro."""
    img = _vertical_gradient((14, 12, 18), (22, 18, 22))
    img = _add_radial_glow(img, (220, 160), 420, (220, 152, 74), 0.72)
    img = _add_radial_glow(img, (1080, 560), 360, (120, 148, 200), 0.35)

    # Subtle map latitude/longitude grid lines
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for x in range(80, WIDTH, 120):
        od.line([(x, 0), (x, HEIGHT)], fill=(212, 175, 95, 14), width=1)
    for y in range(80, HEIGHT, 120):
        od.line([(0, y), (WIDTH, y)], fill=(212, 175, 95, 14), width=1)
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

    img = _add_vignette(img, intensity=120)
    return _stamp_placeholder_tag(img, "PLACEHOLDER ART (intro_bg)")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    menu_path = OUTPUT_DIR / "menu_bg.png"
    intro_path = OUTPUT_DIR / "intro_bg.png"

    build_menu_bg().save(menu_path, "PNG")
    build_intro_bg().save(intro_path, "PNG")
    print(f"Generated placeholder backgrounds:\n  - {menu_path}\n  - {intro_path}")


if __name__ == "__main__":
    main()
