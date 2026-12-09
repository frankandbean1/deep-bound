"""Downtime between trips: train a monster, research a creature, scribe a scroll."""
from deepbound import downtime as DT
from deepbound.battle import Battle
from deepbound.monster import generate


def test_days_come_with_each_trip_home(game):
    assert DT.days(game) == DT.DAYS_PER_TRIP
    for _ in range(5):
        DT.on_return(game)
    assert DT.days(game) == DT.MAX_DAYS


def test_training_helps_a_monster_catch_up(game):
    p = game.player
    strong, weak = generate("ogre", 10), generate("goblin_warrior", 3)
    p.party = [strong, weak]
    p.gold = 1000
    assert DT.trainable(game, strong)                     # (nobody stronger to learn from)
    xp, lv = weak.xp, weak.level
    assert DT.train(game, weak)
    assert weak.level > lv or weak.xp > xp
    assert DT.days(game) == DT.DAYS_PER_TRIP - 1 and p.gold == 1000 - 15 * lv


def test_research_fills_in_the_bestiary(game):
    p = game.player
    p.gold = 1000
    p.dex("ogre")["seen"] = True
    assert "ogre" in DT.researchable(game) and not p.knows("ogre")
    assert DT.research(game, "ogre")
    assert DT.lore(p, "ogre") == 1 and p.knows("ogre")
    DT.on_return(game)
    DT.research(game, "ogre")
    assert DT.lore(p, "ogre") == 2


def test_a_caster_scribes_scrolls(game):
    p = game.player
    p.gold = 1000
    p.party = [generate("ogre", 10)]
    assert DT.scribe(game) is None and not DT.scribe_scroll(game, "recall_scroll")
    mage = generate("mage", 8)
    assert mage.school
    p.party.append(mage)
    assert DT.scribe_scroll(game, "recall_scroll") and p.count("recall_scroll") == 1
    assert not DT.scribe_scroll(game, "scroll_fireball")  # (two days; one left)


def test_a_fireball_scroll_burns_every_foe(game):
    game.start_run(5)
    game.player.party = [generate("ogre", 10)]
    foes = [generate("goblin_warrior", 3), generate("goblin_warrior", 3)]
    b = Battle(game, foes, kind="wild", double=True)
    game.player.add_item("scroll_fireball")
    b.use_item("scroll_fireball", None)
    assert all(f.hp < f.max_hp for f in foes)
