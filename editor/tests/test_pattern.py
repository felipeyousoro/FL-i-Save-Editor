from pathlib import Path

import pytest

from fli_editor.container import unpack
from fli_editor.fields import find_life_u16_map
from fli_editor.pattern import PatternError, parse_gvas, parse_pattern_text, serialize_gvas
from fli_editor.savefile import SaveFile

MINI = """
struct Header {
u32 magic;
u32 save_game_version;
u16 engine_major;
u16 engine_minor;
u16 engine_patch;
Str engine_version;
Str saveDataClassName;
};
struct PLAY_DATA_P {
s32 Money;
};
struct SaveData {
PLAY_DATA_P m_PlayData;
};
struct SaveFile {
Header header;
SaveData saveData;
};
"""

def test_mini_schema_roundtrip():
    schema = parse_pattern_text(MINI)
    data = {
        "header": {
            "magic": 0x53415647,
            "save_game_version": 3,
            "engine_major": 5,
            "engine_minor": 4,
            "engine_patch": 4,
            "engine_version": "5.4.4-0+",
            "saveDataClassName": "/Script/DP1Project.SaveData",
        },
        "saveData": {"m_PlayData": {"Money": 14633}},
    }
    blob = serialize_gvas(data, schema)
    back = parse_gvas(blob, schema)
    assert back["header"]["save_game_version"] == 3
    assert back["saveData"]["m_PlayData"]["Money"] == 14633
    assert serialize_gvas(back, schema) == blob

def test_local_save_header_and_play(aes_key):
    save = Path(__file__).resolve().parents[2] / "002DAE74-00-gamedata - Copy.bin"
    if not save.is_file():
        pytest.skip("example save not on disk")
    from fli_editor import paths

    if paths.pattern_file() is None:
        pytest.skip("pattern file not present")
    key = aes_key
    if key is None:
        pytest.skip("no key")
    sf = SaveFile.load(save, key=key)
    assert sf.save_game_version == 3
    assert sf.header["engine_major"] == 5
    assert sf.header["engine_minor"] == 4
    assert sf.header["engine_patch"] == 4
    assert "/Script/DP1Project.SaveData" in sf.save_class
    assert sf.play is not None
    assert sf.play["Money"] == 205173
    lv = find_life_u16_map(sf.gvas)
    assert lv["life0000"][1] == 3
    assert len(lv) == 15
    with pytest.raises(PatternError):
        parse_gvas(sf.gvas)
    assert sf.full_data is None
