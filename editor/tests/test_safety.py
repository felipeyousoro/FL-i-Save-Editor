from pathlib import Path

import pytest

from fli_editor import safety

def test_backup_and_hash(tmp_path, monkeypatch):
    monkeypatch.setattr(safety.paths, "BACKUP_ROOT", tmp_path / "backups")
    src = tmp_path / "gamedata.bin"
    src.write_bytes(b"hello save")
    dest = safety.backup(src, "test")
    assert dest.read_bytes() == b"hello save"
    assert safety.sha256_file(dest) == safety.sha256_file(src)
    listed = safety.list_backups()
    assert listed[0]["intact"] is True
    assert listed[0]["reason"]

def test_restore_replaces_save(tmp_path, monkeypatch):
    monkeypatch.setattr(safety.paths, "BACKUP_ROOT", tmp_path / "backups")
    monkeypatch.setattr(safety, "running_game_processes", lambda: [])
    src = tmp_path / "gamedata.bin"
    src.write_bytes(b"original")
    snap = safety.backup(src, "snap")
    src.write_bytes(b"changed")
    safety.restore(src, snap)
    assert src.read_bytes() == b"original"

def test_refuse_stale(tmp_path, monkeypatch):
    monkeypatch.setattr(safety.paths, "BACKUP_ROOT", tmp_path / "backups")
    monkeypatch.setattr(safety, "running_game_processes", lambda: [])
    src = tmp_path / "gamedata.bin"
    src.write_bytes(b"aaa")
    with pytest.raises(safety.SafetyError):
        safety.write_save(src, b"bbb", original_raw=b"old")

def test_write_when_closed(tmp_path, monkeypatch):
    monkeypatch.setattr(safety.paths, "BACKUP_ROOT", tmp_path / "backups")
    monkeypatch.setattr(safety, "running_game_processes", lambda: [])
    src = tmp_path / "gamedata.bin"
    src.write_bytes(b"aaa")
    safety.write_save(src, b"bbb", original_raw=b"aaa", reason="gold")
    assert src.read_bytes() == b"bbb"
