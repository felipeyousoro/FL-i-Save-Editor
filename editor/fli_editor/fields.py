"""Locate patchable scalars when the full SaveData schema does not roundtrip."""

from __future__ import annotations

import struct

LIFE_IDS = tuple(f"life{i:04d}" for i in range(15))
AREA_IDS = tuple(f"map200000_area{i:03d}" for i in range(1, 16))
AREA_NAMES = {
    "map200000_area001": "West Dryridge Desert",
    "map200000_area002": "East Dryridge Desert",
    "map200000_area003": "Viridia Plateau",
    "map200000_area004": "East Greatgut Plains",
    "map200000_area005": "West Greatgut Plains",
    "map200000_area006": "South Greatgut Plains",
    "map200000_area007": "Pettlewing Woods",
    "map200000_area008": "Shroomhaven",
    "map200000_area009": "Wingtip Valley",
    "map200000_area010": "Moltana Wastes",
    "map200000_area011": "Scorchrock Mountain",
    "map200000_area012": "Crickneck Canyon",
    "map200000_area013": "Drakeseye Valley",
    "map200000_area014": "Drakesnout Range",
    "map200000_area015": "Fangshore Isles",
}
RECORD_INT_FIELDS = (
    ("obstacleReleaseNum", "Obstacles cleared"),
    ("getTamagemonoNum", "Strangelings found"),
    ("tamagemonoReleaseNum", "Strangelings released"),
    ("trustValMaxNum", "Max trust"),
    ("questClearNum", "Quests cleared"),
    ("growUpPlantDungeonNum", "Ginormosia growth"),
    ("joinChallengeTourNum", "Challenge tours"),
    ("developmentRank", "Development rank"),
    ("pickShellNum", "Shells gathered"),
    ("pickBugNum", "Bugs gathered"),
    ("pickEggNum", "Eggs gathered"),
    ("pickGrassAndflowerNum", "Grass and flowers"),
    ("pickMushroomNum", "Mushrooms"),
    ("pickFruitsNum", "Fruit"),
    ("defeatEnemyNum", "Enemies defeated"),
    ("defeatBossNum", "Bosses defeated"),
    ("defeatBossWithMultiPlayNum", "Bosses in multiplayer"),
    ("pickTreeNum", "Trees chopped"),
    ("pickOreNum", "Ore mined"),
    ("pickFishNum", "Fish caught"),
    ("pickVegetableNum", "Vegetables"),
    ("pickBossTreeNum", "Boss trees"),
    ("pickBossOreNum", "Boss ore"),
    ("pickBossFishNum", "Boss fish"),
    ("pickBossVegetableNum", "Boss vegetables"),
    ("harvestingGameNormalClearNum", "Harvesting game"),
    ("sowingSeedsOrWateringNum", "Sowing or watering"),
    ("requestBlacksmithNPCNum", "Blacksmith requests"),
    ("requestNeedleworkerNPCNum", "Tailor requests"),
    ("requestCarpenterNPCNum", "Carpenter requests"),
    ("requestCookNPCNum", "Cook requests"),
    ("requestAlchemistNPCNum", "Alchemist requests"),
    ("requestArtistNPCNum", "Artist requests"),
    ("itemCraftUseAddItemNum", "Craft extra items"),
    ("galleryRevenueNum", "Gallery revenue"),
    ("instantCharaJoinNum", "Instant allies joined"),
)

LIFE_GROUPS = (
    ("Combat", ("life0001", "life0002", "life0003", "life0004")),
    ("Gathering", ("life0005", "life0006", "life0007", "life0008")),
    ("Crafting", ("life0009", "life0010", "life0011", "life0012", "life0013", "life0014")),
    ("Brand New", ("life0000",)),
)

LIFE_NAMES = {
    "life0000": "Brand New",
    "life0001": "Paladin",
    "life0002": "Mercenary",
    "life0003": "Hunter",
    "life0004": "Magician",
    "life0005": "Miner",
    "life0006": "Woodcutter",
    "life0007": "Angler",
    "life0008": "Farmer",
    "life0009": "Cook",
    "life0010": "Blacksmith",
    "life0011": "Carpenter",
    "life0012": "Tailor",
    "life0013": "Alchemist",
    "life0014": "Artist",
}

def _read_ascii_name(gvas: bytes, i: int) -> tuple[str, int] | None:
    if i + 4 > len(gvas):
        return None
    ln = struct.unpack_from("<i", gvas, i)[0]
    if not 2 <= ln <= 64:
        return None
    raw = gvas[i + 4 : i + 4 + ln]
    if len(raw) != ln or raw[-1] != 0:
        return None
    try:
        return raw[:-1].decode("ascii"), i + 4 + ln
    except UnicodeDecodeError:
        return None

def find_life_u16_map(gvas: bytes) -> dict[str, tuple[int, int]]:
    """Offsets of u16 values in Map<Name,u16> whose keys are life0000..life0014 in order."""
    needle = b"\x0f\x00\x00\x00\x09\x00\x00\x00life0000\x00"
    start = 0
    while True:
        at = gvas.find(needle, start)
        if at < 0:
            raise ValueError("life level map not found")
        i = at + 4
        out: dict[str, tuple[int, int]] = {}
        ok = True
        for expect in LIFE_IDS:
            got = _read_ascii_name(gvas, i)
            if got is None or got[0] != expect:
                ok = False
                break
            name, i = got
            if i + 2 > len(gvas):
                ok = False
                break
            out[name] = (i, struct.unpack_from("<H", gvas, i)[0])
            i += 2
        if ok and len(out) == 15:
            return out
        start = at + 1

def find_life_u32_map(gvas: bytes) -> dict[str, tuple[int, int]]:
    needle = b"\x0f\x00\x00\x00\x09\x00\x00\x00life0000\x00"
    start = 0
    while True:
        at = gvas.find(needle, start)
        if at < 0:
            raise ValueError("life exp map not found")
        i = at + 4
        out: dict[str, tuple[int, int]] = {}
        ok = True
        for expect in LIFE_IDS:
            got = _read_ascii_name(gvas, i)
            if got is None or got[0] != expect:
                ok = False
                break
            name, i = got
            if i + 4 > len(gvas):
                ok = False
                break
            out[name] = (i, struct.unpack_from("<I", gvas, i)[0])
            i += 4
        if ok and len(out) == 15:
            return out
        start = at + 1

def find_life_rank_map(gvas: bytes) -> dict[str, tuple[int, int]]:
    needle = b"\x0f\x00\x00\x00\x09\x00\x00\x00life0000\x00"
    start = 0
    while True:
        at = gvas.find(needle, start)
        if at < 0:
            raise ValueError("life rank map not found")
        i = at + 4
        out: dict[str, tuple[int, int]] = {}
        ok = True
        for expect in LIFE_IDS:
            got = _read_ascii_name(gvas, i)
            if got is None or got[0] != expect:
                ok = False
                break
            name, i = got
            if i + 9 > len(gvas):
                ok = False
                break
            rank = gvas[i]
            star = struct.unpack_from("<I", gvas, i + 1)[0]
            skill = struct.unpack_from("<i", gvas, i + 5)[0]
            if star > 10_000 or abs(skill) > 10_000:
                ok = False
                break
            out[name] = (i, rank)
            i += 9
        if ok and len(out) == 15:
            return out
        start = at + 1

def find_area_status(gvas: bytes) -> dict[str, tuple[int, int, int, int]]:
    """Map area id -> (offset of nowAreaRank, current rank, unlocked rank, area points).

    HugeMapAreaStatusP is u8 nowAreaRank, u8 releaseAreaRank, u32 AreaPoint.
    Full SaveData parse stops before m_HugeMapStatusP, so this walks the one
    Map<Name, HugeMapAreaStatusP> whose keys are map200000_area001..015.
    """
    first = AREA_IDS[0].encode("ascii") + b"\x00"
    start = 0
    while True:
        at = gvas.find(first, start)
        if at < 0:
            raise ValueError("ginormosia area map not found")
        if at < 8:
            start = at + 1
            continue
        ln = struct.unpack_from("<i", gvas, at - 4)[0]
        count = struct.unpack_from("<I", gvas, at - 8)[0]
        if ln != len(first) or count != len(AREA_IDS):
            start = at + 1
            continue
        i = at - 4
        out: dict[str, tuple[int, int, int, int]] = {}
        ok = True
        for expect in AREA_IDS:
            got = _read_ascii_name(gvas, i)
            if got is None or got[0] != expect:
                ok = False
                break
            _name, i = got
            if i + 6 > len(gvas):
                ok = False
                break
            now = gvas[i]
            release = gvas[i + 1]
            points = struct.unpack_from("<I", gvas, i + 2)[0]
            out[expect] = (i, now, release, points)
            i += 6
        if ok and len(out) == len(AREA_IDS):
            return out
        start = at + 1

def find_character_name(gvas: bytes) -> tuple[int, int, str]:
    lv_at = gvas.find(b"\x0f\x00\x00\x00\x09\x00\x00\x00life0000\x00")
    if lv_at < 0:
        raise ValueError("life maps not found")
    base = max(0, lv_at - 200)
    window = gvas[base:lv_at]
    best = None
    for i in range(len(window) - 8):
        ln = struct.unpack_from("<i", window, i)[0]
        if not 2 <= ln <= 64:
            continue
        raw = window[i + 4 : i + 4 + ln]
        if len(raw) != ln or raw[-1] != 0:
            continue
        try:
            text = raw[:-1].decode("ascii")
        except UnicodeDecodeError:
            continue
        if not text or text.startswith("life") or text.startswith("para_"):
            continue
        nxt = _read_ascii_name(window, i + 4 + ln) if i + 4 + ln < len(window) else None
        if nxt and nxt[0].startswith("life"):
            best = (base + i + 4, ln, text)
    if best is None:
        raise ValueError("character name not found")
    return best
