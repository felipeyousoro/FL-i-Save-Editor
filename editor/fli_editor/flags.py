"""FlagStatus_P skill-panel bytes. Each flag is a u8 0/1, patched in place."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

from . import pattern, paths

SKILL_LEARN = "skillPanelBitFlag"
SKILL_UNLOCK = "skillPanelUnlockBitFlag"


@dataclass
class FlagArrays:
    values: dict[str, list[int]]
    offsets: dict[str, int]


def parse_flag_arrays(gvas: bytes, schema: pattern.Schema) -> FlagArrays:
    cur = pattern.Cursor(gvas)
    pattern.decode_struct(cur, schema, "Header")
    save = schema.structs["SaveData"]
    if save.get("super"):
        pattern.decode_struct(cur, schema, save["super"])
    for name, ptype in save["parameters"].items():
        if name == "m_FlagStatus":
            break
        pattern.decode_value(cur, schema, ptype)
    else:
        raise pattern.PatternError("m_FlagStatus missing")
    st = schema.structs["FlagStatus_P"]
    if st.get("super"):
        pattern.decode_struct(cur, schema, st["super"])
    values: dict[str, list[int]] = {}
    offsets: dict[str, int] = {}
    for param, ptype in st["parameters"].items():
        offsets[param] = cur.i
        values[param] = pattern.decode_value(cur, schema, ptype)
    return FlagArrays(values, offsets)


def load_skill_names() -> list[tuple[str, str]]:
    for root in paths._roots():
        path = root / "reference" / "fli_save_editor" / "skilllist.txt"
        if path.is_file():
            return _parse_skilllist(path)
    return []


def _parse_skilllist(path: Path) -> list[tuple[str, str]]:
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, label = line.split(":", 1)
        out.append((key.strip(), label.strip()))
    return out


def skill_labels(bit_count: int) -> list[str]:
    names = load_skill_names()
    if len(names) == bit_count:
        return [f"{label} ({key})" for key, label in names]
    if bit_count % 14 == 0:
        width = bit_count // 14
        from .fields import LIFE_NAMES

        labels = []
        for i in range(bit_count):
            life = f"life{(i // width) + 1:04d}" if (i // width) + 1 <= 14 else "life"
            labels.append(f"{LIFE_NAMES.get(life, life)} {i % width}")
        return labels
    return [f"Panel {i}" for i in range(bit_count)]


def set_flag_byte(gvas: bytes, array_offset: int, index: int, value: int) -> bytes:
    n = struct.unpack_from("<I", gvas, array_offset)[0]
    if not 0 <= index < n:
        raise ValueError(f"flag index {index} out of range {n}")
    off = array_offset + 4 + index
    return gvas[:off] + bytes((1 if value else 0,)) + gvas[off + 1 :]
