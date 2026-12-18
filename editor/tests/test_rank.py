from pathlib import Path

import pytest

from fli_editor.savefile import SaveFile

def test_set_rank_on_copy(aes_key, tmp_path):
    src = Path(__file__).resolve().parents[2] / "002DAE74-00-gamedata - Copy.bin"
    if not src.is_file() or aes_key is None:
        pytest.skip("local save/key missing")
    from fli_editor import paths

    if paths.pattern_file() is None:
        pytest.skip("pattern missing")
    copy = tmp_path / src.name
    copy.write_bytes(src.read_bytes())
    sf = SaveFile.load(copy, key=aes_key)
    before = sf._life_rank["life0000"][1]
    new = 2 if before != 2 else 3
    sf.set_life_rank("life0000", new)
    out = tmp_path / "out.bin"
    sf.save(out=out, reason="rank")
    again = SaveFile.load(out, key=aes_key)
    assert again._life_rank["life0000"][1] == new
