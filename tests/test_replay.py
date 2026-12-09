"""Replays: a run recorded key by key through the real curses UI (on a fake screen) plays back the same."""
import random
import sys

from deepbound import replay as RP
from deepbound import travel as TR
from deepbound.core import RNG
from deepbound.game import Game
from deepbound.ui import CursesUI


class OutOfKeys(BaseException):
    pass


class FakeScr:
    """Enough of a curses window for the UI to draw into nothing. Keys come from a function."""

    def __init__(self, keys=None):
        self.keys = keys

    def getmaxyx(self):
        return (40, 120)

    def get_wch(self):
        k = self.keys() if self.keys else None
        if k is None:
            raise OutOfKeys
        return k

    def getch(self):
        return -1

    def __getattr__(self, name):
        return lambda *a, **k: None


class HeadlessUI(CursesUI):
    def init_colors(self):
        self.attrs, self.has_color = {}, False

    def nap(self, ms):
        pass


MOVE_KEY = {(0, -1): "w", (0, 1): "s", (-1, 0): "a", (1, 0): "d", (-1, -1): "7", (1, -1): "9",
            (-1, 1): "1", (1, 1): "3"}


def at_map():
    """Is the UI waiting for a key in the main map loop (not in a menu or battle)?"""
    f = sys._getframe(1)
    while f and f.f_code.co_name in ("get_wch", "read_key", "key", "keys", "__call__"):
        f = f.f_back
    return f is not None and f.f_code.co_name == "main_loop"


class Player:
    """Plays with random keys for a while, then heads for the way out."""

    def __init__(self, ui, seed, wander, quit_after=None, limit=4000):
        self.ui, self.r, self.n = ui, random.Random(seed), 0
        self.wander, self.quit_after, self.limit = wander, quit_after, limit
        self.quit = False

    def __call__(self):
        g = self.ui.game
        self.n += 1
        if self.n > self.limit or g.mode != "dungeon":
            return None
        if self.quit_after is not None and self.n > self.quit_after and at_map():
            self.quit_after = None
            self.quit = True
            return "Q"
        if self.quit:
            self.quit = False
            return "\n"                                     # "Save and quit?" - Yes
        if not at_map():
            return self.r.choice(["\n", "\n", "\n", "1", "2", "\x1b"])
        if self.n < self.wander:
            return self.r.choice(["w", "a", "s", "d"] * 4 + ["o", "z"])     # (no Enter: it takes the stairs)
        path = TR.bfs(g, lambda t: any(e.kind == "exit" for e in g.floor.entities if (e.x, e.y) == t))
        if not path:
            return self.r.choice(["w", "a", "s", "d", "o"])
        nx, ny = path[0]
        return MOVE_KEY[(nx - g.pos[0], ny - g.pos[1])]


def headless(keys=None):
    ui = HeadlessUI(FakeScr(keys))
    return ui


def play(ui):
    try:
        ui.main_loop()
    except OutOfKeys:
        pass


def replay(rec):
    ui = headless()
    g = Game(ui)
    ui.game = g
    ui.replay_keys = list(rec["keys"])
    try:
        RP.prepare(g, rec)
        ui.main_loop()
    except RP.ReplayOver:
        pass
    return g


def new_game(ui, seed):
    RNG.seed(seed)
    g = Game(ui)
    ui.game = g
    g.new_game("Tester", "pseudodragon", path="sealwright", background="trapper")
    return g


def test_a_run_in_progress_replays_to_the_same_state():
    checked = 0
    for seed in range(1, 12):           # (the first two seeds whose random wander is still underway)
        ui = headless()
        ui.scr.keys = Player(ui, seed, wander=10 ** 6, limit=500)
        g = new_game(ui, seed)
        g.start_run(1)
        play(ui)
        if g.mode != "dungeon":
            continue
        rec = g.run["replay"]
        assert len(rec["keys"]) > 100
        assert RP.fingerprint(replay(rec)) == RP.fingerprint(g)
        checked += 1
        if checked == 2:
            break
    assert checked == 2


def test_a_finished_run_is_saved_and_checks_out():
    ui = headless()
    ui.scr.keys = Player(ui, 3, wander=120)
    g = new_game(ui, 3)
    g.start_run(1)
    play(ui)
    assert g.mode == "town"
    files = RP.listing()
    assert files
    rec = RP.load(files[0][0])
    assert rec["outcome"]["result"] in ("safe", "wipe") and rec["end"]
    assert replay(rec).replay_result is True
    rec["keys"] = rec["keys"][:-3]                  # a broken recording is caught
    assert replay(rec).replay_result is not True


def test_save_and_quit_mid_run_carries_on_recording():
    ui = headless()
    ui.scr.keys = Player(ui, 4, wander=80, quit_after=40)
    g = new_game(ui, 4)
    g.start_run(1)
    play(ui)                                        # stops at "Save and quit"
    assert g.mode == "dungeon"
    assert "Q" not in g.run["replay"]["keys"]
    RNG.seed(999)                                   # a new session: the save brings its dice back
    ui2 = headless()
    g2 = Game(ui2)
    ui2.game = g2
    g2.load()
    ui2.scr.keys = Player(ui2, 5, wander=0)
    play(ui2)
    assert g2.mode == "town"
    rec = RP.load(RP.listing()[0][0])
    assert replay(rec).replay_result is True


def test_old_replays_are_pruned(tmp_path):
    for i in range(RP.KEEP + 5):
        (tmp_path / ("%03d.json" % i)).write_text("{}")
    RP.prune(str(tmp_path))
    left = sorted(p.name for p in tmp_path.iterdir())
    assert len(left) == RP.KEEP and left[0] == "005.json"


def test_escape_menu_saves_and_goes_back_to_the_title():
    ui = headless()
    g = new_game(ui, 6)
    g.start_run(1)
    before = list(g.run["replay"]["keys"])
    keys = iter(["\x1b", "w", "w", "\n", "\n"])     # Menu, up twice (wraps to "Save and quit to title"), Yes
    ui.scr.keys = lambda: next(keys, None)
    assert ui.main_loop() == "title"
    assert g.run["replay"]["keys"] == before        # the menu's keys are not part of the run
    g2 = Game(headless())
    g2.load()
    assert g2.mode == "dungeon" and g2.floor_no == g.floor_no


def test_escape_menu_resumes_and_opens_screens():
    ui = headless()
    g = new_game(ui, 7)
    opened = []
    ui.party_screen = lambda: opened.append("party")
    keys = iter(["\x1b", "2", "\x1b", "\x1b", "1"])  # Menu > Party, back in the menu, Esc, Menu > Resume
    ui.scr.keys = lambda: next(keys, None)
    play(ui)
    assert opened == ["party"] and not g.over


def test_a_bind_into_a_full_party_can_swap_with_a_party_member():
    from deepbound.monster import Monster
    ui = headless()
    g = new_game(ui, 8)
    p = g.player
    while len(p.party) < 6:
        p.add_monster(Monster("rat", 1))
    out = p.party[2]
    new = Monster("bat", 1)
    keys = iter(["\n", "\n"] * 3)                     # (the name prompt, then Yes, then the third in the list)
    picks = []
    ui.choose_monster = lambda title, mons, cancel=True, compare=None: picks.append(compare) or 3
    ui.scr.keys = lambda: next(keys, None)
    g.on_bind(new)
    assert picks == [new] and p.party[2] is new and out in p.vault and new not in p.vault and len(p.party) == 6


def test_a_bind_into_a_full_party_can_go_to_the_menagerie():
    from deepbound.monster import Monster
    ui = headless()
    g = new_game(ui, 9)
    p = g.player
    while len(p.party) < 6:
        p.add_monster(Monster("rat", 1))
    party = list(p.party)
    new = Monster("bat", 1)
    keys = iter(["\n", "2"] + ["\n"] * 6)             # (the name prompt, then No, then any notes)
    ui.scr.keys = lambda: next(keys, None)
    g.on_bind(new)
    assert p.party == party and new in p.vault


def test_compare_shows_two_monsters_side_by_side():
    from deepbound.monster import Monster
    ui = headless()
    g = new_game(ui, 10)
    a, b = g.player.party[0], Monster("rat", 1)
    b.restore()
    rows = ui.compare_rows(a, b)
    labels = [r[0] for r in rows]
    assert {"Max HP", "AC", "Moves", "Gear", "Bond"} <= set(labels)
    hp = rows[labels.index("Max HP")]
    assert hp[3] == (1 if a.max_hp > b.max_hp else -1 if a.max_hp < b.max_hp else 0)
    keys = iter(["\x1b"])
    ui.scr.keys = lambda: next(keys, None)
    assert ui.choose_monster("Compare", [a], compare=b) is None      # (it draws without trouble)


def test_big_map_tiles_draw_and_click_two_columns_a_tile():
    ui = headless()
    g = new_game(ui, 11)
    g.start_run(1)
    ui.settings["big_tiles"] = True
    ui.draw_main()
    sx, sy = ui.map_xy(*g.pos)
    assert ui.tile_w() == 2 and ui.map_origin[4] == 2
    ox, oy, cx, cy, z = ui.map_origin
    assert (sx - ox) % 2 == 0 and g.pos[0] == cx + (sx - ox) // 2
    click = next(k for y, x, h, w, k in ui.zones if callable(k) and y <= sy < y + h and x <= sx + 1 < x + w)
    assert click(sx + 1, sy) == "#tile:%d,%d" % tuple(g.pos)      # (either column of the tile)


def test_the_browser_gets_a_music_mood():
    from deepbound import webcurses as WC
    scr = WC.Screen(30, 100)
    ui = CursesUI.__new__(CursesUI)
    ui.scr = scr
    ui.music("dungeon")
    assert scr.mood == "dungeon"


def test_menus_past_nine_take_two_digit_numbers():
    ui = headless()
    opts = ["Option %d" % n for n in range(1, 13)]
    for keys, want in ((["1", "2"], 11), (["5"], 4), (["1", "\n"], 0), (["1", "0"], 9)):
        it = iter(keys)
        ui.scr.keys = lambda: next(it, None)
        assert ui.choose("Pick", opts) == want


def test_new_game_setup_can_step_back():
    ui = headless()
    g = Game(ui)
    ui.game = g
    keys = iter(["\n", "A", "d", "a", "\n",          # first time; name Ada
                 "\n", "\x1b",                         # a path, then Esc at background: back to the path
                 "s", "\n", "\n", "\n", "\n",          # the second path, a background, difficulty, rules
                 "\n", "\n",                           # Pell's greeting, the companion
                 "2", "\n", "2", "\n"]                 # "Go back" to the companion, take it, Begin
                + ["\n"] * 8)
    ui.scr.keys = lambda: next(keys, None)
    assert ui.new_game_flow() is True
    from deepbound.summoner import PATHS
    assert g.player.name == "Ada" and g.player.path == sorted(PATHS)[1]


def test_esc_on_the_first_setup_step_goes_back_to_the_title():
    ui = headless()
    ui.game = Game(ui)
    keys = iter(["\x1b"])
    ui.scr.keys = lambda: next(keys, None)
    assert ui.new_game_flow() is False


def test_the_new_monster_heads_the_swap_list_and_can_stay_in_storage():
    from deepbound.monster import Monster
    ui = headless()
    g = new_game(ui, 12)
    p = g.player
    while len(p.party) < 6:
        p.add_monster(Monster("rat", 1))
    party = list(p.party)
    new = Monster("bat", 1)
    seen = []
    ui.choose_monster = lambda title, mons, cancel=True, compare=None: seen.append(mons[0]) or 0
    keys = iter(["\n", "\n"] + ["\n"] * 6)
    ui.scr.keys = lambda: next(keys, None)
    g.on_bind(new)
    assert seen == [new] and p.party == party and new in p.vault


def test_double_battle_menu_offers_undo():
    from deepbound.battle import Battle
    from deepbound.monster import generate
    ui = headless()
    g = new_game(ui, 13)
    g.player.party = [generate("ogre", 8), generate("ogre", 8)]
    g.start_run(8)
    b = Battle(g, [generate("goblin_warrior", 2), generate("goblin_warrior", 2)], kind="wild", double=True)
    ui.battle_start(b)
    b._ai, b.undo_name = 1, "Ogre"
    keys = iter(["\x1b"])
    ui.scr.keys = lambda: next(keys, None)
    assert ui.choose_action(b) == ("back",)
