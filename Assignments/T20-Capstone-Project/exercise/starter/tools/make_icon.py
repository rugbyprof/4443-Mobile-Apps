"""
make_icon.py - draw an app icon and a splash image (Module 19)
==============================================================
`flet build` turns ONE picture, assets/icon.png, into every icon size
every platform needs (dozens of files), and assets/splash.png into the
picture shown while the app starts. This script draws both: a circle in
your colour with up to 3 letters on it.

    python tools/make_icon.py src/assets --text Inv --color "#455A64"
    python tools/make_icon.py src/assets --text H --color teal --splash-text "Habits"

It writes:
    icon.png     1024 x 1024, transparent background, the circle filling it
    splash.png   1024 x 1024, transparent, the circle a little smaller,
                 with --splash-text under it if you give one

Rules every icon should follow (the build adds the platform margins and
masks itself): square, at least 1024 x 1024, transparent background,
nothing important near the edges, readable when it's 48 pixels wide.
A real icon is better drawn by hand (an .svg works too: assets/icon.svg).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFont

SIZE = 1024


def font(size: int) -> ImageFont.ImageFont:
    """Pillow's built-in font, at any size (Pillow 10.1 or later)."""
    return ImageFont.load_default(size=size)


def fit_text(draw: ImageDraw.ImageDraw, text: str, max_width: int, start: int) -> ImageFont.ImageFont:
    """The largest font size (from `start` down) at which `text` fits in max_width."""
    size = start
    while size > 20:
        f = font(size)
        left, _, right, _ = draw.textbbox((0, 0), text, font=f)
        if right - left <= max_width:
            return f
        size -= 8
    return font(size)


def draw_badge(image: Image.Image, text: str, color: str, diameter: int, top: int) -> None:
    draw = ImageDraw.Draw(image)
    left = (SIZE - diameter) // 2
    draw.ellipse((left, top, left + diameter, top + diameter), fill=color)
    if text:
        f = fit_text(draw, text, int(diameter * 0.70), start=int(diameter * 0.55))
        draw.text((SIZE // 2, top + diameter // 2), text, font=f, fill="white", anchor="mm")


def make_icon(text: str, color: str) -> Image.Image:
    image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw_badge(image, text, color, diameter=SIZE, top=0)
    return image


def make_splash(text: str, color: str, caption: str = "") -> Image.Image:
    image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    diameter = 640 if caption else 720
    top = 120 if caption else (SIZE - diameter) // 2
    draw_badge(image, text, color, diameter=diameter, top=top)
    if caption:
        draw = ImageDraw.Draw(image)
        f = fit_text(draw, caption, SIZE - 160, start=110)
        draw.text((SIZE // 2, top + diameter + 120), caption, font=f, fill=color, anchor="mm")
    return image


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Draw icon.png and splash.png for flet build.")
    parser.add_argument("assets", type=Path, help="the app's assets folder, e.g. src/assets")
    parser.add_argument("--text", default="", help="up to 3 letters on the icon, e.g. Inv")
    parser.add_argument("--color", default="#455A64", help="a colour name or #RRGGBB (default #455A64)")
    parser.add_argument("--splash-text", default="", help="words under the circle on the splash")
    args = parser.parse_args(argv)

    if len(args.text) > 3:
        parser.error("--text: at most 3 letters, or nobody can read it on a phone")
    try:
        color = "#%02X%02X%02X" % ImageColor.getrgb(args.color)[:3]
    except ValueError:
        parser.error(f"--color: {args.color!r} isn't a colour")

    args.assets.mkdir(parents=True, exist_ok=True)
    make_icon(args.text, color).save(args.assets / "icon.png")
    make_splash(args.text, color, args.splash_text).save(args.assets / "splash.png")
    print(f"Wrote {args.assets / 'icon.png'} and {args.assets / 'splash.png'} ({color})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
