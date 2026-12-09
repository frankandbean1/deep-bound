"""Bonds between the binder and their monsters."""
from deepbound.core import RNG
from deepbound.game import Game
from deepbound.monster import generate, BOND_LEVELS


def plain(sid="animated_armor", level=10):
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
    b = battle_for([m], plain("wolf"))
    m.hp = 1
    b.start_of_turn(b.ally)
    healed = m.hp
    assert healed > 1 and b.ally.rallied
    m.hp = 1
    b.start_of_turn(b.ally)
    assert m.hp == 1
    m2 = plain()
    b2 = battle_for([m2], plain("wolf"))
    m2.bond, m2.hp = 39, 1          # (entering the floor already added a point)
    b2.start_of_turn(b2.ally)
    assert m2.hp == 1


def test_loyal_stays_standing_once_then_periapt(battle_for):
    m = plain()
    m.bond, m.gear = 80, "periapt_of_closure"
    b = battle_for([m, plain("wolf")], plain("wolf"))
    b.deal_damage(None, b.ally, 9999, "force")
    assert m.hp == 1 and b.ally.periapt_used and not b.ally.steadfast_used   # gear first
    b.deal_damage(None, b.ally, 9999, "force")
    assert m.hp == 1 and b.ally.steadfast_used
    b.deal_damage(None, b.ally, 9999, "force")
    assert m.hp == 0


def test_battles_and_floors_build_bonds(game):
    from deepbound.battle import Battle
    p = game.player
    lead, bench = with_personality("gentle", "pseudodragon", 12), with_personality("gentle", "myconid_sprout", 12)
    p.party = [lead, bench]                         # (gentle: no extra bond from floors or fights)
    game.start_run(2)
    after_floor = lead.bond
    assert after_floor == 1 and bench.bond == 1
    foe = plain("wolf", 1)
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


# ---------------------------------------------------------------- personalities and bond rewards
def with_personality(pers, sid="animated_armor", level=10):
    for _ in range(500):
        m = plain(sid, level)
        if m.personality == pers:
            return m
    raise AssertionError("no %s monster in 500 tries" % pers)


def test_personality_is_fixed_and_varied(game):
    from deepbound.traits import PERSONALITIES
    from deepbound import techniques as TQ
    ms = [plain() for _ in range(120)]
    assert {m.personality for m in ms} == set(PERSONALITIES)
    m = ms[0]
    game.player.party = [m]
    game.save()
    g2 = Game(game.ui)
    g2.load()
    assert g2.player.party[0].personality == m.personality
    for d in PERSONALITIES.values():
        assert "best_stat" in TQ.get(d["tech"]).flags


def test_bond_technique_at_loyal(battle_for):
    from deepbound import techniques as TQ
    m = plain()
    assert m.bond_tech is None and m.battle_techs() == m.techs
    m.bond = 80
    bt = m.bond_tech
    assert bt in m.techs or m.battle_techs() == m.techs + [bt]
    m.techs = [t for t in m.techs if t != bt]           # (one it already knows isn't listed twice)
    assert bt and m.battle_techs() == m.techs + [bt] and len(m.techs) <= 4
    assert m.has_uses(bt)
    t = TQ.get(bt)
    assert m.tmod(t) == max(m.mod(a) for a in ("STR", "DEX", "CON", "INT", "WIS", "CHA"))
    b = battle_for([m], plain("gray_ooze"))
    assert bt in b.tech_options(b.ally)
    m.restore_uses()
    assert m.uses[bt] == m.max_uses(bt)


def test_some_ascensions_wait_for_trust(game):
    m = plain("ghast", 15)
    assert m.evo_ready() is None and m.evo_waits_on_bond() == 2
    m.bond = 40
    assert m.evo_ready() == "ghast_gravecaller" and m.evo_waits_on_bond() == 0
    ev = plain("wolf", 12)
    assert ev.evo_ready() == "dire_wolf"              # most ascensions need no bond


def test_bad_evo_entries_are_rejected():
    import pytest
    from deepbound import species as SP
    from deepbound.datafiles import DataError
    d = dict(SP.load("species.toml")["wolf"])
    d["evo"] = {"to": "dire_wolf", "item": "moonstone", "bond": 2}
    with pytest.raises(DataError, match="bond only with level"):
        SP._add("bad_rat", d)
    assert "bad_rat" not in SP.SPECIES


def test_personalities_earn_bond_their_own_way(game, battle_for):
    from deepbound.battle import Battle
    from deepbound.monster import generate
    p = game.player
    # Playful: twice the bond from a new floor
    a, b = with_personality("playful"), with_personality("brave")
    p.party = [a, b]
    game.start_run(2)
    a.bond = b.bond = 0
    game.go_to_floor(3)
    assert a.bond == 2 * b.bond > 0
    # Brave: a knockout earns more; Proud: a rival win earns more
    brave, proud = with_personality("brave"), with_personality("proud")
    for m in (brave, proud):
        m.bond = 0
    p.party = [brave, proud]
    btl = battle_for([brave, proud], generate("wolf", 1))
    brave.kills += 1
    assert game.personality_bond(brave, btl, "win", brave.kills - 1) == 1
    rival = Battle(game, [generate("wolf", 1)], kind="trainer", trainer=dict(name="R", reward=1))
    assert game.personality_bond(proud, rival, "win", proud.kills) == 2
    assert game.personality_bond(proud, btl, "win", proud.kills) == 0
    # Steadfast: through a won fight badly hurt
    st = with_personality("steadfast")
    st.hp = max(1, st.max_hp // 5)
    assert game.personality_bond(st, btl, "win", st.kills) == 1
    # Gentle: tended with a healing item between fights
    g = with_personality("gentle")
    p.party = [g]
    g.hp, g.bond = 1, 0
    p.add_item("healing_draught")
    game.use_field_item("healing_draught", g)
    assert g.bond > 0
    # Curious: you bind a new species
    c = with_personality("curious")
    c.bond = 0
    p.party = [c]
    new = generate("gray_ooze", 3)
    p.dex("gray_ooze")["bound"] = False
    game.on_bind(new)
    assert c.bond > 0


def test_personalities_follow_the_seed():
    RNG.seed(99)
    a = [plain().personality for _ in range(12)]
    RNG.seed(99)
    assert [plain().personality for _ in range(12)] == a
