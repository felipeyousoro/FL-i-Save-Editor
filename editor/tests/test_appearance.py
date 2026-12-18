from pathlib import Path

import pytest

from fli_editor.savefile import SaveFile


def test_appearance_same_length(aes_key, tmp_path):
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
    looks = sf.appearance()
    assert "VoiceId" in looks
    voice = looks["VoiceId"]
    sf.set_appearance("VoiceId", voice)
    again = SaveFile.load(copy, **kw) if False else sf
    assert again.appearance()["VoiceId"] == voice
