"""Fiends testing their pact: a warning first, then a fight to bind them again."""
from deepbound import pacts as PA, skills as SK
from deepbound.monster import Monster, generate


def fiend_party(game):
    imp = generate("imp", 4)
    imp.restore()
    game.player.add_monster(imp)
    game.start_run(1)
    return imp


def test_who_is_restless(game):
    imp = generate("imp", 4)
    assert PA.restless(imp)
    imp.bond = PA.TRUSTING
    assert not PA.restless(imp)
    imp.bond, imp.geas = 0, True
    assert not PA.restless(imp)
    assert not PA.restless(generate("goblin_warrior", 4))


def test_a_held_pact_and_a_warning(game, monkeypatch):
    imp = fiend_party(game)
    monkeypatch.setattr(SK, "check", lambda g, s, dc: (True, ""))
    assert PA.test(game, imp) == "held" and imp.pact_strain == 0
    monkeypatch.setattr(SK, "check", lambda g, s, dc: (False, ""))
    assert PA.test(game, imp) == "strain" and imp.pact_strain == 1 and imp in game.player.party
    assert "Straining" in PA.status_line(imp)


def test_a_broken_pact_is_a_fight(game, monkeypatch):
    imp = fiend_party(game)
    imp.pact_strain = 1
    monkeypatch.setattr(SK, "check", lambda g, s, dc: (False, ""))
    fought = []
    monkeypatch.setattr(type(game), "fight", lambda self, b, e=None: fought.append(b.foe_list[0]) or "win")
    assert PA.test(game, imp) == "win"
    assert fought == [imp] and imp not in game.player.party and imp.pact_strain == 0
    assert "banished" in game.ui.text()


def test_saves_keep_the_strain():
    imp = generate("imp", 4)
    imp.pact_strain = 1
    assert Monster.from_dict(imp.to_dict()).pact_strain == 1
