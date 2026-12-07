"""Bonds between the binder and their monsters."""
from deepbound.core import RNG
from deepbound.game import Game
from deepbound.monster import generate, BOND_LEVELS


def plain(sid="shellback", level=10):
    m = generate(sid, level)
    m.traits, m.ability, m.gear = [], m.sp["abilities"][0], ""
    m.restore()
    return m


def test_levels_and_static_perks():
    m = plain()
    base = dict(save=m.save_bonus("WIS"), ac=m.ac, hit=m.hit_bonus, xp=m.xp_mult)
    for need, name, _ in BOND_LEVELS:
        m.bond = need
        assert m.bond_name == name
        if need:
            m.bond = need - 1
            assert m.bond_name != name
    m.bond = 15
    assert m.save_bonus("WIS") == base["save"] + 1 and abs(m.xp_mult - base["xp"] * 1.1) < 1e-9
    assert m.ac == base["ac"]
    m.bond = 140
    assert m.ac == base["ac"] + 1 and m.hit_bonus == base["hit"] + 1 and m.save_bonus("WIS") == base["save"] + 1


def test_trusting_rallies_once(battle_for):
    RNG.seed(2)
    m = plain()
    m.bond = 40
    b = battle_for([m], plain("ratling"))
    m.hp = 1
    b.start_of_turn(b.ally)
    healed = m.hp
    assert healed > 1 and b.ally.rallied
    m.hp = 1
    b.start_of_turn(b.ally)
    assert m.hp == 1
    m2 = plain()
    b2 = battle_for([m2], plain("ratling"))
    m2.bond, m2.hp = 39, 1          # (entering the floor already added a point)
    b2.start_of_turn(b2.ally)
    assert m2.hp == 1


def test_loyal_stays_standing_once_then_periapt(battle_for):
    m = plain()
    m.bond, m.gear = 80, "periapt_of_closure"
    b = battle_for([m, plain("ratling")], plain("ratling"))
    b.deal_damage(None, b.ally, 9999, "force")
    assert m.hp == 1 and b.ally.periapt_used and not b.ally.steadfast_used   # gear first
    b.deal_damage(None, b.ally, 9999, "force")
    assert m.hp == 1 and b.ally.steadfast_used
    b.deal_damage(None, b.ally, 9999, "force")
    assert m.hp == 0


def test_battles_and_floors_build_bonds(game):
    from deepbound.battle import Battle
    p = game.player
    lead, bench = plain("emberkit", 12), plain("mossling", 12)
    p.party = [lead, bench]
    game.start_run(2)
    after_floor = lead.bond
    assert after_floor == 1 and bench.bond == 1
    foe = plain("ratling", 1)
    foe.hp = 1
    b = Battle(game, [foe])
    res = game.fight(b)
    assert res in ("win", "bound", "fled", "foe_fled")
    assert lead.bond > after_floor and bench.bond == after_floor   # only those who fought
    game.save()
    g2 = Game(game.ui)
    g2.load()
    assert g2.player.party[0].bond == lead.bond


def test_level_up_is_announced(game):
    m = plain()
    m.bond = 14
    game.ui.lines.clear()
    game.bond_gain(m, 1)
    assert "Familiar" in game.ui.text()
