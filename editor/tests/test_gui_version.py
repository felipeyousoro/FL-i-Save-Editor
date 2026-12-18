import pytest

from fli_editor.gui import EditorApp, format_play_time

def test_format_play_time():
    assert format_play_time(173805) == "48h 16m 45s"
    assert format_play_time(0) == "0h 0m 0s"

def test_labels_exist():
    try:
        app = EditorApp()
    except Exception as e:
        pytest.skip(f"no display: {e}")
    try:
        assert "Save Ver:" in app.version_label.cget("text")
        assert not hasattr(app, "key_entry")
        assert app.game_entry is not None
        assert not hasattr(app, "extract_key")
        assert hasattr(app, "apply_changes")
        assert hasattr(app, "backup_save")
        assert hasattr(app, "save_and_launch")
        assert app.tabs.get() in {"Player", "Lives", "Ginormosia", "Settings"}
        app.tabs.set("Lives")
        app.tabs.set("Ginormosia")
        app.tabs.set("Settings")
        app.tabs.set("Player")
        assert app.lives_scroll is not None
        assert app.settings_scroll is not None
        assert "ready to edit" in app.status_label.cget("text") or "Open a" in app.status_label.cget("text")
    finally:
        app.destroy()
