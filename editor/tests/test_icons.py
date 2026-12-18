from fli_editor.icons import SIZE, image

def test_life_and_player_icons():
    for name in ("life0001", "gold", "name", "island", "time"):
        im = image(name)
        assert im.size == (SIZE, SIZE)
        assert im.mode == "RGBA"