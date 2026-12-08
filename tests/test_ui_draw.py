"""The curses screens draw without errors (on a fake screen), for every kind of battle."""
import re

import pytest

from deepbound.battle import Battle
from deepbound.monster import generate
from test_replay import headless


@pytest.mark.parametrize("plain", [False, True])
def test_every_kind_of_battle_draws(game, plain):
    ui = headless()
    ui.settings["plain_lines"] = plain
    ui.set_lines()
    drawn = []
    put = ui.put
    ui.put = lambda y, x, text, *a, **k: (drawn.append(text), put(y, x, text, *a, **k))
    ui.game = game
    game.ui = game.controller = ui
    p = game.player
    p.party = [generate("emberkit", 8), generate("mossling", 8)]
    game.start_run(3)
    trainer = dict(name="Corvin", reward=50)
    for kind in ("wild", "trainer", "boss"):
        for double in (False, True):
            foes = [generate("ratling", 6), generate("gloop", 6)]
            b = Battle(game, foes, kind=kind, double=double, trainer=trainer if kind == "trainer" else None)
            ui.battle = b
            b.msg("Something happens.")
            drawn.clear()
            ui.draw_battle(b)
            screen = "".join(drawn)
            for m in (foes[0], p.party[0]):             # both sides are named, with their level
                assert "%s  Lv %d" % (re.sub(r"\{/?[a-z]*\}", "", m.label()), m.level) in screen, (kind, double)
            foes[0].hp = 0                      # a fainted team member shows as x
            ui.draw_battle(b)


def test_the_victory_screen_names_the_guardian_beaten(game):
    from deepbound import species as SP
    from deepbound.dungeon import make_guardian
    ui = headless()
    ui.game = game
    game.ui = game.controller = ui
    shown = []
    ui.dialog = lambda title, text, *a, **k: shown.append((title, text))
    game.start_run(1)
    game.go_to_floor(25)
    for sid in SP.BOSSES[25]:
        shown.clear()
        game.boss_down(make_guardian(sid, 25), bound=False)
        assert shown[-1][0] == "VICTORY" and SP.get(sid)["name"] in shown[-1][1]


def battle_ui(game, keys):
    ui = headless(iter(keys).__next__)
    ui.game = game
    game.ui = game.controller = ui
    p = game.player
    p.party = [generate("emberkit", 8), generate("mossling", 8)]
    game.start_run(3)
    b = Battle(game, [generate("ratling", 3)], kind="wild")
    game.battle_spot = (game.pos[0] + 1, game.pos[1])
    ui.battle_start(b)
    return ui, b


def test_tab_shows_the_map_mid_battle_and_goes_back(game):
    ui, b = battle_ui(game, ["\t", "x", "c", "1", "1"])         # Tab, any key, c (log style), Fight, technique
    maps = []
    draw_main = ui.draw_main
    ui.draw_main = lambda: (maps.append(ui.battle), draw_main())
    compact = ui.settings["compact"]
    act = ui.choose_action(b)
    assert act[0] == "tech"
    assert None in maps                         # the map was drawn, as the map (not under the battle)
    assert ui.battle is b                       # and the battle came back
    assert ui.settings["compact"] != compact    # c switched the log style from the menu


def test_the_end_of_battle_card_sums_up_what_happened(game):
    ui, b = battle_ui(game, [])
    foe = b.foe.mon
    b.result, b.defeated, b.gold_won = "win", [foe], 17
    b.log += ["Emberkit gains {cyan}30 XP{/}.", "Mossling gains {cyan}15 XP{/}.", "Emberkit gains {cyan}5 XP{/}.",
              "{yellow}Emberkit grew to level 9!{/}"]
    game.player.party[1].hp = 0
    text = "\n".join(ui.battle_results(b))
    assert "Defeated" in text and "Ratling" in text and "17" in text
    assert "Emberkit {cyan}+35{/}" in text and "Mossling {cyan}+15{/}" in text
    assert "grew to level 9" in text and "Fainted" in text


def test_the_map_log_dims_what_came_before_your_last_move(game):
    ui = headless()
    ui.game = game
    drawn = []
    ui.put_mk = lambda y, x, text, *a, **k: drawn.append(text)
    ui.log("an old message")
    ui.msg_mark = ui.msg_count
    ui.log("a {yellow}new{/} message")
    ui.draw_log(0, 20, 100, 6)
    assert "{gray}an old message{/}" in drawn
    assert "a {yellow}new{/} message" in drawn
