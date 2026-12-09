"""Reputation: factions remember. Crushed bands hunt you; bands you spared help you."""
from deepbound import dungeon as DG, reputation as REP, skills as SK
from deepbound.core import RNG


def band_entity(game, faction="outlaws", depth=8):
    RNG.seed(5)
    lead, band, name = DG.roll_band(depth, faction=faction)
    e = DG.monster_entity(lead, game.pos[0] + 1, game.pos[1])
    e.data.update(band=band, band_name=name)
    game.floor.entities.append(e)
    return e


def test_bands_carry_their_faction_through_a_save():
    RNG.seed(2)
    lead, band, _ = DG.roll_band(8, faction="outlaws")
    assert lead.faction == "outlaws" and all(m.faction == "outlaws" for m in band)
    from deepbound.monster import Monster
    assert Monster.from_dict(lead.to_dict()).faction == "outlaws"


def test_standing_moves_and_has_names(game):
    REP.change(game, "cult", -2)
    REP.change(game, "cult", -2)
    assert REP.get(game.player, "cult") == -4 and REP.standing(-4)[0] == "Hated"
    REP.change(game, "cult", -9)
    assert REP.get(game.player, "cult") == REP.LOW
    assert "cult" in REP.hostile(game.player) and REP.weights(game.player)["cult"] == 2.0


def test_crushing_a_band_costs_standing_and_talking_earns_it(game, monkeypatch):
    game.start_run(8)
    e = band_entity(game)
    from deepbound.battle import Battle
    monkeypatch.setattr(Battle, "run", lambda b: setattr(b, "result", "win") or "win")
    game.ui.choose = lambda *a, **k: 0                          # fight
    game.encounter(e)
    assert REP.get(game.player, "outlaws") == -2
    monkeypatch.setattr(SK, "check", lambda g, s, dc: (True, "[rigged]"))
    e = band_entity(game)
    game.ui.choose = lambda *a, **k: 1                          # talk them down
    game.encounter(e)
    assert REP.get(game.player, "outlaws") == -1


def test_a_friendly_band_lets_you_pass_and_helps(game):
    game.start_run(8)
    game.player.flags["rep"] = {"outlaws": 4}
    e = band_entity(game)
    game.ui.choose = lambda *a, **k: 1                          # ask for help
    had = game.player.count("greater_draught")
    game.encounter(e)
    assert e not in game.floor.entities                         # they let you pass
    assert game.player.count("greater_draught") > had or any("way down" in l for l in game.ui.lines)


def test_a_hostile_faction_hunts_you(game, monkeypatch):
    import deepbound.game.runs as R
    monkeypatch.setattr(R, "chance", lambda p: True)
    game.player.flags["rep"] = {"outlaws": -4}
    game.start_run(8)
    hunters = [e for e in game.floor.entities if e.data.get("hunting")]
    assert hunters and REP.faction_of(hunters[0]) == "outlaws"
