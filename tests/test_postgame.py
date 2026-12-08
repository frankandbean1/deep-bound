"""After the win: deep guardians every fifth floor past 25, rotating, with bigger hoards and bounties."""
from deepbound import dungeon as DG, milestones as MS, quests as QS
from deepbound.core import RNG


def deep_game(game, floor):
    p = game.player
    p.flags["victory"] = True
    p.deepest = floor
    game.ui.victory = lambda *a: (_ for _ in ()).throw(AssertionError("no victory screen for a deep guardian"))
    game.start_run(floor)
    return next(e for e in game.floor.entities if e.kind == "boss")


def test_deep_floors_have_rotating_guardians_and_a_waystone(game):
    boss = deep_game(game, 30)
    assert boss.mon.sid == DG.deep_guardian_sid(30, 0)
    assert any(e.kind == "waystone" for e in game.floor.entities)
    assert DG.guardian_hp(35) > DG.guardian_hp(30) > DG.guardian_hp(25)
    assert DG.deep_guardian_sid(30, 1) != DG.deep_guardian_sid(30, 0)
    assert not DG.is_deep_guardian_floor(26) and not DG.is_deep_guardian_floor(25)


def test_beating_a_deep_guardian_pays_attunes_and_moves_the_rotation(game):
    p = game.player
    boss = deep_game(game, 30)
    run_gold = p.run_gold
    game.boss_down(boss.mon, bound=False)
    assert p.run_gold == run_gold + 500 and p.count("astral_vessel") >= 1
    assert 30 in p.waystones and "deep_challenge" in MS.earned(p)
    assert p.flags.get("deep_cycle", 0) == 0
    game.return_to_town("safe")
    assert p.flags["deep_cycle"] == 1                   # the next deep guardian of floor 30 is a different one


def test_the_guild_posts_deep_bounties_after_the_win(game):
    p = game.player
    p.flags["victory"] = True
    p.deepest = 31
    floors = set()
    for seed in range(400):
        RNG.seed(seed)
        q = QS.make_quest(game)
        if q.get("title", "").startswith("Bounty"):
            floors.add(q["floor"])
    assert {30, 35} <= floors and not floors & {5, 10, 15, 20}
