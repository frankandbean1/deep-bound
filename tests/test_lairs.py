"""Guardian lairs: once a round, before anyone moves, the lair acts."""
from deepbound import species as SP
from deepbound.battle import Battle
from deepbound.core import RNG
from deepbound.dungeon import guardian_foes, make_guardian
from deepbound.monster import generate
from deepbound.traits import LAIRS


def test_every_guardian_has_a_lair():
    assert set(LAIRS) == {g for gs in SP.BOSSES.values() for g in gs} | set(SP.DEEP_BOSSES)


def lair_fight(game, sid="g_ghast_gravecaller", depth=10):
    RNG.seed(2)
    game.start_run(depth)
    game.floor_no = depth
    game.player.party = [generate("ogre", depth), generate("ogre", depth)]
    boss = make_guardian(sid, depth, gleam_odds=10 ** 9)
    return Battle(game, guardian_foes(boss, depth), kind="boss", double=True), boss


def test_the_lair_acts_each_round_and_never_twice_the_same(game):
    b, boss = lair_fight(game)
    name = LAIRS[boss.sid]["name"]
    picked = []
    for _ in range(12):
        n = len(b.log)
        b.lair_action()
        acted = [l for l in b.log[n:] if l.startswith("{magenta}%s:{/}" % name)]
        assert len(acted) == 1
        picked.append(b._lair_last)
    assert all(a != c for a, c in zip(picked, picked[1:]))


def test_no_lair_without_a_living_guardian_or_outside_guardian_fights(game):
    b, boss = lair_fight(game)
    boss.hp = 0
    n = len(b.log)
    b.lair_action()
    assert len(b.log) == n
    wild = Battle(game, [generate("wolf", 5)], kind="wild")
    assert wild.lair() is None


def test_a_mending_lair_heals_its_guardian(game):
    b, boss = lair_fight(game)
    acts = LAIRS[boss.sid]["actions"]
    mend = next(i for i, a in enumerate(acts) if a["kind"] == "mend")
    boss.hp = boss.max_hp // 2
    import deepbound.battle.lair as L
    orig = L.RNG.choice
    L.RNG.choice = lambda xs: mend if mend in xs else orig(xs)
    try:
        b.lair_action()
    finally:
        L.RNG.choice = orig
    assert boss.hp > boss.max_hp // 2
