"""Milestones: goals between the guardians, earned once each, with a gold reward."""
from deepbound import milestones as MS, species as SP
from deepbound.battle import Battle
from deepbound.monster import generate


def test_binding_earns_the_rarity_milestones_once(game):
    p = game.player
    game.start_run(3)
    gold, before = p.gold, set(MS.earned(p))
    from deepbound import species as SP
    vr = next(sid for sid, sp in SP.SPECIES.items() if sp["rarity"] == "Very Rare" and not sp.get("boss"))
    game.on_bind(generate(vr, 4))
    got = MS.earned(p)
    assert {"first_bind", "rare", "very_rare"} <= set(got) and "legendary" not in got
    reward = sum(MS.MILESTONES[k][2] for k in got if k not in before)
    assert p.gold == gold + reward
    game.on_bind(generate("wolf", 4))                    # nothing new: no second reward
    assert p.gold == gold + reward


def test_a_flawless_guardian_and_a_long_dive(game):
    p = game.player
    game.start_run(5)
    boss = next(e for e in game.floor.entities if e.kind == "boss")
    b = Battle(game, [boss.mon], kind="boss")
    MS.check(game, "battle", battle=b, result="win", fainted=True)
    assert "flawless" not in MS.earned(p)
    MS.check(game, "battle", battle=b, result="win", fainted=False)
    assert "flawless" in MS.earned(p)
    MS.check(game, "home", gold=1200, floors=6)
    assert {"haul", "long_dive"} <= set(MS.earned(p))


def test_progress_counts_toward_the_bestiary_goals(game):
    p = game.player
    have, need = MS.progress(game, "dex_half")
    assert have == p.bound_species() and need == round(len(SP.SPECIES) * 0.5)
    for sid in list(p.bestiary)[:0] + ["wolf", "gray_ooze", "giant_frog", "giant_wolf_spider", "animated_armor", "mastiff",
                                        "giant_fire_beetle", "giant_bat", "myconid_adult", "wererat"]:
        p.dex(sid)["bound"] = True
    MS.check(game)
    assert "dex_10" in MS.earned(p)


def test_the_milestones_tab_draws(game):
    from test_replay import headless
    ui = headless(iter(["right", "\x1b"]).__next__)
    ui.game = game
    drawn = []
    put_mk = ui.put_mk
    ui.put_mk = lambda y, x, text, *a, **k: (drawn.append(text), put_mk(y, x, text, *a, **k))[1]
    ui.history_screen()
    assert any("Bestiary half full" in t for t in drawn)
