"""Enemy binders: themed rivals trained harder the deeper they are, and Champions."""
from deepbound import dungeon as DG, events as EV, trainers as TR
from deepbound.core import RNG


def test_deeper_binders_train_harder():
    RNG.seed(3)
    shallow = [TR.train(m, 3) for m in TR.pick_team(3, 3)]
    deep = [TR.train(m, 22) for m in TR.pick_team(22, 3)]
    assert all(not m.infusions and m.bond == 0 for m in shallow)
    assert all(m.bond >= 40 and m.infusions and m.tech_xp for m in deep)
    assert all(min(m.apt.values()) >= 1 for m in deep)


def test_themed_rivals_bring_their_kind():
    RNG.seed(4)
    team = TR.pick_team(14, 4, "dead")
    assert sum(m.ctype.startswith("Undead") for m in team) >= 3
    e = DG.make_rival(14, 1, 1)
    assert e.data["team"] and e.data["name"]


def test_a_champion_is_strong_and_rewarding(game):
    RNG.seed(5)
    game.start_run(12)
    e = TR.make_champion(12, game.pos[0], game.pos[1])
    d = e.data
    assert len(d["team"]) == 5 and d["double"] and d["reward"] >= 150
    wild = DG.wild_level(12, "Common")
    assert TR.champion_level(d["team"]) >= wild + 3
    game.floor.entities.append(e)
    game.ui.confirm = lambda text: True
    game.trainer_battle = lambda ent: "win"
    EV.npc(game, e)
    p = game.player
    assert p.stats["champions"] == 1 and p.flags["champions"][0]["floor"] == 12 and e not in game.floor.entities


def test_declining_a_champion_leaves_them_waiting(game):
    game.start_run(8)
    e = TR.make_champion(8, game.pos[0], game.pos[1])
    game.floor.entities.append(e)
    game.ui.confirm = lambda text: False
    EV.npc(game, e)
    assert e in game.floor.entities
