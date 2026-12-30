#!/usr/bin/env python3
"""Generate the compact animated AI Engineer banner used by the profile README."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets" / "banner-ai-engineer.gif"
WIDTH, HEIGHT = 480, 112

BG = (13, 17, 23)
PANEL = (20, 29, 40)
LINE = (55, 70, 86)
WHITE = (241, 245, 248)
MUTED = (190, 202, 212)
CYAN = (0, 229, 255)
VIOLET = (157, 123, 255)
LIME = (124, 255, 107)
AMBER = (255, 209, 102)

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def load_font(filename: str, size: int):
    font_path = FONT_DIR / filename
    if font_path.exists():
        return ImageFont.truetype(str(font_path), size)
    return ImageFont.load_default()


def draw_frame(active_branch: int) -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)

    meta = load_font("DejaVuSansMono.ttf", 6)
    title = load_font("DejaVuSans-Bold.ttf", 27)
    role = load_font("DejaVuSans-Bold.ttf", 18)
    body = load_font("DejaVuSans.ttf", 8)

    draw.rounded_rectangle((1, 1, WIDTH - 2, HEIGHT - 2), radius=7, outline=LINE, width=1)
    draw.line((16, 20, 464, 20), fill=LINE, width=1)
    draw.line((16, 16, 65, 16), fill=CYAN, width=2)
    draw.text((16, 7), "ENGINEERING / APPLIED AI / SYSTEMS", font=meta, fill=CYAN)
    draw.text((464, 7), "CHENNAI", font=meta, fill=MUTED, anchor="ra")

    draw.text((16, 49), "SHRENISH", font=title, fill=WHITE)
    draw.text((18, 70), "AI ENGINEER", font=role, fill=CYAN)
    draw.text((18, 85), "Applied AI  /  Python  /  Full-Stack Systems", font=body, fill=MUTED)
    draw.text((16, 101), "BUILD DELIBERATELY. SHIP USEFUL THINGS.", font=meta, fill=MUTED)

    # A concise system map keeps the technical motif legible at profile width.
    draw.rounded_rectangle((310, 30, 464, 98), radius=5, fill=PANEL, outline=LINE, width=1)
    draw.text((318, 35), "SYSTEM MAP", font=meta, fill=MUTED)

    draw.line((352, 65, 374, 65, 389, 53), fill=LINE, width=1)
    draw.line((352, 65, 374, 65, 389, 78), fill=LINE, width=1)
    draw.line((420, 53, 430, 53, 440, 65), fill=LINE, width=1)
    draw.line((420, 78, 430, 78, 440, 65), fill=LINE, width=1)

    nodes = [
        ("DATA", (318, 58, 352, 72), CYAN),
        ("MODEL", (389, 46, 420, 60), VIOLET),
        ("API", (389, 71, 420, 85), LIME),
        ("APP", (440, 58, 459, 72), AMBER),
    ]
    node_font = load_font("DejaVuSans-Bold.ttf", 6)
    for label, (x1, y1, x2, y2), color in nodes:
        draw.rounded_rectangle((x1, y1, x2, y2), radius=3, fill=BG, outline=color, width=1)
        draw.text(((x1 + x2) // 2, (y1 + y2) // 2), label, font=node_font, fill=WHITE, anchor="mm")

    # The signal dot alternates between the model and API paths.
    pulse_color = CYAN if active_branch == 0 else VIOLET
    pulse_x, pulse_y = (382, 53) if active_branch == 0 else (382, 78)
    draw.ellipse((pulse_x - 2, pulse_y - 2, pulse_x + 2, pulse_y + 2), fill=pulse_color)
    return image.quantize(colors=8, method=Image.Quantize.MEDIANCUT)


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    frames = [draw_frame(0), draw_frame(1)]
    frames[0].save(
        OUTPUT,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=800,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print(f"Generated {OUTPUT} ({OUTPUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
