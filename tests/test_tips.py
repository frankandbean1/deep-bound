"""Tips for new players: each shows once, at its moment, and only when tips are on."""
from deepbound import tips as TP
from deepbound.battle import Battle
from deepbound.monster import generate
from test_replay import Player, headless, new_game, play


def test_every_tip_has_a_title_and_text():
    for tid, (title, text) in TP.TIPS.items():
        assert title and len(text) > 40, tid


def test_tips_follow_a_first_trip_and_show_once():
    for seed in range(7, 17):                                   # (a random walk that meets a monster)
        ui = headless()
        shown = []
        dialog = ui.dialog
        ui.dialog = lambda who, text, shown=shown, dialog=dialog: (shown.append(who), dialog(who, text))
        ui.scr.keys = Player(ui, seed, wander=60)
        g = new_game(ui, seed)
        g.player.flags["tips"] = True
        g.start_run(1)
        play(ui)
        tips = [w[5:] for w in shown if w.startswith("Tip: ")]
        assert tips[0] == "The Undervault"
        assert len(tips) == len(set(tips))                      # never twice
        if "Your first battle" in tips:
            break
    assert "Your first battle" in tips
    assert set(g.player.flags["tips_seen"]) >= {"dungeon", "battle"}


def test_no_tips_unless_turned_on():
    ui = headless()
    shown = []
    ui.dialog = lambda who, text: shown.append(who)
    ui.scr.keys = Player(ui, 7, wander=60)
    g = new_game(ui, 7)
    g.start_run(1)
    play(ui)
    assert not [w for w in shown if w.startswith("Tip: ")]


def test_battle_tips_come_at_the_right_moment(game):
    p = game.player
    p.flags["tips"] = True
    game.start_run(1)
    foe = generate("ratling", 3)
    b = Battle(game, [foe], kind="wild")
    assert TP.battle_tip(b) == "battle"
    TP.take(p, "battle")
    assert "monster" in TP.seen(p)                              # a first battle covers "walk into it"
    assert TP.battle_tip(b) is None                             # healthy foe: nothing to say yet
    foe.hp = foe.max_hp // 3
    assert TP.battle_tip(b) == "bind"
    TP.take(p, "bind")
    b.ally.mon.hp = 1
    assert TP.battle_tip(b) == "battle_hurt"
    rival = Battle(game, [generate("ratling", 3)], kind="trainer", trainer=dict(name="X", reward=1))
    rival.foe.mon.hp = 1
    p.flags["tips_seen"].remove("bind")
    assert TP.battle_tip(rival) != "bind"                       # can't bind a rival's monster


def test_a_replay_shows_the_same_tips():
    from test_replay import replay
    from deepbound import replay as RP
    ui = headless()
    ui.scr.keys = Player(ui, 8, wander=120)
    g = new_game(ui, 8)
    g.player.flags["tips"] = True
    g.start_run(1)
    play(ui)
    rec = RP.load(RP.listing()[0][0])
    assert replay(rec).replay_result is True
