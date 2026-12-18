"""Build assets/banner.png from official Fantasy Life i Steam art."""

from __future__ import annotations

import io
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "banner.png"
UA = "FLiSaveEditor/0.1 (README banner from published Steam assets)"

HERO = (
    "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2993780/"
    "library_hero_2x.jpg"
)
LOGO = (
    "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2993780/"
    "logo.png"
)

LOGO_XY = (90, 40)
TEXT = "Save Editor"
TEXT_GAP = 12
OUTLINE = 6
FONTS = (
    r"C:\Windows\Fonts\ariblk.ttf",
    r"C:\Windows\Fonts\seguibl.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
)


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def _trim(im: Image.Image) -> Image.Image:
    bbox = im.getbbox()
    if bbox is None:
        return im
    return im.crop(bbox)


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in FONTS:
        p = Path(path)
        if p.is_file():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default(size=size)


def _draw_outlined(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, font) -> None:
    x, y = xy
    for dx in range(-OUTLINE, OUTLINE + 1):
        for dy in range(-OUTLINE, OUTLINE + 1):
            if dx * dx + dy * dy > OUTLINE * OUTLINE:
                continue
            if dx == 0 and dy == 0:
                continue
            draw.text((x + dx, y + dy), text, font=font, fill=(24, 48, 72, 255))
    draw.text(xy, text, font=font, fill=(255, 255, 255, 255))


def build() -> Path:
    hero = Image.open(io.BytesIO(_get(HERO))).convert("RGBA")
    logo = _trim(Image.open(io.BytesIO(_get(LOGO))).convert("RGBA"))
    canvas = hero.copy()
    canvas.alpha_composite(logo, LOGO_XY)

    font = _font(96)
    draw = ImageDraw.Draw(canvas)
    bbox = draw.textbbox((0, 0), TEXT, font=font)
    tw = bbox[2] - bbox[0]
    logo_cx = LOGO_XY[0] + logo.width // 2
    text_x = logo_cx - tw // 2 - bbox[0]
    text_y = LOGO_XY[1] + logo.height + TEXT_GAP
    _draw_outlined(draw, (text_x, text_y), TEXT, font)

    rgb = canvas.convert("RGB")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rgb.save(OUT, format="PNG", optimize=True, compress_level=9)
    return OUT


if __name__ == "__main__":
    path = build()
    print(path, path.stat().st_size)
