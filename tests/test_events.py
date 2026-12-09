"""The new encounters: delving adventurers, prisoners, cult rituals, dragon lairs and traders."""
from deepbound import dungeon as DG, events as EV, forge as FG
from deepbound.core import RNG
from deepbound.game import Game
from deepbound.monster import generate


def place(game, make, depth=12):
    game.start_run(depth)
    game.floor_no = depth
    e = make(depth, *game.pos)
    assert e is not None
    game.floor.entities.append(e)
    return e


def answers(game, choices, confirm=True):
    it = iter(choices)
    game.ui.choose = lambda *a, **k: next(it, None)
    game.ui.confirm = lambda text: confirm


def strong_party(game, n=4):
    game.player.party = [generate("ogre", 20) for _ in range(n)]


def test_adventurer_news_and_hiring(game):
    RNG.seed(3)
    e = place(game, DG.make_adventurer)
    m = e.mon
    assert m.given and e.data["goods"] and all(FG.is_forged(i) for i in e.data["goods"])
    game.player.gold = 99999
    answers(game, [4, 1])                                       # swap news, then hire
    EV.npc(game, e)
    assert e.data.get("news") and m in game.player.party + game.player.vault and m.wage
    assert e not in game.floor.entities


def test_prisoners_are_freed_and_grateful(game):
    RNG.seed(4)
    strong_party(game)
    e = place(game, DG.make_prisoners, 8)
    captive = e.data["captive"]
    answers(game, [])
    EV.npc(game, e)
    p = game.player
    if e not in game.floor.entities:                            # (the fight was won)
        assert captive in p.party + p.vault and captive.bond >= 15 and not captive.resentful


def test_a_ritual_runs_out_and_its_fiend_arrives(game):
    RNG.seed(5)
    e = place(game, DG.make_ritual, 12)
    fiend = e.data["fiend"]
    assert fiend.ctype == "Fiend" and fiend.elite
    e.data["turns"] = 2
    EV.ritual_tick(game)
    assert e in game.floor.entities
    EV.ritual_tick(game)
    assert e not in game.floor.entities
    assert any(x.kind == "monster" and x.mon is fiend for x in game.floor.entities)


def test_dragon_lair_sneak_or_fight(game, monkeypatch):
    RNG.seed(6)
    e = place(game, DG.make_lair, 10)
    assert e.data["dragon"].ctype == "Dragon"
    monkeypatch.setattr(EV, "d20", lambda adv=0: (20, [20]))
    from deepbound import skills as SK
    monkeypatch.setattr(SK, "d20", lambda adv=0: (20, [20]))      # (the stealth check rolls its own die)
    gold = game.player.run_gold
    answers(game, [0])
    EV.npc(game, e)
    assert game.player.run_gold == gold + e.data["gold"] // 2 and e not in game.floor.entities


def test_trader_sells_forged_arms(game):
    e = place(game, DG.make_trader, 14)
    assert len(e.data["goods"]) == 3 and all(FG.is_forged(i) for i in e.data["goods"])
    assert e.data["name"]


def test_wounded_delver_can_join(game):
    RNG.seed(7)
    game.start_run(6)
    m = DG.roll_person(6)
    e = DG.Entity("npc", game.pos[0], game.pos[1], "@", "red", dict(npc="wounded", used=False, mon=m))
    game.floor.entities.append(e)
    game.player.add_item("healing_draught")
    answers(game, [])
    EV.npc(game, e)
    assert m in game.player.party + game.player.vault and m.bond >= 15


def test_new_encounters_survive_saving(game):
    RNG.seed(8)
    game.start_run(14)
    ents = []
    for mk in (DG.make_adventurer, DG.make_prisoners, DG.make_ritual, DG.make_lair, DG.make_trader):
        ents.append(mk(14, *game.pos))
        game.floor.entities.append(ents[-1])
    d = game.save_dict()
    g2 = Game(game.ui)
    g2.load_dict(d)
    kinds = {e.data.get("npc") for e in g2.floor.entities if e.kind == "npc"}
    assert {"adventurer", "prisoners", "ritual", "lair", "trader"} <= kinds
    pr = [e for e in g2.floor.entities if e.data.get("npc") == "prisoners"][-1]      # (ours, not the floor's own)
    assert pr.data["captive"].given == ents[1].data["captive"].given
