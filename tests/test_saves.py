"""Old saves keep loading as the save format changes."""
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


def test_every_old_version_has_an_upgrade():
    assert sorted(saves.UPGRADES) == list(range(1, saves.VERSION))


def test_a_version_1_save_loads(game):
    game.start_run(4)
    d = save_dict(game)
    # what a save looked like before versions were checked, gear, bonds, the summoner and floor variety
    d.pop("version")
    for k in ("path", "background", "talents"):
        d["player"].pop(k)
    for m in d["player"]["party"]:
        m.pop("gear"), m.pop("bond")
    f = d["floor"]
    f.pop("layout"), f.pop("mods")
    x, y = f["start"]
    f["tiles"][y] = f["tiles"][y][:x] + "~" + f["tiles"][y][x + 1:]     # "~" was decoration then
    write(d)
    g2 = Game(game.ui)
    g2.load()
    m = g2.player.party[0]
    assert g2.player.path == "" and m.gear == "" and m.bond == 0
    assert g2.floor.layout == "halls" and g2.floor.walkable(x, y)
    assert os.path.exists(G.SAVE_PATH + ".v1.bak")
    g2.save()
    assert save_dict(g2)["version"] == saves.VERSION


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
    bak = G.SAVE_PATH + ".v1.bak"
    with open(bak, "w") as fh:
        fh.write("{}")
    Game(game.ui).load()                    # an up-to-date save loads fine: the old backup goes
    assert not os.path.exists(bak)
