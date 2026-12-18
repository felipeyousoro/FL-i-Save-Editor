import pytest

from fli_editor.gui import EditorApp

def test_labels_exist():
    try:
        app = EditorApp()
    except Exception as e:
        pytest.skip(f"no display: {e}")
    try:
        assert "Save file version" in app.version_label.cget("text")
        assert app.key_entry is not None
        assert app.game_entry is not None
        assert hasattr(app, "extract_key")
    finally:
        app.destroy()
