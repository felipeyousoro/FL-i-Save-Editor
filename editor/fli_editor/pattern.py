"""Native SaveData (un)serializer driven by a community-style struct pattern file.

The pattern file itself is not in git. Point FLI_PATTERN at it or place it in
reference/pattern/fli_sav_pattern.txt.
"""

from __future__ import annotations

import struct
from pathlib import Path

from . import paths

SCALARS = {
    "u8": ("<B", 1),
    "ENum": ("<B", 1),
    "u16": ("<H", 2),
    "u32": ("<I", 4),
    "u64": ("<Q", 8),
    "s8": ("<b", 1),
    "s16": ("<h", 2),
    "s32": ("<i", 4),
    "s64": ("<q", 8),
    "float": ("<f", 4),
    "double": ("<d", 8),
}
VECTORS = {
    "FVector4": "<dddd",
    "Vector4": "<dddd",
    "FVector3": "<ddd",
    "Vector3": "<ddd",
    "FVector": "<ddd",
    "Vector": "<ddd",
    "FRotator": "<ddd",
    "Rotator": "<ddd",
    "IntVector": "<iii",
    "FVector2D": "<dd",
    "Vector2D": "<dd",
}
STRING_TYPES = ("FString", "Str", "FName", "Name")
MAP_TYPES = ("TMap", "Map")
ARRAY_TYPES = ("TArray", "Array", "TSet", "Set")

class PatternError(ValueError):
    pass

class Schema:
    def __init__(self) -> None:
        self.structs: dict = {}
        self.enums: dict = {}

def load_schema(path: Path | None = None) -> Schema:
    path = path or paths.pattern_file()
    if path is None:
        raise PatternError(
            "save pattern file missing; set FLI_PATTERN or add reference/pattern/fli_sav_pattern.txt"
        )
    return parse_pattern_text(path.read_text(encoding="utf-8", errors="replace"))

def parse_pattern_text(text: str) -> Schema:
    schema = Schema()
    current_struct = ""
    current_enum = ""
    skip = False
    batch_comment = False
    for raw_line in text.splitlines():
        line = raw_line
        stripped = line.lstrip()
        if batch_comment:
            if "*/" in line:
                batch_comment = False
            continue
        if line.startswith("/*"):
            if "*/" not in line:
                batch_comment = True
            continue
        if not stripped or stripped.startswith("//") or stripped.startswith("import") or stripped.startswith("#pragma"):
            continue
        if line.startswith("#define"):
            parts = line.strip().split()
            if len(parts) >= 3:
                _, target, source = parts[0], parts[1], parts[2]
                schema.structs[target] = schema.structs.get(source, {})
            continue
        if line.startswith("enum"):
            left, right = line.split(":", 1)
            current_enum = left[left.find("enum ") + 5 :].strip()
            enum_type = right[: right.find("{")].strip()
            schema.enums[current_enum] = {"type": enum_type, "entries": {}}
            current_struct = ""
            continue
        if line.startswith("struct"):
            skip = False
            current_enum = ""
            super_name = None
            if ":" in line:
                tmp1, tmp2 = line.split(":", 1)
                current_struct = tmp1[tmp1.find("struct ") + 6 :].strip()
                super_name = tmp2[: tmp2.find("{")].strip() if "{" in tmp2 else tmp2.strip()
            else:
                current_struct = line[line.find("struct ") + 6 : line.find("{")].strip() if "{" in line else line[line.find("struct ") + 6 :].strip()
            inners = []
            if "<" in current_struct:
                inners = [p.strip() for p in current_struct[current_struct.find("<") + 1 : current_struct.find(">")].split(",")]
                current_struct = current_struct[: current_struct.find("<")]
            schema.structs[current_struct] = {"super": super_name or None, "parameters": {}}
            if inners:
                schema.structs[current_struct]["generic_types"] = inners
            continue
        if "};" in line:
            current_struct = ""
            current_enum = ""
            skip = False
            continue
        if line.startswith("if "):
            skip = True
            if current_struct:
                schema.structs[current_struct] = {}
            continue
        if skip:
            continue
        if current_struct:
            if not schema.structs.get(current_struct) or "parameters" not in schema.structs[current_struct]:
                continue
            no_comment = line.split(";")[0]
            bits = no_comment.split()
            if len(bits) < 2:
                continue
            parameter = bits[-1]
            types = "".join(bits[:-1])
            if "<" in types:
                main_type = types[: types.find("<")]
                sub_types = [s.strip() for s in types[types.find("<") + 1 : types.find(">")].split(",")]
                schema.structs[current_struct]["parameters"][parameter] = (main_type, sub_types)
            else:
                schema.structs[current_struct]["parameters"][parameter] = types
        elif current_enum:
            if " = " in line:
                name, value = line.split(" = ", 1)
                value = value.split(",")[0].strip()
                schema.enums[current_enum]["entries"][name.strip()] = value
    return schema

def _repeat_of(param: str) -> tuple[str, int]:
    if "[" in param and param.endswith("]"):
        inner = param.split("[", 1)[1][:-1]
        if inner.startswith("0x"):
            return param, int(inner, 16)
        if inner.isdigit():
            return param, int(inner)
    return param, 1

class Cursor:
    def __init__(self, data: bytes) -> None:
        self.data = data
        self.i = 0

    def take(self, n: int) -> bytes:
        chunk = self.data[self.i : self.i + n]
        if len(chunk) != n:
            raise PatternError(f"truncated at {self.i}, needed {n}")
        self.i += n
        return chunk

def decode_value(cur: Cursor, schema: Schema, type_name) -> object:
    subtypes = None
    if isinstance(type_name, tuple):
        type_name, subtypes = type_name
        subtypes = [s.strip() for s in subtypes]
    if type_name in MAP_TYPES:
        length = struct.unpack("<I", cur.take(4))[0]
        out = []
        for _ in range(length):
            k = decode_value(cur, schema, subtypes[0])
            v = decode_value(cur, schema, subtypes[1])
            out.append({"key": k, "value": v})
        return out
    if type_name in ARRAY_TYPES:
        length = struct.unpack("<I", cur.take(4))[0]
        return [decode_value(cur, schema, subtypes[0]) for _ in range(length)]
    if type_name in SCALARS:
        fmt, n = SCALARS[type_name]
        return struct.unpack(fmt, cur.take(n))[0]
    if type_name in ("u128", "s128"):
        fmt = "<QQ" if type_name == "u128" else "<qq"
        lo, hi = struct.unpack(fmt, cur.take(16))
        return lo | (hi << 64)
    if type_name in VECTORS:
        fmt = VECTORS[type_name]
        n = struct.calcsize(fmt)
        return list(struct.unpack(fmt, cur.take(n)))
    if type_name in STRING_TYPES:
        length = struct.unpack("<i", cur.take(4))[0]
        if length < 0:
            n = -2 * length
            raw = cur.take(n)
            return {"content": raw.decode("utf-16-le", errors="strict")[:-1], "type": "utf-16-le"}
        if length == 0:
            return None
        if length > 10_000:
            raise PatternError(f"abnormal FString length {length} at {cur.i - 4}")
        raw = cur.take(length)
        try:
            return raw.decode("utf-8")[:-1]
        except UnicodeDecodeError as e:
            raise PatternError(f"FString is not UTF-8 at {cur.i - length}: {e}") from e
    if type_name in schema.structs and schema.structs[type_name]:
        return decode_struct(cur, schema, type_name)
    if type_name in schema.enums:
        return decode_value(cur, schema, schema.enums[type_name]["type"])
    raise PatternError(f"unknown type {type_name} at {cur.i}")

def decode_struct(cur: Cursor, schema: Schema, struct_name: str) -> dict:
    st = schema.structs[struct_name]
    if not st or "parameters" not in st:
        raise PatternError(f"struct {struct_name} has no layout")
    out: dict = {}
    if st.get("super"):
        out.update(decode_struct(cur, schema, st["super"]))
    for param, ptype in st["parameters"].items():
        _, repeat = _repeat_of(param)
        name = param
        for i in range(repeat):
            out[name] = decode_value(cur, schema, ptype)
            name = param + f"_{i + 1}"
    return out

def encode_value(value, schema: Schema, type_name, out: bytearray) -> None:
    subtypes = None
    if isinstance(type_name, tuple):
        type_name, subtypes = type_name
        subtypes = [s.strip() for s in subtypes]
    if type_name in MAP_TYPES:
        out += struct.pack("<I", len(value))
        for kv in value:
            encode_value(kv["key"], schema, subtypes[0], out)
            encode_value(kv["value"], schema, subtypes[1], out)
        return
    if type_name in ARRAY_TYPES:
        out += struct.pack("<I", len(value))
        for v in value:
            encode_value(v, schema, subtypes[0], out)
        return
    if type_name in SCALARS:
        fmt, _ = SCALARS[type_name]
        out += struct.pack(fmt, value)
        return
    if type_name in ("u128", "s128"):
        fmt = "<QQ" if type_name == "u128" else "<qq"
        out += struct.pack(fmt, value & 0xFFFFFFFFFFFFFFFF, value >> 64)
        return
    if type_name in VECTORS:
        out += struct.pack(VECTORS[type_name], *value)
        return
    if type_name in STRING_TYPES:
        if value is None:
            out += struct.pack("<i", 0)
        elif isinstance(value, dict):
            s = value["content"] + "\0"
            out += struct.pack("<i", -len(s)) + s.encode("utf-16-le")
        else:
            b = value.encode("utf-8") + b"\0"
            out += struct.pack("<i", len(b)) + b
        return
    if type_name in schema.structs and schema.structs[type_name]:
        encode_struct(value, schema, type_name, out)
        return
    if type_name in schema.enums:
        encode_value(value, schema, schema.enums[type_name]["type"], out)
        return
    raise PatternError(f"unknown type {type_name}")

def encode_struct(value: dict, schema: Schema, struct_name: str, out: bytearray) -> None:
    st = schema.structs[struct_name]
    if st.get("super"):
        encode_struct(value, schema, st["super"], out)
    for param, ptype in st["parameters"].items():
        _, repeat = _repeat_of(param)
        name = param
        for i in range(repeat):
            encode_value(value[name], schema, ptype, out)
            name = param + f"_{i + 1}"

def parse_gvas(gvas: bytes, schema: Schema | None = None) -> dict:
    schema = schema or load_schema()
    cur = Cursor(gvas)
    data = decode_struct(cur, schema, "SaveFile")
    if cur.i != len(gvas):
        raise PatternError(f"parser stopped at {cur.i} of {len(gvas)} bytes")
    return data

def serialize_gvas(data: dict, schema: Schema | None = None) -> bytes:
    schema = schema or load_schema()
    out = bytearray()
    encode_struct(data, schema, "SaveFile", out)
    return bytes(out)
