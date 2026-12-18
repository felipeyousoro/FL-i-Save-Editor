from pathlib import Path

from fli_editor.steam import is_gamedata_save, parse_vdf

def test_parse_vdf_nested():
    text = '"libraryfolders"\n{\n\t"0"\n\t{\n\t\t"path"\t\t"C:\\\\Steam"\n\t}\n}\n'
    data = parse_vdf(text)
    assert data["libraryfolders"]["0"]["path"] == r"C:\Steam"

def test_is_gamedata_save():
    assert is_gamedata_save(Path("002DAE74-00-gamedata.bin"))
    assert is_gamedata_save(Path("002DAE74-00-gamedata - Copy.bin"))
    assert not is_gamedata_save(Path("gamedata.bak"))
    assert not is_gamedata_save(Path("notes.bin"))
