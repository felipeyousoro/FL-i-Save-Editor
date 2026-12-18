from pathlib import Path

import pytest

from fli_editor.savefile import SaveFile


def test_skill_bit_toggle(aes_key, tmp_path):
    src = Path(r"D:\Games\FANTASY LIFE i\Game\Binaries\Win64\SteamData\002DAE74-00-gamedata.bin")
    if not src.is_file():
        pytest.skip("local save missing")
    exe = Path(r"D:\Games\FANTASY LIFE i\Game\Binaries\Win64\NFL1-Win64-Shipping.exe")
    copy = tmp_path / src.name
    copy.write_bytes(src.read_bytes())
    kw = {"key": aes_key} if aes_key else {}
    if exe.is_file():
        kw["game_exe"] = exe
    if not kw:
        pytest.skip("no key")
    sf = SaveFile.load(copy, **kw)
    bits = sf.skill_bits()
    assert len(bits) == 2048
    sf.set_skill_bit(0, True)
    assert sf.skill_bits()[0] == 1
    sf.reset_skill_bits()
    assert sf.skill_bits()[0] == bits[0]
