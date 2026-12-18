from pathlib import Path

import pytest

from fli_editor.savefile import SaveFile, SaveFileError


def _local_save() -> Path | None:
    steam = Path(r"D:\Games\FANTASY LIFE i\Game\Binaries\Win64\SteamData\002DAE74-00-gamedata.bin")
    if steam.is_file():
        return steam
    copy = Path(__file__).resolve().parents[2] / "002DAE74-00-gamedata - Copy.bin"
    return copy if copy.is_file() else None


def test_inventory_stack_roundtrip(aes_key, tmp_path):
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
        with pytest.raises(SaveFileError, match="inventory"):
            sf.set_stock("invConsume", 0, 99)
        return
    stacks = [s for s in sf.stacks() if s["pocket"] == "invConsume" and not s["empty"]]
    assert stacks
    target = stacks[0]
    original = target["stock"]
    others = {
        (s["pocket"], s["index"], s["stock"])
        for s in sf.stacks()
        if s["pocket"] == "invConsume" and s["index"] != target["index"]
    }
    sf.set_stock(target["pocket"], target["index"], original + 1 if original < 65535 else original - 1)
    sf.save(out=copy, reason="test-stock")
    again = SaveFile.load(copy, **kw)
    assert again.inventory is not None
    changed = next(
        s for s in again.stacks() if s["pocket"] == target["pocket"] and s["index"] == target["index"]
    )
    assert changed["stock"] != original
    restored = {
        (s["pocket"], s["index"], s["stock"])
        for s in again.stacks()
        if s["pocket"] == "invConsume" and s["index"] != target["index"]
    }
    assert restored == others
