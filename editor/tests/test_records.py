from pathlib import Path

import pytest

from fli_editor.fields import RECORD_INT_FIELDS
from fli_editor.savefile import SaveFile


def test_record_field_list():
    keys = [k for k, _ in RECORD_INT_FIELDS]
    assert "questClearNum" in keys
    assert "defeatEnemyNum" in keys
    assert len(keys) == len(set(keys))


def test_set_record_on_copy(aes_key, tmp_path):
    src = Path(__file__).resolve().parents[2] / "002DAE74-00-gamedata - Copy.bin"
    if not src.is_file() or aes_key is None:
        pytest.skip("local save/key missing")
    from fli_editor import paths

    if paths.pattern_file() is None:
        pytest.skip("pattern missing")
    copy = tmp_path / src.name
    copy.write_bytes(src.read_bytes())
    sf = SaveFile.load(copy, key=aes_key)
    rows = sf.records()
    if not rows:
        pytest.skip("playCountData missing")
    key = rows[0]["id"]
    before = rows[0]["value"]
    sf.set_record(key, before + 1)
    out = tmp_path / "out.bin"
    sf.save(out=out, reason="records")
    again = SaveFile.load(out, key=aes_key)
    by_id = {r["id"]: r["value"] for r in again.records()}
    assert by_id[key] == before + 1
