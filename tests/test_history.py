"""Run history: every trip is recorded with how it ended, and the History screen shows them."""
from deepbound import history as HI
from deepbound.battle import Battle
from deepbound.monster import generate


def test_a_trip_home_is_recorded(game):
    p = game.player
    game.start_run(1)
    game.go_to_floor(3)
    p.run_gold = 40
    game.run["bound"] = 2
    game.return_to_town("safe")
    t = HI.trips(p)[0]
    assert (t["start"], t["deepest"], t["how"], t["gold"], t["bound"]) == (1, 3, "home", 40, 2)
    assert HI.totals(p)["home"] == 1 and HI.totals(p)["gold"] == 40


def test_a_wipe_records_what_did_it(game):
    p = game.player
    game.start_run(2)
    for m in p.party:
        m.hp = 1
    foe = generate("ratling", 20)
    b = Battle(game, [foe], kind="wild")
    b.run = lambda: setattr(b, "result", "lose") or "lose"
    game.fight(b)
    t = HI.trips(p)[0]
    assert t["how"] == "wipe" and t["fell_to"] == "a wild Ratling" and t["end"] == 2
    assert HI.totals(p)["killers"] == {"a wild Ratling": 1}


def test_the_history_keeps_the_newest_trips_but_counts_all(game):
    p = game.player
    for i in range(HI.KEEP + 5):
        p.runs += 1
        game.run = dict(start_floor=1)
        game.floor_no = 1
        HI.record(game, "home", 1)
    assert len(p.flags["history"]) == HI.KEEP and HI.totals(p)["trips"] == HI.KEEP + 5
    assert HI.trips(p)[0]["n"] == p.runs


def test_history_survives_save_and_load(game):
    from deepbound.game import Game
    game.start_run(1)
    game.return_to_town("safe")
    game.save()
    g2 = Game(game.ui)
    g2.load()
    assert HI.trips(g2.player) == HI.trips(game.player) and HI.totals(g2.player)["trips"] == 1


def test_the_history_screen_draws(game):
    from test_replay import headless
    game.start_run(1)
    game.return_to_town("safe")
    ui = headless(iter(["s", "\x1b"]).__next__)
    ui.game = game
    drawn = []
    put_mk = ui.put_mk
    ui.put_mk = lambda y, x, text, *a, **k: (drawn.append(text), put_mk(y, x, text, *a, **k))[1]
    ui.history_screen()
    assert any("Every trip so far" in t for t in drawn)
    assert any("Came home safe" in t for t in drawn)
