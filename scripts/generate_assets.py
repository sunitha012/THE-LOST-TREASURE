"""Generate swappable atmospheric room backgrounds, suspect portraits, prop icons,
and subtle synthesized WAV sound effects using Pillow and Python stdlib (`wave`).

Replacing any generated file with original/AI-generated art or recorded audio
of the same filename requires zero Python code changes.
"""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
BG_DIR = ASSETS / "backgrounds"
CHAR_DIR = ASSETS / "characters"
OBJ_DIR = ASSETS / "objects"
SFX_DIR = ASSETS / "audio" / "sfx"
MUSIC_DIR = ASSETS / "audio" / "music"

W, H = 1280, 720


def _vignette(base: Image.Image, intensity: int = 120) -> Image.Image:
    mask = Image.new("L", base.size, 255)
    dark = Image.new("RGBA", base.size, (4, 6, 12, 255))
    d = ImageDraw.Draw(mask)
    edge = max(0, min(255, 255 - intensity))
    d.rectangle((0, 0, base.width, base.height), fill=edge)
    cx, cy = base.width // 2, base.height // 2
    for i in range(36):
        t = i / 35
        rx = int(base.width * 0.72 * (1 - 0.55 * t))
        ry = int(base.height * 0.78 * (1 - 0.55 * t))
        d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=int(edge + (255 - edge) * t))
    mask = mask.filter(ImageFilter.GaussianBlur(radius=base.width // 20))
    return Image.composite(base.convert("RGBA"), dark, mask).convert("RGB")


def _glow(
    img: Image.Image,
    center: tuple[int, int],
    radius: int,
    color: tuple[int, int, int],
    alpha_scale: float = 0.5,
) -> Image.Image:
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    cx, cy = center
    for i in range(18, 0, -1):
        r = int(radius * (i / 18))
        a = int(255 * alpha_scale * ((1 - i / 18) ** 1.7) * 0.25)
        od.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*color, a))
    ov = ov.filter(ImageFilter.GaussianBlur(radius=16))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def _generate_rooms() -> int:
    BG_DIR.mkdir(parents=True, exist_ok=True)
    palettes = [
        # Ch 1: Mansion Mystery (warm mahogany + slate)
        ((18, 22, 36), (36, 28, 30), (218, 174, 92)),
        ((20, 18, 32), (42, 30, 26), (222, 166, 86)),
        ((14, 20, 30), (28, 28, 36), (175, 198, 228)),
        # Ch 2: Secrets of the Past (archive teal + brass)
        ((14, 24, 30), (24, 34, 38), (206, 178, 108)),
        ((12, 22, 34), (20, 36, 46), (132, 184, 212)),
        ((18, 20, 30), (30, 26, 36), (224, 152, 78)),
        # Ch 3: Three Suspects (dramatic interiors)
        ((24, 16, 22), (38, 24, 28), (218, 146, 94)),
        ((14, 22, 32), (24, 32, 46), (156, 196, 232)),
        ((14, 22, 26), (22, 30, 34), (186, 176, 128)),
        # Ch 4: Hidden Island (coastal sapphire + mist)
        ((10, 26, 38), (18, 42, 52), (120, 204, 210)),
        ((12, 18, 34), (22, 34, 52), (232, 204, 130)),
        ((8, 24, 36), (14, 40, 48), (94, 202, 192)),
        # Ch 5: Final Revelation (obsidian + royal gold/sapphire)
        ((20, 16, 26), (34, 26, 32), (230, 182, 92)),
        ((12, 18, 36), (22, 28, 48), (128, 176, 240)),
        ((18, 14, 28), (26, 22, 42), (238, 196, 98)),
    ]

    for idx, (top, bot, accent) in enumerate(palettes, start=1):
        img = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(img)
        for y in range(H):
            t = y / (H - 1)
            c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            d.line([(0, y), (W, y)], fill=c)

        # Architectural perspective floor & rear wall
        horizon_y = 355 + (idx % 3) * 14
        d.rectangle((0, horizon_y, W, H), fill=(max(6, bot[0] - 8), max(6, bot[1] - 8), max(8, bot[2] - 8)))
        d.line([(0, horizon_y), (W, horizon_y)], fill=(70, 76, 92), width=2)
        for px in range(0, W + 1, 160):
            d.line([(px, horizon_y), (int(W / 2 + (px - W / 2) * 1.65), H)], fill=(50, 56, 72), width=1)

        # Background arched windows / shelves / pillars unique per chapter
        ch = ((idx - 1) // 3) + 1
        if ch in (1, 3):
            for wx in (220, 640, 1060):
                d.rectangle((wx - 70, 120, wx + 70, horizon_y - 24), fill=(12, 16, 26), outline=(82, 86, 104), width=3)
                d.ellipse((wx - 70, 72, wx + 70, 168), fill=(12, 16, 26), outline=(82, 86, 104), width=3)
                d.line([(wx, 74), (wx, horizon_y - 24)], fill=(66, 70, 88), width=2)
                d.line([(wx - 68, 220), (wx + 68, 220)], fill=(66, 70, 88), width=2)
        elif ch == 2:
            for sx in (110, 410, 730, 1010):
                d.rectangle((sx, 110, sx + 170, horizon_y), fill=(18, 22, 30), outline=(74, 82, 98), width=2)
                for sy in range(150, horizon_y - 10, 44):
                    d.line([(sx + 8, sy), (sx + 162, sy)], fill=(64, 70, 86), width=2)
        elif ch == 4:
            # Lighthouse / coastal arch
            d.ellipse((W // 2 - 220, 60, W // 2 + 220, 440), fill=(18, 34, 48), outline=(92, 112, 130), width=3)
            for wy in range(280, horizon_y + 18, 22):
                d.line([(W // 2 - 190, wy), (W // 2 + 190, wy)], fill=(accent[0] // 2, accent[1] // 2, accent[2] // 2), width=2)
        else:
            # Royal stone pillars + glowing central pedestal
            for px in (150, 380, 900, 1130):
                d.rectangle((px - 28, 70, px + 28, horizon_y), fill=(24, 24, 34), outline=(112, 98, 68), width=2)
            d.polygon([(520, horizon_y), (760, horizon_y), (790, 480), (490, 480)], fill=(28, 24, 38), outline=accent)

        img = _glow(img, (260 + (idx * 73) % 720, 210), 340, accent, 0.72)
        img = _glow(img, (980, 430), 260, accent, 0.55)
        img = _vignette(img, intensity=135)

        draw = ImageDraw.Draw(img)
        draw.text((W - 220, H - 24), f"PLACEHOLDER ROOM {idx:02d}", fill=(104, 112, 128))
        img.save(BG_DIR / f"room_{idx:02d}.png", "PNG")
    return len(palettes)


def _generate_portraits() -> int:
    CHAR_DIR.mkdir(parents=True, exist_ok=True)
    specs = [
        ("richard", (64, 36, 38), (214, 168, 92), "R.V."),
        ("eleanor", (30, 48, 68), (168, 206, 232), "E.W."),
        ("victor", (36, 52, 46), (186, 178, 128), "V.H."),
    ]
    for name, coat, accent, initials in specs:
        img = Image.new("RGB", (320, 380), (16, 18, 28))
        img = _glow(img, (160, 140), 150, accent, 0.65)
        d = ImageDraw.Draw(img)
        # Shoulders & coat silhouette
        d.ellipse((35, 228, 285, 440), fill=coat, outline=accent, width=3)
        # Collar V
        d.polygon([(125, 232), (160, 315), (195, 232)], fill=(216, 214, 206))
        # Head silhouette
        d.ellipse((108, 96, 212, 222), fill=(218, 194, 170), outline=(92, 74, 62), width=2)
        # Hair / stylized crown cap per character
        if name == "richard":
            d.pieslice((104, 88, 216, 168), 180, 360, fill=(46, 38, 34))
        elif name == "eleanor":
            d.ellipse((98, 86, 222, 188), fill=(52, 34, 28))
            d.ellipse((112, 110, 208, 224), fill=(224, 202, 180))
        else:
            d.pieslice((104, 88, 216, 168), 180, 360, fill=(116, 116, 120))
            d.pieslice((118, 168, 202, 226), 0, 180, fill=(104, 104, 108))
        # Simple expressive eyes
        d.ellipse((134, 150, 146, 160), fill=(26, 28, 38))
        d.ellipse((174, 150, 186, 160), fill=(26, 28, 38))
        d.line([(144, 192), (176, 192)], fill=(96, 68, 56), width=3)
        # Brass border & tag
        d.rectangle((6, 6, 314, 374), outline=accent, width=3)
        d.text((14, 348), f"{initials}  [PLACEHOLDER]", fill=(154, 160, 176))
        img.save(CHAR_DIR / f"{name}.png", "PNG")
    return len(specs)


def _generate_objects() -> int:
    OBJ_DIR.mkdir(parents=True, exist_ok=True)
    items = [
        ("box", (180, 130), (88, 58, 34), (218, 178, 92)),
        ("letter", (120, 90), (218, 204, 172), (186, 68, 72)),
        ("key", (110, 80), (206, 172, 86), (110, 84, 34)),
        ("map", (140, 100), (194, 172, 124), (112, 84, 52)),
        ("diary", (120, 96), (78, 42, 36), (214, 174, 96)),
        ("clue_doc", (128, 96), (206, 198, 180), (74, 82, 102)),
        ("lens", (110, 90), (138, 188, 214), (212, 175, 95)),
        ("portrait", (120, 145), (56, 46, 38), (212, 175, 95)),
        ("suspect_richard", (120, 150), (64, 36, 38), (214, 168, 92)),
        ("suspect_eleanor", (120, 150), (30, 48, 68), (168, 206, 232)),
        ("suspect_victor", (120, 150), (36, 52, 46), (186, 178, 128)),
    ]
    for key, (iw, ih), fill, accent in items:
        img = Image.new("RGBA", (iw, ih), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        if key == "box":
            d.rounded_rectangle((8, 24, iw - 8, ih - 8), radius=10, fill=(*fill, 240), outline=accent, width=4)
            d.rectangle((8, 44, iw - 8, 56), fill=(*accent, 210))
            for i in range(5):
                dx = 26 + i * 26
                d.rounded_rectangle((dx, 66, dx + 20, 94), radius=4, fill=(24, 28, 38, 255), outline=accent, width=2)
        elif key == "key":
            d.ellipse((14, 20, 52, 58), outline=fill, width=8)
            d.rectangle((48, 36, 98, 44), fill=fill)
            d.rectangle((78, 44, 86, 58), fill=fill)
            d.rectangle((90, 44, 98, 62), fill=fill)
        elif key == "letter":
            d.rounded_rectangle((8, 12, iw - 8, ih - 12), radius=5, fill=(*fill, 245), outline=(120, 102, 74), width=2)
            d.line([(10, 14), (iw // 2, ih // 2 + 4), (iw - 10, 14)], fill=(140, 120, 88), width=2)
            d.ellipse((iw // 2 - 10, ih // 2 - 6, iw // 2 + 10, ih // 2 + 14), fill=accent)
        elif key == "lens":
            d.ellipse((24, 10, 82, 68), fill=(*fill, 150), outline=accent, width=6)
            d.line([(74, 60), (98, 84)], fill=accent, width=8)
        elif key.startswith("suspect_"):
            d.rounded_rectangle((6, 6, iw - 6, ih - 6), radius=12, fill=(18, 22, 32, 232), outline=accent, width=3)
            d.ellipse((24, 78, iw - 24, ih + 16), fill=(*fill, 255), outline=accent, width=2)
            d.ellipse((36, 24, iw - 36, 86), fill=(216, 192, 168, 255), outline=accent, width=2)
        else:
            d.rounded_rectangle((10, 10, iw - 10, ih - 10), radius=8, fill=(*fill, 242), outline=accent, width=3)
            for ly in range(28, ih - 24, 16):
                d.line([(24, ly), (iw - 24, ly)], fill=(accent[0], accent[1], accent[2], 140), width=2)
        img.save(OBJ_DIR / f"{key}.png", "PNG")
    return len(items)


def _write_tone_wav(path: Path, notes: list[tuple[float, float, float]], sample_rate: int = 22050) -> None:
    """Write a soft enveloped sine/triangle tone sequence to a 16-bit mono WAV."""
    samples: list[int] = []
    for freq, duration, volume in notes:
        n = int(sample_rate * duration)
        for i in range(n):
            t = i / sample_rate
            env = min(1.0, i / max(1, int(0.015 * sample_rate))) * max(0.0, 1.0 - (i / n) ** 1.4)
            wave_val = 0.75 * math.sin(2 * math.pi * freq * t) + 0.25 * math.sin(4 * math.pi * freq * t)
            samples.append(int(32767 * volume * env * wave_val))

    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def _generate_audio() -> int:
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)

    _write_tone_wav(SFX_DIR / "click.wav", [(660, 0.045, 0.16)])
    _write_tone_wav(SFX_DIR / "clue.wav", [(523.25, 0.11, 0.20), (659.25, 0.14, 0.22), (783.99, 0.22, 0.18)])
    _write_tone_wav(SFX_DIR / "unlock.wav", [(392.0, 0.09, 0.20), (523.25, 0.11, 0.22), (659.25, 0.12, 0.22), (1046.5, 0.28, 0.18)])
    _write_tone_wav(SFX_DIR / "error.wav", [(220.0, 0.12, 0.20), (174.6, 0.20, 0.22)])
    _write_tone_wav(SFX_DIR / "skip.wav", [(440.0, 0.12, 0.14), (392.0, 0.18, 0.14)])
    _write_tone_wav(SFX_DIR / "complete.wav", [(523.25, 0.12, 0.20), (659.25, 0.12, 0.22), (783.99, 0.14, 0.22), (1046.5, 0.35, 0.24)])

    # Gentle looping mystery ambient drone (D minor chord swell, 6 seconds)
    sr = 22050
    dur = 6.0
    total = int(sr * dur)
    frames = bytearray()
    freqs = (146.83, 220.0, 261.63, 349.23)  # D3, A3, C4, F4
    for i in range(total):
        t = i / sr
        swell = 0.55 + 0.45 * math.sin(2 * math.pi * t / dur - math.pi / 2)
        val = sum(math.sin(2 * math.pi * f * t + idx) for idx, f in enumerate(freqs)) / len(freqs)
        sample = int(32767 * 0.07 * swell * val)
        frames.extend(struct.pack("<h", sample))
    with wave.open(str(MUSIC_DIR / "mystery_ambient.wav"), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))
    return 7


def main() -> None:
    r = _generate_rooms()
    p = _generate_portraits()
    o = _generate_objects()
    a = _generate_audio()
    print(f"Generated assets: {r} rooms, {p} portraits, {o} objects, {a} audio files.")


if __name__ == "__main__":
    main()
