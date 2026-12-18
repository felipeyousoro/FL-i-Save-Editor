from pathlib import Path

import pytest

from fli_editor.savefile import SaveFile


def test_island_areas_and_buddies(aes_key, tmp_path):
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
    areas = sf.island_areas()
    assert areas
    area = areas[0]
    sf.set_island_area_name(area["list"], area["index"], "mapId", area["mapId"])
    buddies = [b for b in sf.island_buddies() if "CommandID" in b]
    assert buddies
    sf.set_buddy_command(buddies[0]["index"], buddies[0]["CommandID"])
