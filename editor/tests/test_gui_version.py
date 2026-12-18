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
        assert hasattr(app, "write_save")
        assert hasattr(app, "backup_save")
        assert hasattr(app, "save_and_launch")
        assert app._page in {"Player", "Lives", "Ginormosia", "Records", "Backups"}
        app.set_page("Lives")
        app.set_page("Ginormosia")
        app.set_page("Records")
        app.set_page("Backups")
        app.set_page("Player")
        assert app.lives_scroll is not None
        assert app.backup_scroll is not None
        assert app.save_menu is not None
        assert "ready to edit" in app.status_label.cget("text") or "Open a" in app.status_label.cget("text")
    finally:
        app.destroy()
