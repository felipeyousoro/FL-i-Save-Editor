from fli_editor.fields import LIFE_GROUPS, LIFE_IDS, LIFE_NAMES


def test_life_groups_cover_every_id():
    grouped = [life_id for _name, ids in LIFE_GROUPS for life_id in ids]
    assert tuple(sorted(grouped)) == tuple(sorted(LIFE_IDS))
    assert LIFE_GROUPS[0][0] == "Combat"
    assert LIFE_GROUPS[-1][1] == ("life0000",)
    assert all(life_id in LIFE_NAMES for life_id in grouped)
