"""SaveData groups after inventory. Each group is kept only when encode matches."""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

from . import pattern

APPEARANCE_NAMES = (
    "BodyModelId",
    "BodyId",
    "HairModelId",
    "HeadModelId",
    "FaceColorId",
    "HairColorId",
    "EyeColorId",
    "EyeBrowPartsId",
    "EyePartsId",
    "NosePartsId",
    "MouthPartsId",
    "EarPartsId",
    "OptionPartsId",
    "VoiceId",
)


@dataclass
class RestField:
    name: str
    start: int
    end: int
    value: object
    type_name: object


@dataclass
class RestWalk:
    fields: dict[str, RestField] = field(default_factory=dict)


def walk_rest(gvas: bytes, schema: pattern.Schema, inventory_end: int) -> RestWalk:
    cur = pattern.Cursor(gvas)
    pattern.decode_struct(cur, schema, "Header")
    save = schema.structs["SaveData"]
    if save.get("super"):
        pattern.decode_struct(cur, schema, save["super"])
    out = RestWalk()
    passed_inv = False
    for name, ptype in save["parameters"].items():
        if name == "m_InventoryStatus":
            cur.i = inventory_end
            passed_inv = True
            continue
        if not passed_inv:
            pattern.decode_value(cur, schema, ptype)
            continue
        start = cur.i
        try:
            value = pattern.decode_value(cur, schema, ptype)
            encoded = bytearray()
            pattern.encode_value(value, schema, ptype, encoded)
            if bytes(encoded) != gvas[start : cur.i]:
                break
            out.fields[name] = RestField(name, start, cur.i, value, ptype)
        except pattern.PatternError:
            break
    return out


def iter_named_strings(value, path=""):
    if isinstance(value, dict):
        for key, inner in value.items():
            yield from iter_named_strings(inner, f"{path}.{key}" if path else str(key))
    elif isinstance(value, list):
        for i, inner in enumerate(value):
            yield from iter_named_strings(inner, f"{path}[{i}]")
    elif isinstance(value, str) and path:
        yield path, value


def appearance_offsets(gvas: bytes, schema: pattern.Schema, avatar_start: int) -> dict[str, tuple[int, str]]:
    cur = pattern.Cursor(gvas)
    cur.i = avatar_start
    pattern.decode_value(cur, schema, "u32")
    n = struct.unpack("<I", cur.take(4))[0]
    if n < 1:
        raise pattern.PatternError("no player avatar")
    pattern.decode_value(cur, schema, "AvatarStatusHandle")
    st = schema.structs["AvatarStatusBodyParam"]
    out: dict[str, tuple[int, str]] = {}
    for param, ptype in st["parameters"].items():
        start = cur.i
        value = pattern.decode_value(cur, schema, ptype)
        if param in APPEARANCE_NAMES:
            out[param] = (start, value if isinstance(value, str) else str(value))
    return out


def weather_offsets(gvas: bytes, weather_start: int) -> list[tuple[int, int]]:
    cur = pattern.Cursor(gvas)
    cur.i = weather_start
    struct.unpack("<I", cur.take(4))
    n = struct.unpack("<I", cur.take(4))[0]
    out = []
    for _ in range(n):
        out.append((cur.i, cur.take(1)[0]))
    return out


def active_event_offsets(gvas: bytes, schema: pattern.Schema, quest_start: int) -> list[tuple[int, str, int]]:
    cur = pattern.Cursor(gvas)
    cur.i = quest_start
    st = schema.structs["QuestStatusP"]
    if st.get("super"):
        pattern.decode_struct(cur, schema, st["super"])
    for param, ptype in st["parameters"].items():
        if param == "ActiveEventInfo":
            n = struct.unpack("<I", cur.take(4))[0]
            rows = []
            for _ in range(n):
                key = pattern.decode_value(cur, schema, "Name")
                off = cur.i
                val = struct.unpack("<b", cur.take(1))[0]
                rows.append((off, key, val))
            return rows
        pattern.decode_value(cur, schema, ptype)
    raise pattern.PatternError("ActiveEventInfo missing")


def patch_name(gvas: bytes, start: int, old: str, new: str) -> bytes:
    blob_old = old.encode("utf-8") + b"\0"
    blob_new = new.encode("utf-8") + b"\0"
    if len(blob_old) != len(blob_new):
        raise ValueError("name must keep the stored length")
    prefix = struct.pack("<i", len(blob_old))
    off = gvas.find(prefix + blob_old, start)
    if off < 0:
        raise ValueError("name bytes not found")
    return gvas[: off + 4] + blob_new + gvas[off + 4 + len(blob_old) :]
