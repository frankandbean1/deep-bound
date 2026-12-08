"""Mouse support: clicks pick menu options and walk the map, through the real UI on a fake screen."""
import curses

import pytest

from deepbound import travel as TR
from test_replay import OutOfKeys, headless, new_game, replay


class Clicks:
    """Feeds the UI mouse events. Each entry is a function of the UI returning (x, y, button state) to
    click, or a plain key."""

    def __init__(self, monkeypatch, steps):
        self.steps, self.ui, self.pending = list(steps), None, None
        monkeypatch.setattr(curses, "getmouse", self.getmouse)

    def getmouse(self):
        x, y, bs = self.pending
        return 0, x, y, 0, bs

    def __call__(self):
        if not self.steps:
            return None
        s = self.steps.pop(0)
        if callable(s):
            self.pending = s(self.ui)
            return curses.KEY_MOUSE
        return s


def zone_at(ui, key):
    """The screen position of the clickable zone for `key`."""
    for y, x, h, w, k in ui.zones:
        if k == key:
            return x + 1, y
    raise AssertionError("no zone for %r in %r" % (key, [z[4] for z in ui.zones]))


def map_spot(ui, tile):
    """The screen position of a map tile."""
    for y, x, h, w, k in ui.zones:
        if callable(k):
            for sy in range(y, y + h):
                for sx in range(x, x + w):
                    if k(sx, sy) == "#tile:%d,%d" % tile:
                        return sx, sy
    raise AssertionError("the map isn't clickable")


def test_clicking_a_menu_option_picks_it(monkeypatch):
    clicks = Clicks(monkeypatch, [lambda ui: zone_at(ui, "#pick2") + (curses.BUTTON1_PRESSED,)])
    ui = headless(clicks)
    clicks.ui = ui
    assert ui.choose("Pick", ["a", "b", "c", "d"]) == 2


def test_the_wheel_moves_the_selection_and_right_click_goes_back(monkeypatch):
    down = getattr(curses, "BUTTON5_PRESSED", 0)
    if not down:
        pytest.skip("this curses has no wheel-down button")
    clicks = Clicks(monkeypatch, [lambda ui: (0, 0, down), "\n",
                                  lambda ui: (0, 0, curses.BUTTON3_PRESSED)])
    ui = headless(clicks)
    clicks.ui = ui
    assert ui.choose("Pick", ["a", "b", "c"]) == 1
    assert ui.choose("Pick", ["a", "b", "c"]) is None


def test_a_release_or_a_click_outside_a_menu_is_ignored(monkeypatch):
    clicks = Clicks(monkeypatch, [lambda ui: (0, 0, curses.BUTTON1_RELEASED),
                                  lambda ui: (0, 0, curses.BUTTON1_PRESSED), "3"])
    ui = headless(clicks)
    clicks.ui = ui
    assert ui.choose("Pick", ["a", "b", "c", "d"]) == 2


def far_tile(g):
    f, start = g.floor, tuple(g.pos)
    seen = [(x, y) for y in range(len(f.tiles)) for x in range(len(f.tiles[0])) if f.explored[y][x]]
    return max((t for t in seen if TR.bfs(g, lambda p, t=t: p == t)),
               key=lambda t: abs(t[0] - start[0]) + abs(t[1] - start[1]))


def click_map(monkeypatch, seed, prepare=None):
    clicks = Clicks(monkeypatch, [])
    ui = headless(clicks)
    clicks.ui = ui
    g = new_game(ui, seed)
    g.start_run(1)
    if prepare:
        prepare(g)
    far, start = far_tile(g), tuple(g.pos)
    assert far != start
    clicks.steps = [lambda ui: map_spot(ui, far) + (curses.BUTTON1_PRESSED,)]
    with pytest.raises(OutOfKeys):
        ui.main_loop()
    return g, start, far


def test_clicking_the_map_walks_there(monkeypatch):
    def quiet(g):
        g.floor.entities = [e for e in g.floor.entities if e.kind != "monster"]
        g.floor.reveal_all()
    g, start, far = click_map(monkeypatch, 7, quiet)
    assert tuple(g.pos) == far


def test_a_walk_stops_for_a_monster_and_replays_the_same(monkeypatch):
    g, start, far = click_map(monkeypatch, 7)
    assert tuple(g.pos) != start
    assert tuple(g.pos) == far or TR.threats(g)
    rec = g.run["replay"]
    assert "#tile:%d,%d" % far in rec["keys"]
    assert tuple(replay(rec).pos) == tuple(g.pos)


def test_clicking_someone_in_town_walks_over_and_talks(monkeypatch):
    clicks = Clicks(monkeypatch, [])
    ui = headless(clicks)
    clicks.ui = ui
    g = new_game(ui, 3)
    maren = next(n for n in g.town.npcs if n.id == "maren")
    talked = []
    g.town.talk = lambda n: talked.append(n.id)
    clicks.steps = [lambda ui: map_spot(ui, (maren.x, maren.y)) + (curses.BUTTON1_PRESSED,)]
    with pytest.raises(OutOfKeys):
        ui.main_loop()
    assert talked == ["maren"]
    assert max(abs(g.pos[0] - maren.x), abs(g.pos[1] - maren.y)) == 1


def test_clicking_a_building_walks_to_its_keeper(monkeypatch):
    clicks = Clicks(monkeypatch, [])
    ui = headless(clicks)
    clicks.ui = ui
    g = new_game(ui, 4)
    bx, by, bw, bh, npc = next(b for b in g.town.buildings if b[4].id == "garrick")
    talked = []
    g.town.talk = lambda n: talked.append(n.id)
    sign = (bx + bw // 2, by + bh // 2)                       # the middle of the HARNESS sign
    clicks.steps = [lambda ui: map_spot(ui, sign) + (curses.BUTTON1_PRESSED,)]
    with pytest.raises(OutOfKeys):
        ui.main_loop()
    assert talked == ["garrick"]
