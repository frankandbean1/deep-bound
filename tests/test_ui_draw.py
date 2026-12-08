"""The curses screens draw without errors (on a fake screen), for every kind of battle."""
import re

from deepbound.battle import Battle
from deepbound.monster import generate
from test_replay import headless


def test_every_kind_of_battle_draws(game):
    ui = headless()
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
