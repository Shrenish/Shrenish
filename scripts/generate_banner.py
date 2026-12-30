#!/usr/bin/env python3
"""Build the animated, colorful profile banner. Requires Pillow."""

from __future__ import annotations

from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets" / "banner-ai-engineer.gif"
WIDTH, HEIGHT, FRAME_COUNT = 1100, 240, 6

PINK = (255, 91, 180)
VIOLET = (156, 117, 255)
CYAN = (53, 231, 238)
AMBER = (255, 196, 100)
WHITE = (246, 248, 252)
MUTED = (202, 211, 228)
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def load_font(name: str, size: int):
    path = FONT_DIR / name
    if not path.exists():
        raise FileNotFoundError(f"Required DejaVu font not found: {path}")
    return ImageFont.truetype(str(path), size)


F_EYEBROW = load_font("DejaVuSansMono.ttf", 13)
F_NAME = load_font("DejaVuSans-Bold.ttf", 70)
F_ROLE = load_font("DejaVuSans-Bold.ttf", 31)
F_SUB = load_font("DejaVuSans.ttf", 18)
F_MICRO = load_font("DejaVuSansMono.ttf", 11)


def mix(a, b, t):
    return tuple(round(a[i] * (1 - t) + b[i] * t) for i in range(3))


def make_background():
    stops = [
        (0.00, (15, 15, 35)),
        (0.34, (34, 22, 67)),
        (0.68, (12, 54, 73)),
        (1.00, (10, 71, 76)),
    ]
    image = Image.new("RGB", (WIDTH, HEIGHT))
    pixels = image.load()
    for x in range(WIDTH):
        t = x / (WIDTH - 1)
        for index in range(len(stops) - 1):
            if stops[index][0] <= t <= stops[index + 1][0]:
                amount = (t - stops[index][0]) / (stops[index + 1][0] - stops[index][0])
                color = mix(stops[index][1], stops[index + 1][1], amount)
                break
        for y in range(HEIGHT):
            shade = 0.94 + 0.06 * (1 - abs(y - HEIGHT * 0.48) / (HEIGHT * 0.7))
            pixels[x, y] = tuple(round(channel * shade) for channel in color)
    return image


BACKGROUND = make_background()


def render_frame(frame: int):
    image = BACKGROUND.copy().convert("RGBA")
    phase = 2 * pi * frame / FRAME_COUNT

    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    light_sources = [
        (820, 80, 210, (255, 73, 171, 76)),
        (930, 165, 190, (0, 224, 235, 82)),
        (705, 190, 150, (151, 105, 255, 62)),
    ]
    for x, y, radius, color in light_sources:
        glow_draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color)
    image = Image.alpha_composite(image, glow.filter(ImageFilter.GaussianBlur(55)))
    draw = ImageDraw.Draw(image)

    draw.rounded_rectangle((1, 1, WIDTH - 2, HEIGHT - 2), radius=16, outline=(151, 170, 205, 100), width=2)
    draw.line((40, 42, 1060, 42), fill=(196, 208, 229, 58), width=1)
    draw.rounded_rectangle((40, 25, 112, 29), radius=2, fill=PINK)
    draw.rounded_rectangle((116, 25, 160, 29), radius=2, fill=CYAN)
    draw.text((40, 12), "SHRENISH  /  ENGINEERING & APPLIED AI", font=F_EYEBROW, fill=(223, 230, 244, 225))
    draw.text((1060, 12), "BUILD  •  TEST  •  REFINE", font=F_EYEBROW, fill=(222, 229, 242, 205), anchor="ra")

    # The text remains still; only the abstract signal illustration moves.
    draw.text((42, 62), "SHRENISH", font=F_NAME, fill=WHITE)
    draw.rounded_rectangle((44, 148, 254, 153), radius=2, fill=PINK)
    draw.text((42, 160), "AI ENGINEER", font=F_ROLE, fill=CYAN)
    draw.text((44, 202), "SOFTWARE DEVELOPER   /   APPLIED ML   /   FULL-STACK SYSTEMS", font=F_SUB, fill=MUTED)

    center_x, center_y = 842, 136
    for index, (radius_x, radius_y, color, width) in enumerate([
        (188, 76, PINK, 3),
        (150, 93, VIOLET, 3),
        (113, 111, CYAN, 2),
    ]):
        bounds = (
            center_x - radius_x, center_y - radius_y,
            center_x + radius_x, center_y + radius_y,
        )
        start = (frame * 2 + index * 31) % 360
        draw.arc(bounds, start=start, end=start + 285, fill=(*color, 175), width=width)
        angle = 2 * pi * (frame / FRAME_COUNT + index * 0.27)
        px = center_x + radius_x * cos(angle)
        py = center_y + radius_y * sin(angle)
        draw.ellipse((px - 5, py - 5, px + 5, py + 5), fill=(*color, 255), outline=(255, 255, 255, 220), width=1)

    draw.ellipse(
        (center_x - 45, center_y - 45, center_x + 45, center_y + 45),
        fill=(12, 24, 46, 210), outline=(225, 234, 248, 150), width=2,
    )
    draw.ellipse((center_x - 30, center_y - 30, center_x + 30, center_y + 30), outline=(*CYAN, 220), width=3)
    draw.ellipse((center_x - 10, center_y - 10, center_x + 10, center_y + 10), fill=(*PINK, 255))

    for index in range(9):
        angle = 2 * pi * index / 9 + phase * 0.18
        x1 = center_x + 48 * cos(angle)
        y1 = center_y + 48 * sin(angle)
        x2 = center_x + (95 + 12 * sin(phase + index)) * cos(angle)
        y2 = center_y + (70 + 9 * cos(phase + index)) * sin(angle)
        color = [CYAN, VIOLET, PINK, AMBER][index % 4]
        draw.line((x1, y1, x2, y2), fill=(*color, 95), width=2)
        draw.ellipse((x2 - 3, y2 - 3, x2 + 3, y2 + 3), fill=(*color, 230))

    for index, color in enumerate([PINK, VIOLET, CYAN, AMBER]):
        x = 1000 + index * 16
        draw.rounded_rectangle((x, 207, x + 9, 216), radius=3, fill=(*color, 220))
    draw.text(
        (1060, 226), "SYSTEMS / MODELS / PRODUCTS",
        font=F_MICRO, fill=(208, 217, 235, 180), anchor="ra",
    )
    return image.convert("RGB")


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    rgb_frames = [render_frame(index) for index in range(FRAME_COUNT)]
    rgb_frames = [frame.resize((600, 131), Image.Resampling.LANCZOS) for frame in rgb_frames]
    palette = rgb_frames[0].quantize(colors=32, method=Image.Quantize.MEDIANCUT)
    frames = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in rgb_frames]
    frames[0].save(
        OUTPUT,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=220,
        loop=0,
        optimize=True,
        disposal=2,
    )
    check = Image.open(OUTPUT)
    check.verify()
    check = Image.open(OUTPUT)
    if check.size != (600, 131) or check.n_frames != FRAME_COUNT:
        raise RuntimeError(f"Unexpected banner output: {check.size}, {check.n_frames} frames")
    print(f"Generated {OUTPUT} ({OUTPUT.stat().st_size} bytes, {check.n_frames} frames)")


if __name__ == "__main__":
    main()
