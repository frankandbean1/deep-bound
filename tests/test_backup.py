"""Backing up a save and importing it again (title screen: Back up or import saves)."""
import json
import os

import pytest

from deepbound import backup as BK, saves
from deepbound import game as G
from deepbound.game import Game


def test_a_backup_can_be_imported_into_another_slot(game):
    game.player.gold = 1234
    game.save()
    path = BK.export(1)
    assert os.path.dirname(path) == BK.backup_dir() and "Tester" in os.path.basename(path)
    found = BK.candidates()
    assert found and found[0][0] == path and "Tester" in found[0][1]
    BK.import_file(path, 3)
    g = Game(game.ui)
    g.load(3)
    assert g.player.name == "Tester" and g.player.gold == 1234
    Game.delete_save(3)


def test_files_that_arent_saves_are_refused(game, tmp_path):
    bad = tmp_path / "Deepbound - junk.json"
    bad.write_text('{"hello": "world"}')
    with pytest.raises(saves.SaveError, match="isn't a Deepbound save"):
        BK.read(str(bad))
    broken = tmp_path / "Deepbound - broken.json"
    broken.write_text("{not json")
    with pytest.raises(saves.SaveError, match="can't be read"):
        BK.read(str(broken))
    game.save()
    with open(G.slot_path(1)) as fh:
        d = json.load(fh)
    d["version"] = saves.VERSION + 5
    newer = tmp_path / "Deepbound - newer.json"
    newer.write_text(json.dumps(d))
    with pytest.raises(saves.SaveError, match="newer version"):
        BK.import_file(str(newer), 2)
    assert not Game.has_save(2)


def test_only_saves_show_up_for_import(game):
    game.save()
    path = BK.export(1)
    with open(os.path.join(BK.backup_dir(), "notes.json"), "w") as fh:
        fh.write('{"not": "a save"}')
    assert [p for p, _ in BK.candidates()].count(path) == 1
    assert all(not p.endswith("notes.json") for p, _ in BK.candidates())
