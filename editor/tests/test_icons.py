from pathlib import Path

from PIL import Image

from fli_editor import icons

def test_life_and_player_icons():
    for name in ("life0001", "gold", "name", "island", "time", "folder", "steam", "map200000_area001"):
        im = icons.image(name)
        assert im.size == (icons.SIZE, icons.SIZE)
        assert im.mode == "RGBA"

def test_repo_pngs_beat_glyphs():
    icons.image.cache_clear()
    got = icons.image("life0001")
    glyph = icons.glyph_image("life0001")
    assert (icons.icons_dir() / "paladin.png").is_file()
    assert got.tobytes() != glyph.tobytes()

def test_missing_png_uses_glyph(tmp_path, monkeypatch):
    monkeypatch.setattr(icons, "icons_dir", lambda: tmp_path)
    icons.image.cache_clear()
    got = icons.image("life0001")
    expected = icons.glyph_image("life0001")
    assert got.tobytes() == expected.tobytes()
    icons.image.cache_clear()

def test_png_overrides_glyph(tmp_path, monkeypatch):
    path = Path(tmp_path) / "paladin.png"
    Image.new("RGBA", (16, 16), (255, 0, 0, 255)).save(path)
    monkeypatch.setattr(icons, "icons_dir", lambda: Path(tmp_path))
    icons.image.cache_clear()
    got = icons.image("life0001")
    assert got.size == (icons.SIZE, icons.SIZE)
    assert got.getpixel((icons.SIZE // 2, icons.SIZE // 2))[0] == 255
    icons.image.cache_clear()
