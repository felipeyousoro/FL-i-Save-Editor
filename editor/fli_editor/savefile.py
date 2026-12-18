from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from . import container, pattern
from .fields import find_life_u16_map

class SaveFileError(RuntimeError):
    pass

def _str_field(value) -> str:
    if value is None:
        return ""
    if isinstance(value, dict):
        return value.get("content") or ""
    return str(value)

def parse_header(gvas: bytes, schema: pattern.Schema) -> tuple[dict, int]:
    cur = pattern.Cursor(gvas)
    header = pattern.decode_struct(cur, schema, "Header")
    return header, cur.i

def parse_play_data(gvas: bytes, schema: pattern.Schema) -> tuple[dict, int]:
    """Header + m_HeaderData + m_PlayData. Inventory and later groups may not match this save."""
    cur = pattern.Cursor(gvas)
    pattern.decode_struct(cur, schema, "Header")
    save = schema.structs["SaveData"]
    if save.get("super"):
        pattern.decode_struct(cur, schema, save["super"])
    params = list(save["parameters"].items())
    if params[0][0] != "m_HeaderData" or params[1][0] != "m_PlayData":
        raise SaveFileError("SaveData field order changed")
    pattern.decode_value(cur, schema, params[0][1])
    play = pattern.decode_value(cur, schema, params[1][1])
    return play, cur.i

@dataclass
class SaveFile:
    path: Path
    raw: bytes
    key: bytes
    gvas: bytes
    header: dict
    play: dict | None
    schema: pattern.Schema | None
    full_data: dict | None = None
    dirty: bool = False
    _life_lv: dict[str, tuple[int, int]] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path | str, key: bytes | None = None, schema: pattern.Schema | None = None) -> "SaveFile":
        path = Path(path)
        raw = path.read_bytes()
        key = key or container.resolve_key(raw)
        gvas = container.unpack(raw, key).gvas
        schema = schema or pattern.load_schema()
        header, _ = parse_header(gvas, schema)
        play = None
        try:
            play, _ = parse_play_data(gvas, schema)
        except (pattern.PatternError, KeyError, IndexError):
            play = None
        full = None
        try:
            full = pattern.parse_gvas(gvas, schema)
            if pattern.serialize_gvas(full, schema) != gvas:
                full = None
        except pattern.PatternError:
            full = None
        lv = {}
        try:
            lv = find_life_u16_map(gvas)
        except ValueError:
            lv = {}
        return cls(path, raw, key, gvas, header, play, schema, full, False, lv)

    @property
    def save_game_version(self) -> int:
        return int(self.header["save_game_version"])

    @property
    def engine_version_string(self) -> str:
        named = _str_field(self.header.get("engine_version"))
        if named:
            return named
        h = self.header
        return f"{h.get('engine_major', 0)}.{h.get('engine_minor', 0)}.{h.get('engine_patch', 0)}"

    @property
    def save_class(self) -> str:
        return _str_field(self.header.get("saveDataClassName"))

    def packed_bytes(self) -> bytes:
        return container.pack_keeping_original(self.gvas, self.key, self.raw)
