from pathlib import Path

import pytest

from fli_editor.savefile import SaveFile, SaveFileError


def _local_save() -> Path | None:
    steam = Path(r"D:\Games\FANTASY LIFE i\Game\Binaries\Win64\SteamData\002DAE74-00-gamedata.bin")
    if steam.is_file():
        return steam
    copy = Path(__file__).resolve().parents[2] / "002DAE74-00-gamedata - Copy.bin"
    return copy if copy.is_file() else None


def test_add_item_same_size_or_refuse(aes_key, tmp_path):
    src = _local_save()
    if src is None:
        pytest.skip("local save missing")
    from fli_editor import paths

    if paths.pattern_file() is None:
        pytest.skip("pattern missing")
    exe = Path(r"D:\Games\FANTASY LIFE i\Game\Binaries\Win64\NFL1-Win64-Shipping.exe")
    copy = tmp_path / src.name
    copy.write_bytes(src.read_bytes())
    kw = {"key": aes_key} if aes_key else {}
    if exe.is_file():
        kw["game_exe"] = exe
    if not kw:
        pytest.skip("no key")
    sf = SaveFile.load(copy, **kw)
    if sf.inventory is None:
        pytest.skip("inventory did not parse")
    with pytest.raises(SaveFileError, match="empty slot"):
        sf.add_item("invConsume", "ics01000020", 9)
