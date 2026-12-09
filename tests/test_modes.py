"""Difficulty, run challenges and the Daily Delve."""
from deepbound import modes as MD
from deepbound.core import RNG
from deepbound.game import Game
from deepbound.monster import generate


def mon(sid="animated_armor", level=10):
    m = generate(sid, level)
    m.traits, m.ability, m.gear = [], m.sp["abilities"][0], ""
    m.restore()
    return m


# ---------------------------------------------------------------- difficulty
def hit(battle_for, diff):
    RNG.seed(4)
    a = mon()
    b = battle_for([a], mon("wolf"))
    b.player.flags["difficulty"] = diff
    from deepbound.battle import Battle
    b = Battle(b.game, [mon("wolf")])
    hp = a.hp
    b.deal_damage(None, b.ally, 20, "force", quiet=True)
    return hp - a.hp, b


def test_difficulty_scales_damage_taken_and_binding(battle_for):
    normal, bn = hit(battle_for, "normal")
    easy, be = hit(battle_for, "easy")
    hard, bh = hit(battle_for, "hard")
    assert (easy, normal, hard) == (15, 20, 25)
    dc = {k: b.bind_dc("clay_vessel")[0] for k, b in (("n", bn), ("e", be), ("h", bh))}
    assert dc["e"] == dc["n"] + 2 and dc["h"] == dc["n"] - 1
    assert ("difficulty", 2) in be.bind_dc("clay_vessel")[1]
    # foes are hit as hard as ever
    foe_hp = be.foe.mon.hp
    be.deal_damage(None, be.foe, 6, "force", quiet=True)
    assert foe_hp - be.foe.mon.hp == 6


def test_hard_pays_more_and_easy_keeps_items(game):
    p = game.player
    base = game.gold_mult()
    p.flags["difficulty"] = "hard"
    assert abs(game.gold_mult() - base * 1.25) < 1e-9
    p.flags["difficulty"] = "easy"
    p.add_item("antitoxin", 4)
    game.start_run(1)
    game.wipe()
    assert p.count("antitoxin") == 4
    p.flags["difficulty"] = "normal"
    game.start_run(1)
    game.wipe()
    assert p.count("antitoxin") == 0


# ---------------------------------------------------------------- challenges
def test_lone_binder_and_empty_pockets_give_everything_back(game):
    p = game.player
    p.party = [mon("pseudodragon"), mon("myconid_sprout"), mon("gargoyle")]
    lead, rest = p.party[0], p.party[1:]
    p.add_item("healing_draught", 3)
    had = dict(p.inv)
    game.start_run(1, challenges=["lone", "empty"])
    assert p.party == [lead] and p.inv == {}
    p.add_item("antitoxin")                     # something found on the way
    p.run_gold = 100
    game.save()                                 # what was held survives a save mid-run
    g2 = Game(game.ui)
    g2.load()
    g2.return_to_town("safe")
    p2 = g2.player
    assert [m.uid for m in p2.party] == [lead.uid] + [m.uid for m in rest]
    assert p2.count("healing_draught") == had["healing_draught"] and p2.count("antitoxin") == had.get("antitoxin", 0) + 1
    assert p2.gold - p.gold == 100 + 75         # +50% and +25%
    assert p2.stats["challenge_runs"] == 1


def test_a_wipe_on_lone_binder_spares_the_ones_at_home(game):
    p = game.player
    p.party = [mon("pseudodragon"), mon("myconid_sprout")]
    home = p.party[1]
    game.start_run(1, challenges=["lone"])
    game.wipe()
    assert home.uid in [m.uid for m in p.party] and home.uid not in [m.uid for m in p.lost]


def test_oathbound_forbids_binding(battle_for):
    b = battle_for([mon()], mon("wolf"))
    b.game.run["challenges"] = ["oath"]
    from deepbound.battle import Battle
    b = Battle(b.game, [mon("wolf")])
    n = b.player.count("clay_vessel")
    assert b.no_bind_reason()
    b.attempt_bind("clay_vessel")
    assert b.player.count("clay_vessel") == n and not b.bound_all


def test_wild_surge_raises_wild_levels(game):
    from deepbound import dungeon as DG

    for seed in range(30):
        with MD.seeded(seed):
            a = DG.roll_wild(6)
        with MD.seeded(seed):
            b = DG.roll_wild(6, bonus=2)
        assert b.level == min(20, a.level + 2)
    game.run = dict(start_floor=1, challenges=["surge"])
    f = DG.generate_floor(6, game)
    assert f.level_bonus == 2 and DG.Floor.from_dict(f.to_dict()).level_bonus == 2
    game.run = dict(start_floor=1)
    assert DG.generate_floor(6, game).level_bonus == 0


# ---------------------------------------------------------------- the Daily Delve
def test_daily_floors_match_whatever_came_before(game):
    p = game.player
    p.party = [mon("pseudodragon")]
    RNG.seed(1)
    game.start_run(1, daily="2026-03-04")
    a = (game.floor.tiles, [(e.kind, e.x, e.y) for e in game.floor.entities], [m.sid for m in p.party])
    game.return_to_town("safe")
    RNG.seed(999)
    game.start_run(1, daily="2026-03-04")
    b = (game.floor.tiles, [(e.kind, e.x, e.y) for e in game.floor.entities], [m.sid for m in p.party])
    assert a == b
    game.return_to_town("safe")
    # planning a delve never moves the main random stream
    RNG.seed(5)
    x = RNG.random()
    RNG.seed(5)
    MD.daily_plan("2026-03-04")
    MD.daily_team("2026-03-04")
    assert RNG.random() == x
    plans = {str(MD.daily_plan("2026-03-%02d" % d)) for d in range(1, 15)}
    assert len(plans) > 5                       # and the days differ


def test_daily_loans_a_team_and_hands_back_your_own(game):
    p = game.player
    mine = [mon("pseudodragon"), mon("myconid_sprout")]
    p.party = list(mine)
    p.add_item("recall_scroll", 2)
    vessels = p.count("clay_vessel")
    game.start_run(5, daily="2026-03-04")
    assert game.floor_no == 1                       # a delve always starts at the top
    loaners = list(p.party)
    assert len(loaners) == MD.DAILY_TEAM and all(m.level == MD.DAILY_LEVEL for m in loaners)
    assert p.count("recall_scroll") == 0 and p.count("clay_vessel") == MD.DAILY_KIT["clay_vessel"]
    caught = mon("gray_ooze", 3)
    p.party.append(caught)                          # bound on the way
    p.add_item("antitoxin")
    game.run["bound"] = 1
    game.go_to_floor(2)
    game.save()
    g2 = Game(game.ui)
    g2.load()
    g2.return_to_town("safe")
    p2 = g2.player
    assert [m.uid for m in p2.party] == [m.uid for m in mine]
    assert caught.uid in [m.uid for m in p2.vault]
    assert not {m.uid for m in loaners} & {m.uid for m in p2.vault + p2.party}
    assert p2.count("recall_scroll") == 2 and p2.count("antitoxin") >= 1 and p2.count("clay_vessel") == vessels
    assert MD.daily_best(p2, "2026-03-04") == 100 + 25 + 50


def test_a_daily_wipe_loses_nothing_of_yours(game):
    p = game.player
    mine = [mon("pseudodragon")]
    p.party = list(mine)
    p.add_item("greater_draught", 2)
    game.start_run(1, daily="2026-03-04")
    game.wipe()
    assert [m.uid for m in p.party] == [m.uid for m in mine]
    assert p.lost == [] and p.count("greater_draught") == 2
    assert MD.daily_best(p, "2026-03-04") == 0
