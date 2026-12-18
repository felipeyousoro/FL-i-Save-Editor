from pathlib import Path

import pytest

from fli_editor.savefile import SaveFile

def test_set_level_on_copy(aes_key, tmp_path):
    src = Path(__file__).resolve().parents[2] / "002DAE74-00-gamedata - Copy.bin"
    if not src.is_file() or aes_key is None:
        pytest.skip("local save/key missing")
    from fli_editor import paths

    if paths.pattern_file() is None:
        pytest.skip("pattern missing")
    copy = tmp_path / src.name
    copy.write_bytes(src.read_bytes())
    sf = SaveFile.load(copy, key=aes_key)
    before = dict(sf._life_lv)
    sf.set_life_level("life0000", before["life0000"][1] + 1)
    out = tmp_path / "out.bin"
    sf.save(out=out, reason="level")
    again = SaveFile.load(out, key=aes_key)
    assert again._life_lv["life0000"][1] == before["life0000"][1] + 1
    assert again._life_lv["life0005"][1] == before["life0005"][1]
