"""Nuzlocke rules: the dying roll death saves, the dead are buried, and humanoids can be raised as undead."""
import pytest

from deepbound import modes as MD, skills as SK, undeath as UD
from deepbound.battle import death as DT
from deepbound.battle import Battle
from deepbound.core import RNG
from deepbound.monster import Monster, generate


def nuz(game):
    game.player.flags["rules"] = "nuzlocke"
    return game


def dice(monkeypatch, *rolls):
    seq = list(rolls)
    monkeypatch.setattr(DT, "d20", lambda: (seq.pop(0), [0]))


def test_classic_is_the_default_and_nuzlocke_a_choice(game):
    assert MD.rules_id(game.player) == "classic" and not MD.nuzlocke(game.player)
    assert MD.nuzlocke(nuz(game).player)


def test_death_saves(monkeypatch):
    m = generate("guard", 5)
    m.hp = 0
    said = []
    dice(monkeypatch, 12, 3, 1)                  # a success, a failure, then a natural 1 (two failures)
    for _ in range(3):
        DT.death_save(m, said.append)
    assert m.dead and m.death_succ == 1 and any("has died" in s for s in said)
    m2 = generate("guard", 5)
    m2.hp = 0
    dice(monkeypatch, 10, 15, 19)
    for _ in range(3):
        DT.death_save(m2, said.append)
    assert m2.stable and not m2.dead and not m2.dying
    m3 = generate("guard", 5)
    m3.hp = 0
    dice(monkeypatch, 20)
    DT.death_save(m3, said.append)
    assert m3.hp == 1 and m3.death_fail == 0


def test_the_dying_roll_each_round_in_battle(game, monkeypatch):
    nuz(game)
    game.start_run(3)
    a, b = generate("guard", 5), generate("guard", 5)
    game.player.party = [a, b]
    b.hp = 0
    bt = Battle(game, [generate("wolf", 3)], kind="wild")
    dice(monkeypatch, 5, 5, 5)
    for _ in range(3):
        bt.death_saves_round()
    assert b.dead
    game.player.flags["rules"] = "classic"
    c = generate("guard", 5)
    c.hp = 0
    game.player.party = [a, c]
    bt.death_saves_round()
    assert c.death_fail == 0                    # classic rules: fainting is only fainting


def test_after_battle_a_healer_or_medicine_saves_the_dying_and_the_dead_are_buried(game, monkeypatch):
    nuz(game)
    game.start_run(4)
    healer = generate("priest_acolyte", 5)
    hurt = generate("guard", 5)
    hurt.hp = 0
    game.player.party = [healer, hurt]
    game.tend_the_dying("a wolf")
    assert hurt.stable and hurt in game.player.party
    game.player.party = [generate("wolf", 5), generate("guard", 5)]
    goner = game.player.party[1]
    goner.hp = 0
    monkeypatch.setattr(SK, "check", lambda g, s, dc: (False, "[rigged]"))
    dice(monkeypatch, 2, 3, 4)
    game.tend_the_dying("a wolf")
    assert goner not in game.player.party and goner.dead
    rec = game.player.graveyard[-1]
    assert rec["mon"]["uid"] == goner.uid and rec["cause"] == "a wolf" and rec["floor"] == 4


def test_a_feather_cannot_raise_the_dead(game):
    m = generate("guard", 5)
    m.hp, m.dead = 0, True
    assert not game.apply_item(m, "revival_feather")
    m.dead, m.death_fail = False, 2
    assert game.apply_item(m, "revival_feather") and m.hp > 0 and m.death_fail == 0


def test_a_wiped_party_dies(game):
    nuz(game)
    game.start_run(3)
    team = [generate("wolf", 4), generate("guard", 4)]
    game.player.party = list(team)
    game.wipe()
    assert not game.player.lost and {r["mon"]["uid"] for r in game.player.graveyard} == {m.uid for m in team}


def test_the_dead_humanoid_rises_as_undead(game):
    nuz(game)
    RNG.seed(3)
    knight = generate("knight", 9)
    knight.bond = 60
    game.player.graveyard.append(dict(mon=knight.to_dict(), floor=9, cause="a troll", trip=game.player.runs))
    beast = generate("wolf", 5)
    game.player.graveyard.append(dict(mon=beast.to_dict(), floor=5, cause="", trip=game.player.runs))
    recs = UD.raisable_records(game)
    assert len(recs) == 1                        # beasts don't come back
    m = UD.raise_dead(game, recs[0])
    assert m.sp["ctype"] == "Undead" and m.sid == "wight" and m.level == 9
    assert m.given == knight.given and m.bond == 30 and "risen" in m.traits and m.resentful
    assert m in game.player.party + game.player.vault and len(game.player.graveyard) == 1


def test_animate_dead_works_only_on_this_trips_fallen(game):
    nuz(game)
    game.start_run(6)
    old = generate("guard", 6)
    game.player.graveyard.append(dict(mon=old.to_dict(), floor=3, cause="", trip=game.player.runs - 1))
    game.player.add_item("animate_dead")
    assert not game.use_field_item("animate_dead")
    fresh = generate("bandit", 6)
    game.player.graveyard.append(dict(mon=fresh.to_dict(), floor=6, cause="", trip=game.player.runs))
    game.ui.choose = lambda *a, **k: 0
    assert game.use_field_item("animate_dead")
    assert any(m.given == fresh.given and "risen" in m.traits for m in game.player.party + game.player.vault)


@pytest.mark.parametrize("sid", ["guard", "knight", "mage", "archmage"])
def test_every_raisable_kind_has_a_form(sid):
    assert UD.form_for(Monster(sid, 5)) in ("zombie", "skeleton", "ghoul", "ghast", "wight", "revenant",
                                            "graveyard_revenant", "death_knight_aspirant")
