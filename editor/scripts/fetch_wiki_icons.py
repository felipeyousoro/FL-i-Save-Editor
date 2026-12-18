"""Download in-game HUD icons from the Fantasy Life wiki (CC-BY-SA)."""

from __future__ import annotations

import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "icons"
WIKI = "https://fantasylife.wiki.gg/wiki/Special:FilePath/"
UA = "FLiSaveEditor/0.1 (icon fetch for offline editor)"

FILES = {
    "brand_new.png": "Life - Brand New (Icon).png",
    "paladin.png": "Life - Paladin (Icon).png",
    "mercenary.png": "Life - Mercenary (Icon).png",
    "hunter.png": "Life - Hunter (Icon).png",
    "magician.png": "Life - Magician (Icon).png",
    "miner.png": "Life - Miner (Icon).png",
    "woodcutter.png": "Life - Woodcutter (Icon).png",
    "angler.png": "Life - Angler (Icon).png",
    "farmer.png": "Life - Farmer (Icon).png",
    "cook.png": "Life - Cook (Icon).png",
    "blacksmith.png": "Life - Blacksmith (Icon).png",
    "carpenter.png": "Life - Carpenter (Icon).png",
    "tailor.png": "Life - Tailor (Icon).png",
    "alchemist.png": "Life - Alchemist (Icon).png",
    "artist.png": "Life - Artist (Icon).png",
    "west_dryridge_desert.png": "Icon - West Dryridge Desert (FLi).png",
    "east_dryridge_desert.png": "Icon - East Dryridge Desert (FLi).png",
    "viridia_plateau.png": "Icon - Viridia Plateau (FLi).png",
    "east_greatgut_plains.png": "Icon - East Greatgut Plains (FLi).png",
    "west_greatgut_plains.png": "Icon - West Greatgut Plains (FLi).png",
    "south_greatgut_plains.png": "Icon - South Greatgut Plains (FLi).png",
    "pettlewing_woods.png": "Icon - Pettlewing Woods (FLi).png",
    "shroomhaven.png": "Icon - Shroomhaven (FLi).png",
    "wingtip_valley.png": "Icon - Wingtip Valley (FLi).png",
    "moltana_wastes.png": "Icon - Moltana Wastes (FLi).png",
    "scorchrock_mountain.png": "Icon - Scorchrock Mountain (FLi).png",
    "crickneck_canyon.png": "Icon - Crickneck Canyon (FLi).png",
    "drakeseye_valley.png": "Icon - Drakeseye Valley (FLi).png",
    "drakesnout_range.png": "Icon - Drakesnout Range (FLi).png",
    "fangshore_isles.png": "Icon - Fangshore Isles (FLi).png",
    "dosh.png": "Currency - Dosh (FLi).png",
    "player.png": "Icon - Parameters (FLi).png",
    "playtime.png": "Icon - Timer (FLi).png",
    "island.png": "Icon - Faraway Island.png",
    "area.png": "Currency - Area Points (FLi).png",
    "gear.png": "Icon - Settings (FLi).png",
    "rank.png": "Currency - Life Star (FLi).png",
    "exp.png": "Status - EXP Up (FLi).png",
    "level.png": "Currency - Life Star (FLi).png",
}

def fetch(name: str, dest: Path) -> None:
    url = WIKI + urllib.parse.quote(name)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
    if len(data) < 100 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"{name} is not a PNG ({len(data)} bytes)")
    dest.write_bytes(data)
    print(f"ok {dest.name} {len(data)}")

def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    failed = 0
    for dest_name, wiki_name in FILES.items():
        dest = OUT / dest_name
        if dest.is_file() and dest.stat().st_size > 100:
            print(f"skip {dest_name}")
            continue
        for attempt in range(5):
            try:
                fetch(wiki_name, dest)
                time.sleep(1.5)
                break
            except Exception as e:
                if "429" in str(e) and attempt < 4:
                    wait = 8 * (attempt + 1)
                    print(f"wait {wait}s {dest_name}: {e}")
                    time.sleep(wait)
                    continue
                failed += 1
                print(f"fail {dest_name}: {e}")
                break
    print(f"done failed={failed}")
    return 1 if failed else 0

if __name__ == "__main__":
    raise SystemExit(main())
