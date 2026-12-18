import struct
from pathlib import Path

import pytest

from fli_editor.fields import AREA_IDS, find_area_status
from fli_editor.savefile import SaveFile

def _name(text: str) -> bytes:
    raw = text.encode("ascii") + b"\x00"
    return struct.pack("<i", len(raw)) + raw

def _area_blob() -> bytes:
    body = struct.pack("<I", len(AREA_IDS))
    for i, area_id in enumerate(AREA_IDS, start=1):
        body += _name(area_id) + bytes((i % 5, (i + 1) % 5)) + struct.pack("<I", 1000 + i)
    return b"pad" + body + b"tail"

def test_find_area_status_synthetic():
    found = find_area_status(_area_blob())
    assert set(found) == set(AREA_IDS)
    off, now, release, points = found["map200000_area001"]
    assert (now, release, points) == (1, 2, 1001)
    assert off > 0

def test_set_area_on_copy(aes_key, tmp_path):
    src = Path(__file__).resolve().parents[2] / "002DAE74-00-gamedata - Copy.bin"
    desktop = Path.home() / "Desktop" / src.name
    if not src.is_file():
        src = desktop
    if not src.is_file() or aes_key is None:
        pytest.skip("local save/key missing")
    from fli_editor import paths

    if paths.pattern_file() is None:
        pytest.skip("pattern missing")
    copy = tmp_path / src.name
    copy.write_bytes(src.read_bytes())
    sf = SaveFile.load(copy, key=aes_key)
    area_id = "map200000_area001"
    before = sf._areas[area_id]
    new_now = 5 if before[1] != 5 else 4
    sf.set_area(area_id, new_now, before[2], before[3])
    out = tmp_path / "out.bin"
    sf.save(out=out, reason="ginormosia")
    again = SaveFile.load(out, key=aes_key)
    assert again._areas[area_id][1:] == (new_now, before[2], before[3])
    assert again._areas["map200000_area002"][1:] == sf._areas["map200000_area002"][1:]
