"""Saves keep loading as the save format changes; ones from before the D&D bestiary are set aside."""
import json
import os

import pytest

from deepbound import saves, game as G
from deepbound.game import Game


def save_dict(game):
    game.save()
    with open(G.SAVE_PATH) as fh:
        return json.load(fh)


def write(d):
    with open(G.SAVE_PATH, "w") as fh:
        json.dump(d, fh)


def test_saves_carry_the_current_version(game):
    assert save_dict(game)["version"] == saves.VERSION


def test_every_version_since_the_fresh_start_has_an_upgrade():
    assert sorted(saves.UPGRADES) == list(range(saves.FRESH_START, saves.VERSION))


def old_save(game, version):
    """A save as it was before the D&D bestiary (version 2), or before versions were checked (none)."""
    d = save_dict(game)
    d["player"]["party"][0]["sid"] = "ratling"
    if version is None:
        d.pop("version")
    else:
        d["version"] = version
    return d


@pytest.mark.parametrize("version", [None, 1, 2])
def test_a_save_from_before_the_fresh_start_is_refused(game, version):
    write(old_save(game, version))
    with pytest.raises(saves.RetiredSave, match="D&D creatures"):
        Game(game.ui).load()


def test_the_fresh_start_moves_old_saves_and_replays_aside(game, monkeypatch, tmp_path):
    from deepbound import backup as BK, replay as RP
    monkeypatch.setenv("DEEPBOUND_BACKUP_DIR", str(tmp_path))
    for n in range(1, G.SLOTS + 1):
        if Game.has_save(n):
            Game.delete_save(n)
    write(old_save(game, 2))                                  # slot 1: an old binder
    with open(G.SAVE_PATH + ".v1.bak", "w") as fh:
        fh.write("{}")
    game.slot = 2
    game.save()                                               # slot 2: a game from this version
    os.makedirs(RP.replay_dir(), exist_ok=True)
    for name, v in (("old.json", 1), ("new.json", RP.VERSION)):
        with open(os.path.join(RP.replay_dir(), name), "w") as fh:
            json.dump(dict(version=v, keys=[]), fh)
    moved = BK.retire_old_saves()
    dest = tmp_path / BK.OLD_SAVES
    assert [n for n, _ in moved] == ["Tester"] and os.path.dirname(moved[0][1]) == str(dest)
    assert not Game.has_save(1) and Game.has_save(2)          # the slot is free; the new game is untouched
    with open(moved[0][1]) as fh:
        assert json.load(fh)["player"]["party"][0]["sid"] == "ratling"     # kept whole, not deleted
    assert len(list(dest.glob("*.v1.bak"))) == 1
    assert (dest / "replays" / "old.json").exists() and os.path.exists(os.path.join(RP.replay_dir(), "new.json"))
    assert BK.retire_old_saves() == []                        # once only
    with pytest.raises(saves.RetiredSave):
        BK.read(moved[0][1])                                  # and importing it says why it can't be played
    os.remove(os.path.join(RP.replay_dir(), "new.json"))
    Game.delete_save(2)


def test_a_save_from_a_newer_game_is_refused(game):
    d = save_dict(game)
    d["version"] = saves.VERSION + 1
    write(d)
    with pytest.raises(saves.SaveError, match="newer version"):
        Game(game.ui).load()


def test_save_slots_keep_separate_games(game):
    for n in range(1, G.SLOTS + 1):
        if Game.has_save(n):
            Game.delete_save(n)
    game.save()                                     # slot 1 is save.json, as before slots
    assert os.path.exists(G.SAVE_PATH) and G.slot_path(1) == G.SAVE_PATH
    other = Game(game.ui)
    other.new_game("Second", "myconid_sprout")
    other.slot = 2
    other.save()
    assert os.path.basename(G.slot_path(2)) == "save2.json"
    assert Game.has_save(1) and Game.has_save(2) and not Game.has_save(3)
    assert G.slot_summary(1).startswith("Tester,") and G.slot_summary(2).startswith("Second,")
    assert "Lanternfall" in G.slot_summary(2) and G.slot_summary(3) is None
    g = Game(game.ui)
    g.load(2)
    assert g.player.name == "Second" and g.slot == 2
    g.player.gold = 777
    g.save()                                        # saves back to its own slot
    g1 = Game(game.ui)
    g1.load(1)
    assert g1.player.name == "Tester" and g1.player.gold != 777
    Game.delete_save(2)
    assert not Game.has_save(2) and Game.has_save()


def test_upgrade_backups_go_once_the_save_loads_up_to_date(game):
    game.save()
    bak = G.SAVE_PATH + ".v3.bak"
    with open(bak, "w") as fh:
        fh.write("{}")
    Game(game.ui).load()                    # an up-to-date save loads fine: the old backup goes
    assert not os.path.exists(bak)
