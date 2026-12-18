from pathlib import Path

import pytest

from fli_editor.savefile import SaveFile, SaveFileError

def test_stock_refuses_unparsed_inventory(aes_key, tmp_path):
    src = Path(__file__).resolve().parents[2] / "002DAE74-00-gamedata - Copy.bin"
    if not src.is_file() or aes_key is None:
        pytest.skip("local save/key missing")
    from fli_editor import paths

    if paths.pattern_file() is None:
        pytest.skip("pattern missing")
    copy = tmp_path / src.name
    copy.write_bytes(src.read_bytes())
    sf = SaveFile.load(copy, key=aes_key)
    with pytest.raises(SaveFileError, match="inventory layout"):
        sf.set_stock("invConsume", 0, 99)
