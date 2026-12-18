"""Editor icons: optional PNGs under assets/icons, then drawn glyphs."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

from . import paths

SIZE = 32

LIFE_STYLE: dict[str, tuple[str, str]] = {
    "life0000": ("#64748b", "spark"),
    "life0001": ("#2563eb", "shield"),
    "life0002": ("#dc2626", "sword"),
    "life0003": ("#16a34a", "bow"),
    "life0004": ("#7c3aed", "star"),
    "life0005": ("#a16207", "pick"),
    "life0006": ("#15803d", "axe"),
    "life0007": ("#0284c7", "fish"),
    "life0008": ("#65a30d", "plant"),
    "life0009": ("#ea580c", "pot"),
    "life0010": ("#78716c", "hammer"),
    "life0011": ("#b45309", "saw"),
    "life0012": ("#db2777", "thread"),
    "life0013": ("#059669", "flask"),
    "life0014": ("#c026d3", "palette"),
}

ICON_FILES: dict[str, str] = {
    "life0000": "brand_new.png",
    "life0001": "paladin.png",
    "life0002": "mercenary.png",
    "life0003": "hunter.png",
    "life0004": "magician.png",
    "life0005": "miner.png",
    "life0006": "woodcutter.png",
    "life0007": "angler.png",
    "life0008": "farmer.png",
    "life0009": "cook.png",
    "life0010": "blacksmith.png",
    "life0011": "carpenter.png",
    "life0012": "tailor.png",
    "life0013": "alchemist.png",
    "life0014": "artist.png",
    "name": "player.png",
    "gold": "dosh.png",
    "time": "playtime.png",
    "island": "island.png",
    "area": "area.png",
    "rank": "rank.png",
    "exp": "exp.png",
    "level": "level.png",
    "key": "key.png",
    "folder": "folder.png",
    "steam": "steam.png",
    "gear": "gear.png",
    "backup": "backup.png",
    "map200000_area001": "west_dryridge_desert.png",
    "map200000_area002": "east_dryridge_desert.png",
    "map200000_area003": "viridia_plateau.png",
    "map200000_area004": "east_greatgut_plains.png",
    "map200000_area005": "west_greatgut_plains.png",
    "map200000_area006": "south_greatgut_plains.png",
    "map200000_area007": "pettlewing_woods.png",
    "map200000_area008": "shroomhaven.png",
    "map200000_area009": "wingtip_valley.png",
    "map200000_area010": "moltana_wastes.png",
    "map200000_area011": "scorchrock_mountain.png",
    "map200000_area012": "crickneck_canyon.png",
    "map200000_area013": "drakeseye_valley.png",
    "map200000_area014": "drakesnout_range.png",
    "map200000_area015": "fangshore_isles.png",
}

def icons_dir() -> Path:
    for root in paths._roots():
        candidate = root / "assets" / "icons"
        if candidate.is_dir():
            return candidate
    return paths._roots()[-1] / "assets" / "icons"

def _canvas(fill: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, SIZE - 1, SIZE - 1), radius=8, fill=fill)
    return im, d

def _glyph(d: ImageDraw.ImageDraw, kind: str, ink: str = "#f8fafc") -> None:
    if kind == "spark":
        d.polygon([(16, 4), (19, 13), (28, 16), (19, 19), (16, 28), (13, 19), (4, 16), (13, 13)], fill=ink)
    elif kind == "shield":
        d.polygon([(16, 4), (26, 8), (24, 20), (16, 28), (8, 20), (6, 8)], fill=ink)
    elif kind == "sword":
        d.polygon([(22, 4), (28, 10), (14, 24), (8, 24), (8, 18)], fill=ink)
        d.rectangle((6, 22, 12, 28), fill=ink)
    elif kind == "bow":
        d.arc((6, 4, 26, 28), 200, 340, fill=ink, width=3)
        d.line((16, 5, 16, 27), fill=ink, width=2)
    elif kind == "star":
        d.polygon([(16, 5), (19, 13), (28, 13), (21, 18), (24, 27), (16, 21), (8, 27), (11, 18), (4, 13), (13, 13)], fill=ink)
    elif kind == "pick":
        d.polygon([(6, 8), (26, 8), (22, 14), (18, 14), (18, 28), (14, 28), (14, 14), (10, 14)], fill=ink)
    elif kind == "axe":
        d.polygon([(20, 4), (28, 12), (22, 18), (16, 10)], fill=ink)
        d.line((16, 10, 8, 28), fill=ink, width=3)
    elif kind == "fish":
        d.polygon([(4, 16), (12, 8), (24, 12), (24, 20), (12, 24)], fill=ink)
        d.polygon([(24, 12), (30, 8), (30, 24), (24, 20)], fill=ink)
    elif kind == "plant":
        d.ellipse((10, 4, 22, 18), fill=ink)
        d.rectangle((14, 16, 18, 28), fill=ink)
    elif kind == "pot":
        d.ellipse((6, 10, 26, 28), fill=ink)
        d.rectangle((10, 6, 22, 12), fill=ink)
    elif kind == "hammer":
        d.rectangle((8, 6, 26, 14), fill=ink)
        d.rectangle((14, 14, 18, 28), fill=ink)
    elif kind == "saw":
        d.polygon([(6, 24), (8, 8), (26, 20), (22, 24)], fill=ink)
        d.line((8, 10, 24, 22), fill="#1c1917", width=1)
    elif kind == "thread":
        d.ellipse((8, 6, 24, 22), outline=ink, width=3)
        d.line((16, 22, 16, 28), fill=ink, width=2)
    elif kind == "flask":
        d.polygon([(12, 4), (20, 4), (20, 12), (26, 26), (6, 26), (12, 12)], fill=ink)
    elif kind == "palette":
        d.ellipse((4, 6, 28, 28), fill=ink)
        d.ellipse((10, 12, 16, 18), fill="#1c1917")
    elif kind == "person":
        d.ellipse((10, 4, 22, 16), fill=ink)
        d.pieslice((6, 16, 26, 36), 200, 340, fill=ink)
    elif kind == "coin":
        d.ellipse((4, 4, 28, 28), fill=ink)
        d.ellipse((10, 10, 22, 22), outline="#a16207", width=2)
    elif kind == "island":
        d.ellipse((4, 14, 28, 28), fill=ink)
        d.polygon([(16, 6), (22, 16), (10, 16)], fill="#bbf7d0")
    elif kind == "pin":
        d.ellipse((8, 4, 24, 20), fill=ink)
        d.polygon([(16, 28), (10, 16), (22, 16)], fill=ink)
    elif kind == "clock":
        d.ellipse((4, 4, 28, 28), fill=ink)
        d.line((16, 16, 16, 8), fill="#0f172a", width=2)
        d.line((16, 16, 22, 18), fill="#0f172a", width=2)
    elif kind == "key":
        d.ellipse((6, 6, 18, 18), outline=ink, width=3)
        d.rectangle((16, 10, 28, 14), fill=ink)
    elif kind == "folder":
        d.rectangle((4, 10, 28, 26), fill=ink)
        d.polygon([(4, 10), (12, 10), (14, 6), (22, 6), (22, 10)], fill=ink)
    elif kind == "steam":
        d.ellipse((4, 4, 28, 28), fill=ink)
        d.ellipse((10, 10, 22, 22), fill="#1e3a8a")
    elif kind == "gear":
        d.ellipse((8, 8, 24, 24), outline=ink, width=3)
        d.rectangle((14, 4, 18, 28), fill=ink)
        d.rectangle((4, 14, 28, 18), fill=ink)
    elif kind == "backup":
        d.rectangle((8, 6, 24, 26), fill=ink)
        d.rectangle((12, 4, 20, 8), fill=ink)
        d.line((12, 14, 20, 14), fill="#1c1917", width=2)
        d.line((12, 18, 20, 18), fill="#1c1917", width=2)
    else:
        d.ellipse((8, 8, 24, 24), fill=ink)

def glyph_image(name: str) -> Image.Image:
    if name.startswith("life"):
        fill, kind = LIFE_STYLE.get(name, ("#475569", "spark"))
        im, d = _canvas(fill)
        _glyph(d, kind)
        return im
    table = {
        "name": ("#334155", "person"),
        "gold": ("#ca8a04", "coin"),
        "island": ("#0f766e", "island"),
        "area": ("#b45309", "pin"),
        "time": ("#1d4ed8", "clock"),
        "key": ("#57534e", "key"),
        "folder": ("#2563eb", "folder"),
        "steam": ("#1d4ed8", "steam"),
        "gear": ("#64748b", "gear"),
        "backup": ("#334155", "backup"),
    }
    fill, kind = table.get(name, ("#475569", "spark"))
    im, d = _canvas(fill)
    _glyph(d, kind)
    return im

def _load_png(path: Path) -> Image.Image | None:
    try:
        im = Image.open(path).convert("RGBA")
    except OSError:
        return None
    if im.size != (SIZE, SIZE):
        im = im.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    return im

@lru_cache(maxsize=512)
def image(name: str) -> Image.Image:
    filename = ICON_FILES.get(name, f"{name}.png")
    png = _load_png(icons_dir() / filename)
    if png is not None:
        return png
    return glyph_image(name)
