"""InventoryStatusDataP on current Steam saves.

The 2.2.0 pattern starts the first pocket with Array<u32> count. This file
prefixes consume with a 7-byte None marker and a u16, omits creatorItemShapeId,
and stores equip add-status as Type u8 + Value s32. Edits patch those bytes
in place.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path

from . import pattern, paths

ITEM_MAGIC = 0x189C9D08
CONSUME_PREFIX = b"\x00\x00None\x00"

POCKETS = (
    ("invConsume", "stack", "Consumables"),
    ("invWeapon", "equip", "Weapons"),
    ("invLifeTools", "equip", "Life tools"),
    ("invShield", "equip", "Shields"),
    ("invArmor", "equip", "Armor"),
    ("invCraft", "stack", "Craft objects"),
    ("invKit", "kit", "Kits"),
    ("invMaterial", "stack", "Materials"),
    ("invRecipe", "stack", "Recipes"),
    ("invImportant", "stack", "Key items"),
    ("invMount", "equip", "Mounts"),
    ("invPlantDungeonBranch", "branch", "Strangeling branches"),
    ("invSupportCharaWeapon", "equip", "Buddy weapons"),
    ("invSupportCharaLifeTools", "equip", "Buddy tools"),
    ("invSupportCharaShield", "equip", "Buddy shields"),
    ("invSupportCharaArmor", "equip", "Buddy armor"),
    ("invSupportCharaMount", "equip", "Buddy mounts"),
    ("invInstantCharaWeapon", "equip", "Guest weapons"),
    ("invInstantCharaLifeTools", "equip", "Guest tools"),
    ("invInstantCharaShield", "equip", "Guest shields"),
    ("invInstantCharaArmor", "equip", "Guest armor"),
    ("invInstantCharaMount", "equip", "Guest mounts"),
    ("invPowerUp", "stack", "Boosts"),
)

STACK_POCKETS = {name for name, kind, _ in POCKETS if kind == "stack"}
EQUIP_POCKETS = {name for name, kind, _ in POCKETS if kind == "equip"}


def _read_name(cur: pattern.Cursor) -> str | None:
    ln = struct.unpack_from("<i", cur.data, cur.i)[0]
    if ln == 0:
        cur.i += 4
        return None
    if ln < 0 or ln > 10_000:
        raise pattern.PatternError(f"abnormal FString length {ln} at {cur.i}")
    cur.i += 4
    return cur.take(ln).decode("utf-8")[:-1]


def _write_name(out: bytearray, value: str | None) -> None:
    if value is None:
        out += struct.pack("<i", 0)
        return
    blob = value.encode("utf-8") + b"\0"
    out += struct.pack("<i", len(blob)) + blob


def name_bytes(value: str | None) -> bytes:
    out = bytearray()
    _write_name(out, value)
    return bytes(out)


def _parse_core(cur: pattern.Cursor) -> dict:
    start = cur.i
    magic = struct.unpack("<I", cur.take(4))[0]
    if magic != ITEM_MAGIC:
        raise pattern.PatternError(f"inventory magic {magic:#x} at {start}")
    handle = struct.unpack("<i", cur.take(4))[0]
    item_off = cur.i
    item = _read_name(cur)
    order = struct.unpack("<I", cur.take(4))[0]
    fav = struct.unpack("<I", cur.take(4))[0]
    presented = struct.unpack("<I", cur.take(4))[0]
    aoc = _read_name(cur)
    expired = _read_name(cur)
    return {
        "MAGIC_NUMBER": magic,
        "Handle": handle,
        "ItemId": item,
        "item_offset": item_off,
        "getOrder": order,
        "IsFavorite": fav,
        "isPresented": presented,
        "aocId": aoc,
        "expiredItemId": expired,
        "_start": start,
    }


def _write_core(out: bytearray, item: dict) -> None:
    out += struct.pack("<I", item["MAGIC_NUMBER"])
    out += struct.pack("<i", item["Handle"])
    _write_name(out, item["ItemId"])
    out += struct.pack("<III", item["getOrder"], item["IsFavorite"], item["isPresented"])
    _write_name(out, item["aocId"])
    _write_name(out, item["expiredItemId"])


def _parse_stackable(cur: pattern.Cursor) -> dict:
    item = _parse_core(cur)
    item["stock_offset"] = cur.i
    item["stockNum"] = struct.unpack("<H", cur.take(2))[0]
    item["_end"] = cur.i
    return item


def _write_stackable(out: bytearray, item: dict) -> None:
    _write_core(out, item)
    out += struct.pack("<H", item["stockNum"])


def _parse_equip(cur: pattern.Cursor) -> dict:
    item = _parse_core(cur)
    item["title_offset"] = cur.i
    item["itemTitle"] = cur.take(1)[0]
    item["Quality"] = cur.take(1)[0]
    n_add = struct.unpack("<I", cur.take(4))[0]
    if n_add > 32:
        raise pattern.PatternError(f"addEquipStatus count {n_add} at {cur.i - 4}")
    adds = []
    for _ in range(n_add):
        adds.append({"Type": cur.take(1)[0], "Value": struct.unpack("<i", cur.take(4))[0]})
    item["addEquipStatus"] = adds
    n_sk = struct.unpack("<I", cur.take(4))[0]
    if n_sk > 16:
        raise pattern.PatternError(f"grantSkillId count {n_sk} at {cur.i - 4}")
    item["skill_offset"] = cur.i
    item["grantSkillId"] = [_read_name(cur) for _ in range(n_sk)]
    item["equipped"] = struct.unpack("<H", cur.take(2))[0]
    item["equipAbilityNum"] = struct.unpack("<H", cur.take(2))[0]
    item["equipViewNum"] = struct.unpack("<H", cur.take(2))[0]
    item["licenseItemCraftLv"] = cur.take(1)[0]
    item["isBurying"] = cur.take(1)[0]
    item["ripeningAge"] = struct.unpack("<H", cur.take(2))[0]
    item["creatorSignNo"] = struct.unpack("<H", cur.take(2))[0]
    item["ExEquipItemType"] = cur.take(1)[0]
    item["_end"] = cur.i
    return item


def _write_equip(out: bytearray, item: dict) -> None:
    _write_core(out, item)
    out += bytes((item["itemTitle"], item["Quality"]))
    adds = item["addEquipStatus"]
    out += struct.pack("<I", len(adds))
    for add in adds:
        out += bytes((add["Type"],)) + struct.pack("<i", add["Value"])
    skills = item["grantSkillId"]
    out += struct.pack("<I", len(skills))
    for skill in skills:
        _write_name(out, skill)
    out += struct.pack("<HHH", item["equipped"], item["equipAbilityNum"], item["equipViewNum"])
    out += bytes((item["licenseItemCraftLv"], item["isBurying"]))
    out += struct.pack("<HH", item["ripeningAge"], item["creatorSignNo"])
    out += bytes((item["ExEquipItemType"],))


def _parse_kit(cur: pattern.Cursor) -> dict:
    item = _parse_core(cur)
    item["kitTargetId"] = _read_name(cur)
    item["refCraftObjStHdl"] = struct.unpack("<i", cur.take(4))[0]
    item["price"] = struct.unpack("<i", cur.take(4))[0]
    item["_end"] = cur.i
    return item


def _write_kit(out: bytearray, item: dict) -> None:
    _write_core(out, item)
    _write_name(out, item["kitTargetId"])
    out += struct.pack("<ii", item["refCraftObjStHdl"], item["price"])


def _parse_branch(cur: pattern.Cursor) -> dict:
    item = _parse_core(cur)
    item["unk"] = struct.unpack("<I", cur.take(4))[0]
    item["_end"] = cur.i
    return item


def _write_branch(out: bytearray, item: dict) -> None:
    _write_core(out, item)
    out += struct.pack("<I", item["unk"])


_PARSERS = {
    "stack": (_parse_stackable, _write_stackable),
    "equip": (_parse_equip, _write_equip),
    "kit": (_parse_kit, _write_kit),
    "branch": (_parse_branch, _write_branch),
}


def _counted(cur: pattern.Cursor, parse_one):
    n = struct.unpack("<I", cur.take(4))[0]
    if n > 20_000:
        raise pattern.PatternError(f"inventory array count {n} at {cur.i - 4}")
    return [parse_one(cur) for _ in range(n)]


def _write_counted(out: bytearray, items: list, write_one) -> None:
    out += struct.pack("<I", len(items))
    for item in items:
        write_one(out, item)


def _looks_like_counted_item(data: bytes, i: int) -> bool:
    if i + 8 > len(data):
        return False
    n = struct.unpack_from("<I", data, i)[0]
    magic = struct.unpack_from("<I", data, i + 4)[0]
    return magic == ITEM_MAGIC and 0 < n < 20_000


@dataclass
class Inventory:
    start: int
    end: int
    prefix: bytes
    consume_hint: int
    pockets: dict[str, list] = field(default_factory=dict)
    item_slots: list[int] = field(default_factory=list)
    get_order_count: int = 0

    def slice_bytes(self, gvas: bytes) -> bytes:
        return gvas[self.start : self.end]


def parse_inventory(gvas: bytes, start: int) -> Inventory:
    cur = pattern.Cursor(gvas)
    cur.i = start
    if gvas[cur.i : cur.i + 7] != CONSUME_PREFIX:
        raise pattern.PatternError(f"inventory prefix is not None at {start}")
    cur.i += 7
    hint = struct.unpack("<H", cur.take(2))[0]
    consume: list[dict] = []
    while not _looks_like_counted_item(gvas, cur.i):
        consume.append(_parse_stackable(cur))
        if len(consume) > 5000:
            raise pattern.PatternError("consume pocket did not end")
    inv = Inventory(start=start, end=0, prefix=CONSUME_PREFIX, consume_hint=hint)
    inv.pockets["invConsume"] = consume
    for name, kind, _label in POCKETS:
        if name == "invConsume":
            continue
        if name == "invPlantDungeonBranch":
            n = struct.unpack("<I", cur.take(4))[0]
            inv.item_slots = [struct.unpack("<i", cur.take(4))[0] for _ in range(n)]
            parse_one, _ = _PARSERS[kind]
            inv.pockets[name] = _counted(cur, parse_one)
            inv.get_order_count = struct.unpack("<I", cur.take(4))[0]
            continue
        parse_one, _ = _PARSERS[kind]
        inv.pockets[name] = _counted(cur, parse_one)
    inv.end = cur.i
    encoded = encode_inventory(inv)
    if encoded != gvas[start : inv.end]:
        raise pattern.PatternError("inventory slice does not round-trip")
    return inv


def encode_inventory(inv: Inventory) -> bytes:
    out = bytearray(inv.prefix)
    out += struct.pack("<H", inv.consume_hint)
    for item in inv.pockets["invConsume"]:
        _write_stackable(out, item)
    for name, kind, _label in POCKETS:
        if name == "invConsume":
            continue
        if name == "invPlantDungeonBranch":
            out += struct.pack("<I", len(inv.item_slots))
            for handle in inv.item_slots:
                out += struct.pack("<i", handle)
            _write_counted(out, inv.pockets[name], _write_branch)
            out += struct.pack("<I", inv.get_order_count)
            continue
        _, write_one = _PARSERS[kind]
        _write_counted(out, inv.pockets[name], write_one)
    return bytes(out)


def is_empty_id(item_id: str | None) -> bool:
    return item_id in (None, "None", "")


def stacks(inv: Inventory) -> list[dict]:
    out = []
    for name, kind, label in POCKETS:
        items = inv.pockets.get(name) or []
        for index, item in enumerate(items):
            out.append(
                {
                    "pocket": name,
                    "label": label,
                    "kind": kind,
                    "index": index,
                    "id": item.get("ItemId") or "None",
                    "empty": is_empty_id(item.get("ItemId")),
                    "stock": int(item.get("stockNum", 1)),
                    "stock_offset": item.get("stock_offset"),
                    "item_offset": item.get("item_offset"),
                    "title": item.get("itemTitle"),
                    "quality": item.get("Quality"),
                    "skills": item.get("grantSkillId") or [],
                    "adds": item.get("addEquipStatus") or [],
                    "title_offset": item.get("title_offset"),
                    "skill_offset": item.get("skill_offset"),
                    "handle": item.get("Handle"),
                }
            )
    return out


def load_item_names() -> dict[str, str]:
    names: dict[str, str] = {}
    for root in paths._roots():
        path = root / "reference" / "fli_save_editor" / "itemlist.txt"
        if path.is_file():
            return _parse_itemlist(path)
    return names


def _parse_itemlist(path: Path) -> dict[str, str]:
    names: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            continue
        key, label = line.split(":", 1)
        names[key.strip()] = label.strip()
    return names
