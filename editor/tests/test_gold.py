from pathlib import Path

import pytest

from fli_editor.container import unpack
from fli_editor.savefile import SaveFile

def test_set_money_on_copy(aes_key, tmp_path):
    src = Path(__file__).resolve().parents[2] / "002DAE74-00-gamedata - Copy.bin"
    if not src.is_file() or aes_key is None:
        pytest.skip("local save/key missing")
    from fli_editor import paths

    if paths.pattern_file() is None:
        pytest.skip("pattern missing")
    copy = tmp_path / src.name
    copy.write_bytes(src.read_bytes())
    sf = SaveFile.load(copy, key=aes_key)
    before = sf.money
    sf.money = before + 1
    out = tmp_path / "out.bin"
    sf.save(out=out, reason="gold")
    again = SaveFile.load(out, key=aes_key)
    assert again.money == before + 1
    assert unpack(out.read_bytes(), aes_key).gvas != unpack(src.read_bytes(), aes_key).gvas
