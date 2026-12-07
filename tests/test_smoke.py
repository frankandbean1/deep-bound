"""Broad crash hunts: random battles across the whole roster, and the auto-player."""
import pytest
from deepbound import species as SP, items as IT
from deepbound.battle import Battle
from deepbound.monster import generate
from deepbound.core import RNG
from deepbound import bot


def test_random_battles_never_crash(game):
    RNG.seed(99)
    pool = list(SP.SPECIES)
    for i in range(250):
        lvl = RNG.randint(1, 20)
        mons = [generate(RNG.choice(pool), lvl) for _ in range(3)]
        for m in mons:
            if RNG.random() < 0.4:
                m.ability = m.sp["hidden"]
            if RNG.random() < 0.5:
                m.gear = RNG.choice(IT.GEAR)
        p = game.player
        p.party = mons[:2]
        p.run_gold = RNG.choice([0, 500, 1500])
        p.add_item("clay_vessel", 3)
        p.add_item("healing_draught", 2)
        game.start_run(max(1, min(25, lvl)))
        kind = ("wild", "boss", "trainer")[i % 3]
        foes = [mons[2]] if kind != "trainer" else [mons[2], generate(RNG.choice(pool), lvl)]
        b = Battle(game, foes, kind=kind, trainer=dict(name="Rival", reward=5) if kind == "trainer" else None)
        assert b.run() in ("win", "lose", "bound", "fled", "foe_fled")


@pytest.mark.parametrize("seed", [1, 2])
def test_auto_player_survives_many_steps(game, seed):
    RNG.seed(seed)
    for i in range(4000):
        if game.mode == "town":
            bot.bot_town(game)
        else:
            bot.bot_step(game)
        if i % 1500 == 0:
            game.save()
            game.load()
    assert game.player.runs >= 1
