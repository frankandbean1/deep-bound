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
