from fli_editor.steam import parse_vdf

def test_parse_vdf_nested():
    text = '"libraryfolders"\n{\n\t"0"\n\t{\n\t\t"path"\t\t"C:\\\\Steam"\n\t}\n}\n'
    data = parse_vdf(text)
    assert data["libraryfolders"]["0"]["path"] == r"C:\Steam"
