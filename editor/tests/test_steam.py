from pathlib import Path

from fli_editor.steam import is_gamedata_save, parse_vdf, shipping_exe_from_hint

def test_parse_vdf_nested():
    text = '"libraryfolders"\n{\n\t"0"\n\t{\n\t\t"path"\t\t"C:\\\\Steam"\n\t}\n}\n'
    data = parse_vdf(text)
    assert data["libraryfolders"]["0"]["path"] == r"C:\Steam"

def test_shipping_exe_from_hint(tmp_path):
    exe = tmp_path / "Game" / "Binaries" / "Win64" / "NFL1-Win64-Shipping.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"x")
    assert shipping_exe_from_hint(exe) == exe
    assert shipping_exe_from_hint(tmp_path) == exe
    assert shipping_exe_from_hint(tmp_path / "nope.exe") is None

def test_is_gamedata_save():
    assert is_gamedata_save(Path("002DAE74-00-gamedata.bin"))
    assert is_gamedata_save(Path("002DAE74-00-gamedata - Copy.bin"))
    assert not is_gamedata_save(Path("gamedata.bak"))
    assert not is_gamedata_save(Path("notes.bin"))
