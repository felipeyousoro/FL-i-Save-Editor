from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path

from . import container, flags, inventory, pattern, rest, safety
from .fields import (
    AREA_NAMES,
    LIFE_NAMES,
    RECORD_INT_FIELDS,
    find_area_status,
    find_character_name,
    find_life_rank_map,
    find_life_u16_map,
    find_life_u32_map,
)

U16_MAX = 0xFFFF

S32_MAX = 2**31 - 1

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

def _save_field_offset(gvas: bytes, schema: pattern.Schema, field: str) -> int:
    cur = pattern.Cursor(gvas)
    pattern.decode_struct(cur, schema, "Header")
    save = schema.structs["SaveData"]
    if save.get("super"):
        pattern.decode_struct(cur, schema, save["super"])
    for name, ptype in save["parameters"].items():
        if name == field:
            return cur.i
        pattern.decode_value(cur, schema, ptype)
    raise SaveFileError(f"{field} not in SaveData")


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
    inventory: inventory.Inventory | None = None
    flag_arrays: flags.FlagArrays | None = None
    _skill_orig: bytes = b""
    rest_walk: rest.RestWalk | None = None
    _life_lv: dict[str, tuple[int, int]] = field(default_factory=dict)
    _life_exp: dict[str, tuple[int, int]] = field(default_factory=dict)
    _life_rank: dict[str, tuple[int, int]] = field(default_factory=dict)
    _areas: dict[str, tuple[int, int, int, int]] = field(default_factory=dict)

    @classmethod
    def load(
        cls,
        path: Path | str,
        key: bytes | None = None,
        schema: pattern.Schema | None = None,
        *,
        typed_key: str | None = None,
        game_exe: Path | str | None = None,
    ) -> "SaveFile":
        path = Path(path)
        raw = path.read_bytes()
        key = key or container.resolve_key(
            raw,
            typed_key=typed_key,
            game_exe=Path(game_exe) if game_exe else None,
        )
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
        exp = {}
        try:
            lv = find_life_u16_map(gvas)
        except ValueError:
            lv = {}
        try:
            exp = find_life_u32_map(gvas)
        except ValueError:
            exp = {}
        rank = {}
        try:
            rank = find_life_rank_map(gvas)
        except ValueError:
            rank = {}
        areas = {}
        try:
            areas = find_area_status(gvas)
        except ValueError:
            areas = {}
        inv = None
        try:
            inv_start = _save_field_offset(gvas, schema, "m_InventoryStatus")
            inv = inventory.parse_inventory(gvas, inv_start)
        except (pattern.PatternError, SaveFileError, KeyError, struct.error):
            inv = None
        flag_arr = None
        skill_orig = b""
        try:
            flag_arr = flags.parse_flag_arrays(gvas, schema)
            off = flag_arr.offsets[flags.SKILL_LEARN]
            n = struct.unpack_from("<I", gvas, off)[0]
            skill_orig = bytes(flag_arr.values[flags.SKILL_LEARN])
            if len(skill_orig) != n:
                skill_orig = gvas[off + 4 : off + 4 + n]
        except (pattern.PatternError, KeyError, struct.error):
            flag_arr = None
            skill_orig = b""
        rest_walk = None
        if inv is not None:
            try:
                rest_walk = rest.walk_rest(gvas, schema, inv.end)
            except pattern.PatternError:
                rest_walk = None
        return cls(
            path,
            raw,
            key,
            gvas,
            header,
            play,
            schema,
            full,
            False,
            inv,
            flag_arr,
            skill_orig,
            rest_walk,
            lv,
            exp,
            rank,
            areas,
        )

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

    def _money_offset(self) -> int:
        if self.schema is None:
            raise SaveFileError("no schema")
        cur = pattern.Cursor(self.gvas)
        pattern.decode_struct(cur, self.schema, "Header")
        save = self.schema.structs["SaveData"]
        if save.get("super"):
            pattern.decode_struct(cur, self.schema, save["super"])
        params = list(save["parameters"].items())
        pattern.decode_value(cur, self.schema, params[0][1])
        play_t = params[1][1]
        st = self.schema.structs[play_t if isinstance(play_t, str) else play_t]
        if st.get("super"):
            pattern.decode_struct(cur, self.schema, st["super"])
        for param, ptype in st["parameters"].items():
            if param == "Money":
                return cur.i
            pattern.decode_value(cur, self.schema, ptype)
        raise SaveFileError("Money field not in PLAY_DATA_P")

    def _play_cursor_at(self, field: str) -> tuple[pattern.Cursor, object]:
        if self.schema is None:
            raise SaveFileError("no schema")
        cur = pattern.Cursor(self.gvas)
        pattern.decode_struct(cur, self.schema, "Header")
        save = self.schema.structs["SaveData"]
        if save.get("super"):
            pattern.decode_struct(cur, self.schema, save["super"])
        params = list(save["parameters"].items())
        pattern.decode_value(cur, self.schema, params[0][1])
        play_t = params[1][1]
        st = self.schema.structs[play_t if isinstance(play_t, str) else play_t]
        if st.get("super"):
            pattern.decode_struct(cur, self.schema, st["super"])
        for param, ptype in st["parameters"].items():
            if param == field:
                return cur, ptype
            pattern.decode_value(cur, self.schema, ptype)
        raise SaveFileError(f"{field} not in PLAY_DATA_P")

    def _count_cursor_at(self, field: str) -> tuple[pattern.Cursor, object]:
        cur, ptype = self._play_cursor_at("playCountData")
        type_name = ptype if isinstance(ptype, str) else ptype
        st = self.schema.structs[type_name]
        if st.get("super"):
            pattern.decode_struct(cur, self.schema, st["super"])
        for param, ctype in st["parameters"].items():
            if param == field:
                return cur, ctype
            pattern.decode_value(cur, self.schema, ctype)
        raise SaveFileError(f"{field} not in PLAY_DATA_COUNT")

    def records(self) -> list[dict]:
        if self.play is None:
            return []
        counts = self.play.get("playCountData") or {}
        if not isinstance(counts, dict):
            return []
        out = []
        for key, label in RECORD_INT_FIELDS:
            if key not in counts:
                continue
            out.append({"id": key, "name": label, "value": int(counts[key])})
        return out

    def set_record(self, key: str, value: int) -> None:
        if self.play is None:
            raise SaveFileError("PlayData did not parse")
        names = {k for k, _ in RECORD_INT_FIELDS}
        if key not in names:
            raise SaveFileError(f"unknown record {key}")
        value = int(value)
        if not 0 <= value <= 0xFFFFFFFF:
            raise SaveFileError("record out of range")
        cur, ctype = self._count_cursor_at(key)
        type_name = ctype if isinstance(ctype, str) else ctype
        if type_name == "s32":
            if value > S32_MAX:
                raise SaveFileError("record out of s32 range")
            blob = struct.pack("<i", value)
            n = 4
        elif type_name == "u32":
            blob = struct.pack("<I", value)
            n = 4
        else:
            raise SaveFileError(f"{key} is not an int field")
        self.gvas = self.gvas[: cur.i] + blob + self.gvas[cur.i + n :]
        counts = self.play.setdefault("playCountData", {})
        counts[key] = value
        self.dirty = True

    def play_datetimes(self) -> dict[str, int]:
        if self.play is None:
            return {}
        out = {}
        for key in ("startDateTime", "saveDateTime"):
            if key in self.play:
                out[key] = int(self.play[key])
        return out

    @property
    def money(self) -> int:
        if self.play is not None:
            return int(self.play["Money"])
        raise SaveFileError("PlayData did not parse; cannot read gold")

    @money.setter
    def money(self, value: int) -> None:
        value = int(value)
        if not 0 <= value <= S32_MAX:
            raise SaveFileError(f"gold must be 0..{S32_MAX}")
        off = self._money_offset()
        self.gvas = self.gvas[:off] + struct.pack("<i", value) + self.gvas[off + 4 :]
        if self.play is not None:
            self.play["Money"] = value
        self.dirty = True

    def save(self, *, dry_run: bool = False, out: Path | None = None, reason: str = "edit") -> Path | None:
        packed = self.packed_bytes()
        if dry_run:
            return None
        dest = Path(out) if out else self.path
        if dest.resolve() != self.path.resolve():
            dest.write_bytes(packed)
            return dest
        safety.write_save(self.path, packed, self.raw, reason=reason)
        self.raw = packed
        self.dirty = False
        return self.path

    def lives(self) -> list[dict]:
        out = []
        for life_id, (off, level) in self._life_lv.items():
            out.append(
                {
                    "id": life_id,
                    "name": LIFE_NAMES.get(life_id, life_id),
                    "level": level,
                    "offset": off,
                    "exp": self._life_exp.get(life_id, (0, 0))[1],
                    "rank": self._life_rank.get(life_id, (0, 0))[1],
                }
            )
        return out

    def set_life_level(self, life_id: str, level: int) -> None:
        if life_id not in self._life_lv:
            raise SaveFileError(f"unknown life id {life_id}")
        level = int(level)
        if not 0 <= level <= U16_MAX:
            raise SaveFileError(f"level must be 0..{U16_MAX}")
        off, _ = self._life_lv[life_id]
        self.gvas = self.gvas[:off] + struct.pack("<H", level) + self.gvas[off + 2 :]
        self._life_lv[life_id] = (off, level)
        self.dirty = True

    def set_life_exp(self, life_id: str, exp: int) -> None:
        if life_id not in self._life_exp:
            raise SaveFileError(f"unknown life id {life_id}")
        exp = int(exp)
        if not 0 <= exp <= 0xFFFFFFFF:
            raise SaveFileError("exp out of u32 range")
        off, _ = self._life_exp[life_id]
        self.gvas = self.gvas[:off] + struct.pack("<I", exp) + self.gvas[off + 4 :]
        self._life_exp[life_id] = (off, exp)
        self.dirty = True

    def areas(self) -> list[dict]:
        out = []
        for area_id, (off, now, release, points) in self._areas.items():
            out.append(
                {
                    "id": area_id,
                    "name": AREA_NAMES.get(area_id, area_id),
                    "offset": off,
                    "now": now,
                    "release": release,
                    "points": points,
                }
            )
        return out

    def set_area(self, area_id: str, now: int, release: int, points: int) -> None:
        if area_id not in self._areas:
            raise SaveFileError(f"unknown area id {area_id}")
        now = int(now)
        release = int(release)
        points = int(points)
        if not 0 <= now <= 255 or not 0 <= release <= 255:
            raise SaveFileError("area rank must be 0..255")
        if not 0 <= points <= 0xFFFFFFFF:
            raise SaveFileError("area points out of u32 range")
        off, _, _, _ = self._areas[area_id]
        blob = bytes((now, release)) + struct.pack("<I", points)
        self.gvas = self.gvas[:off] + blob + self.gvas[off + 6 :]
        self._areas[area_id] = (off, now, release, points)
        self.dirty = True

    def set_life_rank(self, life_id: str, rank: int) -> None:
        if life_id not in self._life_rank:
            raise SaveFileError(f"unknown life id {life_id}")
        rank = int(rank)
        if not 0 <= rank <= 7:
            raise SaveFileError("rank must be 0..7")
        off, _ = self._life_rank[life_id]
        self.gvas = self.gvas[:off] + bytes([rank]) + self.gvas[off + 1 :]
        self._life_rank[life_id] = (off, rank)
        self.dirty = True

    def _patch_ascii_string(self, payload_off: int, stored_len: int, text: str) -> None:
        encoded = text.encode("ascii") + b"\0"
        if len(encoded) != stored_len:
            raise SaveFileError(f"name must be {stored_len - 1} ASCII characters to keep this save's layout")
        self.gvas = self.gvas[:payload_off] + encoded + self.gvas[payload_off + stored_len :]
        self.dirty = True

    @property
    def character_name(self) -> str:
        return find_character_name(self.gvas)[2]

    @character_name.setter
    def character_name(self, name: str) -> None:
        off, stored_len, _ = find_character_name(self.gvas)
        self._patch_ascii_string(off, stored_len, name)

    @property
    def island_name(self) -> str:
        if self.play is None:
            raise SaveFileError("PlayData did not parse")
        v = self.play.get("islandName")
        if isinstance(v, dict):
            return v.get("content") or ""
        return v or ""

    @island_name.setter
    def island_name(self, name: str) -> None:
        cur, ptype = self._play_cursor_at("islandName")
        start = cur.i
        pattern.decode_value(cur, self.schema, ptype)
        stored_len = cur.i - start - 4
        self._patch_ascii_string(start + 4, stored_len, name)
        if self.play is not None:
            self.play["islandName"] = name

    @property
    def play_time_seconds(self) -> int:
        if self.play is None:
            raise SaveFileError("PlayData did not parse")
        return int(self.play["playTime"])

    @play_time_seconds.setter
    def play_time_seconds(self, value: int) -> None:
        value = int(value)
        if not 0 <= value <= 0xFFFFFFFF:
            raise SaveFileError("play time out of u32 range")
        cur, _ptype = self._play_cursor_at("playTime")
        self.gvas = self.gvas[: cur.i] + struct.pack("<I", value) + self.gvas[cur.i + 4 :]
        self.play["playTime"] = value
        self.dirty = True

    def inventory_categories(self) -> list[str]:
        if self.inventory is None:
            return []
        return [name for name, _kind, _label in inventory.POCKETS if name in self.inventory.pockets]

    def stacks(self) -> list[dict]:
        if self.inventory is None:
            return []
        return inventory.stacks(self.inventory)

    def set_stock(self, category: str, index: int, stock: int) -> None:
        if self.inventory is None:
            raise SaveFileError(
                "inventory layout on this save does not match the parsed pocket layout; stack edits need that slice"
            )
        items = self.inventory.pockets.get(category)
        if items is None:
            raise SaveFileError(f"unknown pocket {category}")
        if not 0 <= index < len(items):
            raise SaveFileError(f"{category} index {index} out of range")
        it = items[index]
        if "stockNum" not in it or "stock_offset" not in it:
            raise SaveFileError(f"{category} items are not stackable")
        stock = int(stock)
        if not 1 <= stock <= 0xFFFF:
            raise SaveFileError("stock must be 1..65535")
        off = it["stock_offset"]
        self.gvas = self.gvas[:off] + struct.pack("<H", stock) + self.gvas[off + 2 :]
        it["stockNum"] = stock
        self.dirty = True

    def add_item(self, category: str, item_id: str, stock: int = 1) -> int:
        if self.inventory is None:
            raise SaveFileError("inventory did not parse")
        items = self.inventory.pockets.get(category)
        if items is None:
            raise SaveFileError(f"unknown pocket {category}")
        want = inventory.name_bytes(item_id)
        for index, it in enumerate(items):
            if not inventory.is_empty_id(it.get("ItemId")):
                continue
            have = inventory.name_bytes(it.get("ItemId"))
            if len(have) != len(want):
                continue
            off = it["item_offset"]
            self.gvas = self.gvas[:off] + want + self.gvas[off + len(have) :]
            it["ItemId"] = item_id
            if "stockNum" in it:
                self.set_stock(category, index, stock)
            else:
                self.dirty = True
            return index
        raise SaveFileError(
            f"{category} has no empty slot whose ItemId field is the same size as {item_id}"
        )

    def skill_bits(self) -> list[int]:
        if self.flag_arrays is None:
            return []
        return [int(v) for v in self.flag_arrays.values.get(flags.SKILL_LEARN, [])]

    def set_skill_bit(self, index: int, learned: bool) -> None:
        if self.flag_arrays is None:
            raise SaveFileError("FlagStatus did not parse")
        off = self.flag_arrays.offsets[flags.SKILL_LEARN]
        self.gvas = flags.set_flag_byte(self.gvas, off, index, 1 if learned else 0)
        bits = self.flag_arrays.values[flags.SKILL_LEARN]
        bits[index] = 1 if learned else 0
        self.dirty = True

    def set_all_skill_bits(self, learned: bool) -> None:
        if self.flag_arrays is None:
            raise SaveFileError("FlagStatus did not parse")
        off = self.flag_arrays.offsets[flags.SKILL_LEARN]
        n = struct.unpack_from("<I", self.gvas, off)[0]
        payload = bytes((1 if learned else 0,) * n)
        self.gvas = self.gvas[: off + 4] + payload + self.gvas[off + 4 + n :]
        self.flag_arrays.values[flags.SKILL_LEARN] = [1 if learned else 0] * n
        self.dirty = True

    def reset_skill_bits(self) -> None:
        if self.flag_arrays is None or not self._skill_orig:
            raise SaveFileError("no skill panel snapshot")
        off = self.flag_arrays.offsets[flags.SKILL_LEARN]
        n = struct.unpack_from("<I", self.gvas, off)[0]
        if len(self._skill_orig) != n:
            raise SaveFileError("skill panel size changed")
        self.gvas = self.gvas[: off + 4] + self._skill_orig + self.gvas[off + 4 + n :]
        self.flag_arrays.values[flags.SKILL_LEARN] = list(self._skill_orig)
        self.dirty = True

    def appearance(self) -> dict[str, str]:
        if self.rest_walk is None or "m_AvatarStatus" not in self.rest_walk.fields or self.schema is None:
            return {}
        start = self.rest_walk.fields["m_AvatarStatus"].start
        found = rest.appearance_offsets(self.gvas, self.schema, start)
        return {k: v for k, (_off, v) in found.items()}

    def set_appearance(self, field: str, value: str) -> None:
        if self.rest_walk is None or "m_AvatarStatus" not in self.rest_walk.fields or self.schema is None:
            raise SaveFileError("appearance did not parse")
        start = self.rest_walk.fields["m_AvatarStatus"].start
        found = rest.appearance_offsets(self.gvas, self.schema, start)
        if field not in found:
            raise SaveFileError(f"unknown appearance field {field}")
        off, old = found[field]
        self.gvas = rest.patch_name(self.gvas, off, old, value)
        self.dirty = True

    def weather(self) -> list[int]:
        if self.rest_walk is None or "m_WeatherStatus" not in self.rest_walk.fields:
            return []
        return [t for _off, t in rest.weather_offsets(self.gvas, self.rest_walk.fields["m_WeatherStatus"].start)]

    def set_weather(self, index: int, weather_type: int) -> None:
        if self.rest_walk is None or "m_WeatherStatus" not in self.rest_walk.fields:
            raise SaveFileError("weather did not parse")
        rows = rest.weather_offsets(self.gvas, self.rest_walk.fields["m_WeatherStatus"].start)
        if not 0 <= index < len(rows):
            raise SaveFileError("weather index out of range")
        weather_type = int(weather_type)
        if not 0 <= weather_type <= 255:
            raise SaveFileError("weather type must be 0..255")
        off, _ = rows[index]
        self.gvas = self.gvas[:off] + bytes((weather_type,)) + self.gvas[off + 1 :]
        self.dirty = True

    def map_events(self) -> list[dict]:
        if self.rest_walk is None or "m_QuestStatus" not in self.rest_walk.fields or self.schema is None:
            return []
        rows = rest.active_event_offsets(self.gvas, self.schema, self.rest_walk.fields["m_QuestStatus"].start)
        return [{"id": key, "offset": off, "count": val} for off, key, val in rows]

    def set_map_event(self, event_id: str, count: int) -> None:
        rows = {row["id"]: row for row in self.map_events()}
        if event_id not in rows:
            raise SaveFileError(f"unknown event {event_id}")
        count = int(count)
        if not -128 <= count <= 127:
            raise SaveFileError("event count out of s8 range")
        off = rows[event_id]["offset"]
        self.gvas = self.gvas[:off] + struct.pack("<b", count) + self.gvas[off + 1 :]
        self.dirty = True

    def recipes(self) -> list[dict]:
        if self.rest_walk is None or "m_RecipeStatus" not in self.rest_walk.fields:
            return []
        info = self.rest_walk.fields["m_RecipeStatus"].value.get("recipeInfoMap") or []
        out = []
        for kv in info:
            flag = kv["value"]["bitFlag"] if isinstance(kv["value"], dict) else kv["value"]
            out.append({"id": kv["key"], "bitFlag": int(flag)})
        return out

    def set_recipe_flag(self, recipe_id: str, bit_flag: int) -> None:
        rows = self.recipes()
        if not any(r["id"] == recipe_id for r in rows):
            raise SaveFileError(f"recipe {recipe_id} is not in recipeInfoMap")
        raise SaveFileError("recipeInfoMap has no stored rows to patch on this save")

    def set_equip_craft(
        self,
        pocket: str,
        index: int,
        *,
        title: int | None = None,
        quality: int | None = None,
        skills: list[str] | None = None,
        adds: list[dict] | None = None,
    ) -> None:
        if self.inventory is None:
            raise SaveFileError("inventory did not parse")
        items = self.inventory.pockets.get(pocket)
        if not items or not 0 <= index < len(items):
            raise SaveFileError("equip slot missing")
        it = items[index]
        if "itemTitle" not in it:
            raise SaveFileError(f"{pocket} is not equipment")
        if title is not None:
            if not 0 <= int(title) <= 255:
                raise SaveFileError("grade out of range")
            off = it["title_offset"]
            self.gvas = self.gvas[:off] + bytes((int(title),)) + self.gvas[off + 1 :]
            it["itemTitle"] = int(title)
        if quality is not None:
            if not 0 <= int(quality) <= 255:
                raise SaveFileError("quality out of range")
            off = it["title_offset"] + 1
            self.gvas = self.gvas[:off] + bytes((int(quality),)) + self.gvas[off + 1 :]
            it["Quality"] = int(quality)
        if adds is not None:
            if len(adds) != len(it["addEquipStatus"]):
                raise SaveFileError("add-status count must stay the same")
            off = it["title_offset"] + 2 + 4
            blob = bytearray()
            for add in adds:
                blob += bytes((int(add["Type"]),)) + struct.pack("<i", int(add["Value"]))
            self.gvas = self.gvas[:off] + bytes(blob) + self.gvas[off + len(blob) :]
            it["addEquipStatus"] = adds
        if skills is not None:
            if len(skills) != len(it["grantSkillId"]):
                raise SaveFileError("skill count must stay the same")
            cur = it["skill_offset"]
            for old, new in zip(it["grantSkillId"], skills):
                encoded_old = inventory.name_bytes(old)
                encoded_new = inventory.name_bytes(new)
                if len(encoded_old) != len(encoded_new):
                    raise SaveFileError(f"skill {new} must be {len(encoded_old) - 4} bytes")
                self.gvas = self.gvas[:cur] + encoded_new + self.gvas[cur + len(encoded_old) :]
                cur += len(encoded_new)
            it["grantSkillId"] = skills
        self.dirty = True

    def island_areas(self) -> list[dict]:
        if self.rest_walk is None or "m_CraftAreaStatus" not in self.rest_walk.fields:
            return []
        craft = self.rest_walk.fields["m_CraftAreaStatus"].value
        out = []
        for list_name, items in craft.items():
            if not isinstance(items, list):
                continue
            for i, area in enumerate(items):
                map_id = area.get("mapId")
                area_id = area.get("AreaID")
                if inventory.is_empty_id(map_id) and inventory.is_empty_id(area_id):
                    continue
                out.append(
                    {
                        "list": list_name,
                        "index": i,
                        "mapId": map_id,
                        "AreaID": area_id,
                        "objects": len(area.get("craftObjStHdlArray") or []),
                    }
                )
        return out

    def island_buddies(self) -> list[dict]:
        if self.rest_walk is None or "m_NpcStatus" not in self.rest_walk.fields:
            return []
        npc = self.rest_walk.fields["m_NpcStatus"].value
        out = []
        for i, friend in enumerate(npc.get("CraftAreaFriendNpcInfo") or []):
            out.append({"index": i, "mapId": friend.get("mapId"), "CommandID": friend.get("CommandID")})
        for i, inhab in enumerate(npc.get("CraftAreaInhabitantInfo") or []):
            quest = inhab.get("questInfo") or {}
            out.append({"index": i, "questId": quest.get("questId"), "kind": "house"})
        return out

    def set_island_area_name(self, list_name: str, index: int, field: str, value: str) -> None:
        if self.rest_walk is None or "m_CraftAreaStatus" not in self.rest_walk.fields:
            raise SaveFileError("island areas did not parse")
        items = self.rest_walk.fields["m_CraftAreaStatus"].value.get(list_name)
        if not items or not 0 <= index < len(items):
            raise SaveFileError("area missing")
        old = items[index].get(field)
        if old is None:
            raise SaveFileError(f"{field} missing")
        start = self.rest_walk.fields["m_CraftAreaStatus"].start
        self.gvas = rest.patch_name(self.gvas, start, str(old), value)
        items[index][field] = value
        self.dirty = True

    def set_buddy_command(self, index: int, command_id: str) -> None:
        if self.rest_walk is None or "m_NpcStatus" not in self.rest_walk.fields:
            raise SaveFileError("npc status did not parse")
        friends = self.rest_walk.fields["m_NpcStatus"].value.get("CraftAreaFriendNpcInfo") or []
        if not 0 <= index < len(friends):
            raise SaveFileError("buddy missing")
        old = friends[index].get("CommandID")
        start = self.rest_walk.fields["m_NpcStatus"].start
        self.gvas = rest.patch_name(self.gvas, start, str(old), command_id)
        friends[index]["CommandID"] = command_id
        self.dirty = True
