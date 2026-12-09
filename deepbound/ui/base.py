"""Low-level drawing, generic menus and dialogs, and text helpers shared by every screen."""
import curses
import re

from collections import deque

from .. import replay as RP, settings as SETTINGS, techniques as TQ
from ..battle import is_area, partner_only, targets_ally
from ..conditions import cond_color, cond_label
from ..theme import colors as theme_colors
from ..core import DTYPE_COLOR, MARK_RE, dice_text, fmt_mod, strip_markup


MOVES = {
    "up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0),
    "w": (0, -1), "s": (0, 1), "a": (-1, 0), "d": (1, 0),
    "W": (0, -1), "S": (0, 1), "A": (-1, 0), "D": (1, 0),
    "8": (0, -1), "2": (0, 1), "4": (-1, 0), "6": (1, 0),
    "7": (-1, -1), "9": (1, -1), "1": (-1, 1), "3": (1, 1),
    "home": (-1, -1), "ppage": (1, -1), "end": (-1, 1), "npage": (1, 1),
}

# Lines, bars and marks. FANCY uses box-drawing characters; PLAIN is for terminals that can't show
# them (chosen automatically when the terminal isn't UTF-8, or with the "Simple lines" option).
FANCY = dict(tl="\u250c", tr="\u2510", bl="\u2514", br="\u2518", h="\u2500", v="\u2502", lt="\u251c",
             rt="\u2524", tt="\u252c", bt="\u2534", full="\u2588", empty="\u2591", alive="\u25cf",
             down="\u25cb", dot="\u00b7", arrow="\u25b6", heavy="\u2550", wall="\u2593", floor="\u00b7")
PLAIN = dict(tl="+", tr="+", bl="+", br="+", h="-", v="|", lt="+", rt="+", tt="+", bt="+", full="#", empty=".",
             alive="o", down="x", dot="-", arrow=">", heavy="=", wall="#", floor=".")


def unicode_ok(scr):
    """Can this screen show box-drawing characters? (Browser: yes. Terminal: if it's UTF-8, or on Windows,
    where curses writes wide characters.)"""
    import os
    import locale
    if type(scr).__module__.endswith("webcurses"):
        return True
    if os.name == "nt":
        return True
    try:
        return "utf" in (locale.nl_langinfo(locale.CODESET) or "").lower().replace("-", "")
    except (AttributeError, ValueError):
        return False


# rarity as a letter, so it never depends on colour alone
RARITY_TAG = {"Common": "C", "Uncommon": "U", "Rare": "R", "Very Rare": "V", "Legendary": "L"}

KEYNAMES = {
    curses.KEY_UP: "up", curses.KEY_DOWN: "down", curses.KEY_LEFT: "left", curses.KEY_RIGHT: "right",
    curses.KEY_ENTER: "enter", 10: "enter", 13: "enter", 27: "esc", curses.KEY_BACKSPACE: "backspace",
    127: "backspace", 8: "backspace", curses.KEY_HOME: "home", curses.KEY_END: "end",
    curses.KEY_PPAGE: "ppage", curses.KEY_NPAGE: "npage", 9: "tab", curses.KEY_RESIZE: "resize",
    curses.KEY_A1: "home", curses.KEY_A3: "ppage", curses.KEY_C1: "end", curses.KEY_C3: "npage",
}

COLOR_IDS = {"white": 1, "red": 2, "green": 3, "yellow": 4, "blue": 5, "magenta": 6, "cyan": 7, "gray": 8, "dim": 9,
             "stone": 10, "lit": 11, "deep": 12}

LOGO = [
    r" ___  ___ ___ ___ ___  ___  _   _ _  _ ___  ",
    r"|   \| __| __| _ \ _ )/ _ \| | | | \| |   \ ",
    r"| |) | _|| _||  _/ _ \ (_) | |_| | .` | |) |",
    r"|___/|___|___|_| |___/\___/ \___/|_|\_|___/ ",
]



def number_key(typed, k, count):
    """A digit typed in a numbered menu of `count` options. Returns (digits still being typed, index to
    select or None). A number that can't grow any longer picks at once: in a menu of 12, "5" picks 5,
    "1" moves to 1 and waits (it may be 10, 11 or 12), then "2" picks 12, or Enter picks 1."""
    digits = typed + k
    if int(digits) > count or int(digits) == 0:
        digits = k if k != "0" else ""
    if not digits:
        return "", None
    n = int(digits)
    if n > count:
        return "", None
    return (digits if n * 10 <= count else ""), n - 1

class BaseUI:
    records_keys = True         # runs played through this UI are recorded for replays

    def __init__(self, scr):
        self.scr = scr
        self.replay_keys = None     # while watching a replay: the keys still to play
        self.replay_delay = 60      # ms between replayed keys
        self.game = None
        self.msgs = deque(maxlen=300)
        self.battle = None
        self.blog = []
        self.unpaused = 0
        self.settings = SETTINGS.load()
        self.bg_fn = None
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        scr.keypad(True)
        self.zones = []             # clickable parts of the screen as drawn now (see zone())
        self.map_origin = None      # (screen x, screen y, map x, map y) of the map's top-left, as last drawn
        self.blog_round = 0
        self.round_at = {}
        self.shown_hp = {}
        self.battle_waiting = False         # a battle pause is waiting for any key
        self.msg_count = 0                  # messages logged so far, and how many there were when the
        self.msg_mark = 0                   # last key was pressed on the map (newer ones are drawn bright)
        self.battle_hp0 = {}
        self.set_mouse(self.settings["mouse"])
        self.unicode = unicode_ok(scr)
        self.in_browser = type(scr).__module__.endswith("webcurses")     # (playing through webplay.py)
        self.set_lines()
        self.init_colors()

    def cue(self, name):
        """Ask for a sound or effect ("dice", "hit", "crit", "miss", "faint", "bind", "levelup", "victory",
        "defeat", "encounter", "milestone"). The browser plays them; a terminal has none."""
        f = getattr(self.scr, "cue", None)
        if f is not None:
            f(name)

    def music(self, mood):
        """Set the browser's music: "title", "town", "dungeon", "battle", "boss" or "" for none."""
        f = getattr(self.scr, "set_mood", None)
        if f is not None:
            f(mood)

    def tile_w(self):
        """Screen columns per dungeon tile: 2 with Big map tiles on, else 1."""
        g = getattr(self, "game", None)
        return 2 if self.settings.get("big_tiles") and g is not None and g.mode == "dungeon" else 1

    def map_xy(self, x, y):
        """Where map tile (x, y) is on screen, as the map was last drawn (None if it hasn't been)."""
        if self.map_origin is None:
            return None
        ox, oy, cx, cy = self.map_origin[:4]
        z = self.map_origin[4] if len(self.map_origin) > 4 else 1
        return ox + (x - cx) * z, oy + y - cy

    def set_lines(self):
        self.gl = PLAIN if self.settings["plain_lines"] or not self.unicode else FANCY

    # ================================================================ settings
    @property
    def fast(self):
        return self.settings["speed"] == "fast"

    @property
    def speed(self):
        return self.settings["speed"]

    def cycle_speed(self):
        """Battle speed: slow -> normal -> fast -> slow. Saves it and returns the new speed."""
        order = SETTINGS.SPEEDS
        self.settings["speed"] = order[(order.index(self.settings["speed"]) + 1) % len(order)]
        if self.replay_keys is None:
            SETTINGS.save(self.settings)
        return self.settings["speed"]

    def toggle(self, key):
        """Flip an on/off setting, save it, and return the new value."""
        self.settings[key] = not self.settings[key]
        if self.replay_keys is None:
            SETTINGS.save(self.settings)
        return self.settings[key]

    def option_applies(self, key):
        """Is this setting worth showing here? Some only do something in a terminal, or with the dungeon
        colours, so they're hidden where they can't matter."""
        can_theme = getattr(self, "has_color", False) and getattr(curses, "COLORS", 0) >= 256
        if key in ("plain_lines", "mouse"):
            return not self.in_browser and (key == "mouse" or self.unicode)
        if key == "classic_colors":
            return not self.in_browser and can_theme
        if key == "colorblind":
            return can_theme and not self.settings["classic_colors"]
        return True

    def options_screen(self):
        names = {"speed": "Battle speed", "compact": "Battle log", "mouse": "Mouse",
                 "plain_lines": "Simple lines", "classic_colors": "Classic colours",
                 "colorblind": "Colour-blind colours", "big_tiles": "Big map tiles"}
        descs = {"speed": "{yellow}Slow{/}: battle messages appear one at a time, and the battle waits for a "
                          "key after each turn.\n\n{yellow}Normal{/}: each message appears at once, and the "
                          "battle waits for a key after each turn.\n\n{yellow}Fast{/}: no waiting; a whole turn "
                          "appears at once.\n\nf changes it any time, in battle or on the map.",
                 "classic_colors": "Use your terminal's own bright colours instead of the game's dim dungeon "
                                   "colours (parchment, old gold, oxblood, moss...). The dungeon colours need a "
                                   "terminal with 256 colours; the browser always has them.",
                 "colorblind": "Colours chosen to stay apart for every kind of colour blindness: health bars go "
                               "{green}green{/}, {yellow}gold{/}, {red}red{/}; rarities and damage types use the same "
                               "set. (Rarity also always shows a letter: C U R V L.) Needs the dungeon colours, "
                               "so it doesn't apply with Classic colours on.",
                 "plain_lines": "Draw boxes and health bars with plain characters (+-| and #) instead of "
                                "solid lines. Turn this on if your window shows boxes or question marks "
                                "where lines should be.",
                 "big_tiles": "Draw each dungeon tile two columns wide, so the map looks square and closer: "
                              "bigger and easier to read, showing less of the floor at once. (In the browser, "
                              "the A+ and A- buttons also change the size of everything.)",
                 "mouse": "Click a menu option to choose it, or a spot on the map to walk there (a monster or "
                          "person next to you: walk into them). Right-click goes back, and the wheel scrolls "
                          "menus.\n\nTurn it off to select text in the window with the mouse.",
                 "compact": "{yellow}Short{/}: what happens, without the dice. [d20 15 +7 = 22 vs AC 16] Hit! "
                            "becomes the damage line alone, and saves read 'saves.' or 'fails its save.'\n\n"
                            "{yellow}Full{/}: every dice roll, modifier and DC.\n\n"
                            "Both are always kept, so you can switch at any time, even mid-battle with c."}
        keys = [k for k in names if self.option_applies(k)]
        game = getattr(self, "game", None)
        p = game.player if game is not None and getattr(game, "player", None) else None
        i = 0
        while True:
            opts = ["%s: %s" % (names[k], self.settings[k] if k == "speed" else ("short" if self.settings[k] else "full")
                                    if k == "compact" else ("ON" if self.settings[k] else "off")) for k in keys]
            if p is not None:
                from ..modes import DIFFICULTY, difficulty_id
                opts.append("Difficulty: %s" % DIFFICULTY[difficulty_id(p)]["name"])
                opts.append("Tips: %s" % ("ON" if p.flags.get("tips") else "off"))

            def desc(j):
                if j < len(keys):
                    return descs[keys[j]]
                if j == len(keys) + 1:
                    return ("Tips for new players. Short tips the first time things happen: your first battle, a monster weak enough "
                            "to bind, the stairs, coming home. Each shows once. Turning them back on shows the "
                            "ones you haven't seen.")
                return DIFFICULTY[difficulty_id(p)]["desc"] + "\n\n{gray}For this save only. Enter to change it.{/}"

            def detail(j, y, x, w, h):
                self.detail_text(["{yellow}%s{/}" % strip_markup(opts[j]), ""] + desc(j).split("\n"), y, x, w, h)
            i = self.list_screen("Options", opts, detail, start=i,
                                 hint="{yellow}Enter{/} change   {yellow}Esc{/} done")
            if i is None:
                return
            if i == len(keys) + 1:
                p.flags["tips"] = not p.flags.get("tips")
                continue
            if i >= len(keys):
                p.flags["difficulty"] = self.choose_difficulty(difficulty_id(p))
                continue
            if keys[i] == "speed":
                self.cycle_speed()
                continue
            self.toggle(keys[i])
            if keys[i] == "mouse":
                self.set_mouse(self.settings["mouse"])
            if keys[i] == "plain_lines":
                self.set_lines()
            if keys[i] in ("classic_colors", "colorblind"):
                self.init_colors()

    # ================================================================ mouse
    def set_mouse(self, on):
        try:
            curses.mousemask(curses.ALL_MOUSE_EVENTS if on else 0)
            curses.mouseinterval(0)             # report presses at once instead of waiting for a click
        except (curses.error, AttributeError):
            pass

    def zone(self, y, x, h, w, key):
        """Make part of the screen clickable until the next key is read: a click there reads as `key` (a
        string), or as key(screen_x, screen_y) if it's a function. Zones added later sit on top."""
        self.zones.append((y, x, h, w, key))

    def mouse_key(self):
        """What a mouse event means as a key: a zone's key, "#click" for a left click anywhere else, "esc"
        for a right click, "#wheelup" / "#wheeldown" for the wheel, or None to ignore it."""
        try:
            _, mx, my, _, bs = curses.getmouse()
        except curses.error:
            return None
        if bs & getattr(curses, "BUTTON4_PRESSED", 0):
            return "#wheelup"
        if bs & getattr(curses, "BUTTON5_PRESSED", 0):
            return "#wheeldown"
        if bs & (curses.BUTTON3_PRESSED | curses.BUTTON3_CLICKED):
            return "esc"
        if not bs & (curses.BUTTON1_PRESSED | curses.BUTTON1_CLICKED):
            return None
        for y, x, h, w, key in reversed(self.zones):
            if y <= my < y + h and x <= mx < x + w:
                return key(mx, my) if callable(key) else key
        return "#click"

    # ================================================================ low level
    def init_colors(self):
        self.has_color = curses.has_colors()
        self.attrs = {}
        if self.has_color:
            curses.start_color()
            try:
                curses.use_default_colors()
                bg = -1
            except curses.error:
                bg = curses.COLOR_BLACK
            base = {"white": curses.COLOR_WHITE, "red": curses.COLOR_RED, "green": curses.COLOR_GREEN,
                    "yellow": curses.COLOR_YELLOW, "blue": curses.COLOR_BLUE, "magenta": curses.COLOR_MAGENTA,
                    "cyan": curses.COLOR_CYAN, "gray": 8 if curses.COLORS >= 16 else curses.COLOR_WHITE}
            base["dim"] = base["gray"]
            base["stone"] = base["lit"] = curses.COLOR_WHITE
            base["deep"] = base["gray"]
            self.themed = curses.COLORS >= 256 and not self.settings["classic_colors"]
            theme = theme_colors(self.settings["colorblind"])
            for name, cid in COLOR_IDS.items():
                fg = theme[name][0] if self.themed else base[name]
                try:
                    curses.init_pair(cid, fg, bg)
                except curses.error:
                    curses.init_pair(cid, curses.COLOR_WHITE, curses.COLOR_BLACK)
            for name, cid in COLOR_IDS.items():
                a = curses.color_pair(cid)
                if not self.themed:         # (the dungeon theme is meant to stay dim: no bright bold)
                    if name in ("red", "green", "yellow", "blue", "magenta", "cyan"):
                        a |= curses.A_BOLD
                    if name in ("gray", "dim", "deep") and curses.COLORS < 16:
                        a |= curses.A_DIM
                self.attrs[name] = a
        else:
            self.themed = False
            for name in COLOR_IDS:
                self.attrs[name] = curses.A_DIM if name in ("gray", "dim", "deep") else 0
        self.attrs["bold"] = curses.A_BOLD
        self.attrs["plain"] = 0

    def A(self, name):
        return self.attrs.get(name, 0)

    def size(self):
        return self.scr.getmaxyx()

    def put(self, y, x, text, attr=0, maxw=None):
        H, W = self.size()
        if y < 0 or y >= H or x >= W:
            return
        if x < 0:
            text = text[-x:]
            x = 0
        lim = W - x - (1 if y == H - 1 else 0)
        if maxw is not None:
            lim = min(lim, maxw)
        if lim <= 0:
            return
        try:
            self.scr.addstr(y, x, text[:lim], attr)
        except curses.error:
            pass

    def put_mk(self, y, x, text, maxw=None, base="white", extra=0):
        """Write text with {color}...{/} markup. Returns printed width."""
        H, W = self.size()
        lim = (W - x) if maxw is None else min(maxw, W - x)
        pos = 0
        color = base
        for part in re.split(r"(\{/?[a-z]*\})", text):
            if not part:
                continue
            m = MARK_RE.fullmatch(part)
            if m:
                color = base if m.group(1) == "/" else m.group(1)
                continue
            if pos >= lim:
                break
            seg = part[:lim - pos]
            self.put(y, x + pos, seg, self.A(color) | extra)
            pos += len(seg)
        return pos

    def wrap(self, text, width):
        width = max(4, width)
        out = []
        for para in text.split("\n"):
            lines, cur, curlen, active = [], "", 0, None
            for tok in re.split(r"(\{/?[a-z]*\})", para):
                if not tok:
                    continue
                if MARK_RE.fullmatch(tok):
                    cur += tok
                    active = None if tok == "{/}" else tok
                    continue
                for w in re.split(r"( )", tok):
                    if not w:
                        continue
                    while len(w) > width:
                        room = width - curlen
                        if room <= 0:
                            lines.append(cur + ("{/}" if active else ""))
                            cur, curlen = active or "", 0
                            continue
                        cur += w[:room]
                        curlen += room
                        w = w[room:]
                    if curlen + len(w) > width and curlen > 0:
                        lines.append(cur.rstrip() + ("{/}" if active else ""))
                        cur, curlen = active or "", 0
                        if w == " ":
                            continue
                    cur += w
                    curlen += len(w)
            lines.append(cur)
            out.extend(lines)
        return out

    def box(self, y, x, h, w, title=None, attr=None, clear=True):
        attr = self.A("gray") if attr is None else attr
        if clear:
            for yy in range(y, y + h):
                self.put(yy, x, " " * w)
        gl = self.gl
        self.put(y, x, gl["tl"] + gl["h"] * (w - 2) + gl["tr"], attr)
        for yy in range(y + 1, y + h - 1):
            self.put(yy, x, gl["v"], attr)
            self.put(yy, x + w - 1, gl["v"], attr)
        self.put(y + h - 1, x, gl["bl"] + gl["h"] * (w - 2) + gl["br"], attr)
        if title:
            self.put(y, x + 2, " ", attr)
            n = self.put_mk(y, x + 3, title, maxw=w - 6, base="yellow")
            self.put(y, x + 3 + n, " ", attr)

    def key(self):
        if self.replay_keys is not None:
            return self.replay_key()
        k = self.read_key()
        self.zones = []
        RP.record(self.game, k)
        return k

    def any_key(self):
        """Wait for a key or a click (the mouse wheel doesn't count)."""
        while True:
            k = self.key()
            if not k.startswith("#wheel") and k != "resize":
                return k

    def replay_key(self):
        """The next recorded key, after a pause the viewer controls: space pauses, + and - change the
        speed, q or Esc stops."""
        while self.replay_keys and self.replay_keys[0].startswith("~"):
            self.replay_keys.pop(0)          # a stop marker nothing asked for
        if not self.replay_keys:
            raise RP.ReplayOver()
        H, W = self.size()
        bar = " REPLAY  %d keys left  space pause  +/- speed  q stop " % len(self.replay_keys)
        self.put(H - 1, max(0, W - len(bar) - 1), bar, self.A("cyan") | curses.A_REVERSE)
        self.scr.refresh()
        paused = False
        while True:
            self.scr.timeout(-1 if paused else self.replay_delay)
            c = self.scr.getch()
            self.scr.timeout(-1)
            if c in (ord("q"), ord("Q"), 27):
                raise RP.ReplayOver()
            if c == ord(" "):
                paused = not paused
                continue
            if c in (ord("+"), ord("=")):
                self.replay_delay = max(0, self.replay_delay // 2)
            elif c in (ord("-"), ord("_")):
                self.replay_delay = min(1000, max(20, self.replay_delay * 2))
            if not paused:
                return self.replay_keys.pop(0)

    def nap(self, ms):
        curses.napms(ms)

    def auto_interrupt(self, step):
        """Should auto-explore stop at this step? Live, when a key is waiting (and the recording notes
        the step); in a replay, where the recording says it did."""
        tok = "~stop:%d" % step
        if self.replay_keys is not None:
            if self.replay_keys and self.replay_keys[0] == tok:
                self.replay_keys.pop(0)
                return True
            return False
        while True:
            c = self.scr.getch()
            if c == -1:
                return False
            if c == curses.KEY_MOUSE and self.mouse_key() in (None, "#wheelup", "#wheeldown"):
                continue            # (the release that ends the click that started the walk)
            RP.record(self.game, tok)
            return True

    def read_key(self):
        while True:
            try:
                ch = self.scr.get_wch()
            except curses.error:
                continue
            except KeyboardInterrupt:
                return "esc"
            if isinstance(ch, str):
                o = ord(ch) if len(ch) == 1 else 0
                if o in KEYNAMES:
                    return KEYNAMES[o]
                return ch
            if ch == curses.KEY_RESIZE:
                curses.update_lines_cols()
                return "resize"             # (whatever is waiting redraws itself at the new size)
            if ch == curses.KEY_MOUSE:
                k = self.mouse_key()
                if k is None:
                    continue
                return k
            return KEYNAMES.get(ch, str(ch))

    def bar(self, cur, mx, width):
        mx = max(1, mx)
        n = int(round(width * max(0, cur) / mx))
        frac = cur / mx
        color = "green" if frac > 0.5 else ("yellow" if frac > 0.25 else "red")
        return "{%s}%s{/}{gray}%s{/}" % (color, self.gl["full"] * n, self.gl["empty"] * (width - n))

    def rule(self, y, x, w, title=None, attr=None, joined=False):
        """A horizontal line, optionally with a title in it; joined: it meets a box's sides."""
        attr = self.A("gray") if attr is None else attr
        gl = self.gl
        line = gl["h"] * w
        if joined:
            line = gl["lt"] + gl["h"] * (w - 2) + gl["rt"]
        self.put(y, x, line, attr)
        if title:
            self.put(y, x + 2, " ", attr)
            n = self.put_mk(y, x + 3, title, maxw=w - 6, base="yellow")
            self.put(y, x + 3 + n, " ", attr)

    def dots(self, mons):
        """A party at a glance: a filled mark for each monster still standing, a hollow one for each down."""
        return "".join("{green}%s{/}" % self.gl["alive"] if m.hp > 0 else "{red}%s{/}" % self.gl["down"]
                       for m in mons)

    # ================================================================ generic modals
    def redraw_bg(self):
        self.scr.erase()
        if self.bg_fn is not None:
            self.bg_fn()
        elif self.battle is not None:
            self.draw_battle(self.battle)
        elif self.game is not None and self.game.player is not None:
            self.draw_main()

    def log(self, text):
        self.msgs.append(text)
        self.msg_count += 1

    def show_tip(self, tid, **fmt):
        from .. import tips as TP
        title, text = TP.take(self.game.player, tid, **fmt)
        self.dialog("Tip: " + title, text)

    def dialog(self, speaker, text):
        H, W = self.size()
        w = min(W - 4, 72)
        lines = self.wrap(text, w - 4)
        page = max(3, H - 8)
        i = 0
        while True:
            chunk = lines[i:i + page]
            self.redraw_bg()
            h = len(chunk) + 4
            y = max(0, (H - h) // 2)
            x = (W - w) // 2
            self.box(y, x, h, w, speaker or None, self.A("yellow"))
            for j, l in enumerate(chunk):
                self.put_mk(y + 2 + j - 1 + 1, x + 2, l, maxw=w - 4)
            more = i + page < len(lines)
            self.put(y + h - 1, x + w - 18, " [more...] " if more else " [any key] ", self.A("gray"))
            self.scr.refresh()
            self.any_key()
            if not more:
                return
            i += page

    def choose(self, title, options, desc=None, cancel=True, anchor="center", start=0, keys=()):
        """Pick one of options: returns its index, None if cancelled, or one of `keys` (key names that
        close the menu and are handed back as they are, such as "tab")."""
        if not options:
            return None
        H, W = self.size()
        sel = max(0, min(start, len(options) - 1))
        top = 0
        typed = ""                              # digits typed so far, for menus of 10 or more
        while True:
            H, W = self.size()
            self.redraw_bg()
            nw = len(str(len(options)))          # (room for the biggest number: 1-9, or 10 and up)
            ow = max(len(strip_markup(o)) for o in options) + 6 + nw
            w = min(W - 2, max(len(strip_markup(title)) + 6, ow, 46 if desc else 24))
            dlines = []
            if desc:
                try:
                    text = desc(sel) or ""
                    dlines = self.wrap(text, w - 4) if text.strip() else []
                except Exception:
                    dlines = []
                # short menus can give their description more room
                dlines = dlines[:max(1, H // 3, H - 7 - len(options))]
            maxrows = max(3, H - 6 - (len(dlines) + 1 if dlines else 0))
            rows = min(len(options), maxrows)
            h = rows + 2 + (len(dlines) + 1 if dlines else 0)
            if anchor == "br":
                y, x = H - h, W - w
            else:
                y, x = max(0, (H - h) // 2), max(0, (W - w) // 2)
                if self.bg_fn == getattr(self, "draw_logo", None):      # (on the title screen: below the logo)
                    y = max(y, min(getattr(self, "logo_bottom", 0) + 1, H - h))
            if sel < top:
                top = sel
            if sel >= top + rows:
                top = sel - rows + 1
            self.box(y, x, h, w, title, self.A("cyan"))
            for r in range(rows):
                i = top + r
                if i >= len(options):
                    break
                label = options[i]
                self.zone(y + 1 + r, x + 1, 1, w - 2, "#pick%d" % i)
                num = "%*d " % (nw, i + 1)
                lx = x + 4 + nw
                if i == sel:
                    self.put(y + 1 + r, x + 1, " " * (w - 2), curses.A_REVERSE)
                    self.put(y + 1 + r, x + 2, ">" + num, curses.A_REVERSE | curses.A_BOLD)
                    self.put_mk(y + 1 + r, lx, label, maxw=w - 3 - (lx - x), extra=curses.A_REVERSE)
                else:
                    self.put(y + 1 + r, x + 2, " " + num, self.A("gray"))
                    self.put_mk(y + 1 + r, lx, label, maxw=w - 3 - (lx - x))
            if top > 0:
                self.put(y, x + w - 4, "^", self.A("yellow"))
            if top + rows < len(options):
                self.put(y + h - 1 - (len(dlines) + 1 if dlines else 0), x + w - 4, "v", self.A("yellow"))
            if dlines:
                yy = y + rows + 1
                self.rule(yy, x, w, joined=True, attr=self.A("cyan"))
                for j, l in enumerate(dlines):
                    self.put_mk(yy + 1 + j, x + 2, l, maxw=w - 4)
            self.scr.refresh()
            k = self.key()
            if k in keys:
                return k
            if k.startswith("#pick"):
                return int(k[5:])
            if len(k) == 1 and k.isdigit():
                typed, n = number_key(typed, k, len(options))
                if n is not None:
                    if typed:                   # (could still grow: "1" of 12 may become 10-12)
                        sel = n
                    else:
                        return n
                continue
            typed = ""
            if k in ("up", "w", "k", "#wheelup"):
                sel = (sel - 1) % len(options)
            elif k in ("down", "s", "j", "#wheeldown"):
                sel = (sel + 1) % len(options)
            elif k == "ppage":
                sel = max(0, sel - rows)
            elif k == "npage":
                sel = min(len(options) - 1, sel + rows)
            elif k in ("enter", " ", "e"):
                return sel
            elif k in ("esc", "q", "backspace") and cancel:
                return None

    def confirm(self, text):
        return self.choose(strip_markup(text) if len(strip_markup(text)) < 60 else "Confirm",
                           ["Yes", "No"], desc=(lambda i: text) if len(strip_markup(text)) >= 60 else None) == 0

    def ask_text(self, prompt, default="", cancel=False):
        """Type a short text. Enter accepts; Esc skips (gives ""), or with cancel=True goes back (None)."""
        H, W = self.size()
        buf = default
        w = min(W - 4, max(len(prompt) + 6, 40))
        while True:
            self.redraw_bg()
            y, x = H // 2 - 2, (W - w) // 2
            self.box(y, x, 4, w, prompt, self.A("cyan"))
            self.put(y + 1, x + 2, "> " + buf + "_", self.A("bold"))
            self.put(y + 2, x + 2, "Enter to accept, Esc to %s" % ("go back" if cancel else "skip"), self.A("gray"))
            self.scr.refresh()
            k = self.key()
            if k == "enter":
                return buf.strip()
            if k == "esc":
                return None if cancel else ""
            if k == "backspace":
                buf = buf[:-1]
            elif len(k) == 1 and k.isprintable() and len(buf) < 16:
                buf += k

    # ================================================================ monster text helpers
    def tech_line(self, m, tid, with_uses=True):
        t = m.armed(TQ.get(tid))
        tier = m.tier
        focus = m.focus if m.tech_stat(t) in ("INT", "WIS", "CHA") else 0
        parts = []
        if t.kind == "attack":
            hit = m.prof + m.tmod(t) + m.hit_bonus + t.bonus + focus
            dmg = dice_text(t.dice, tier, m.tmod(t) + m.trait_sum("dmg") + t.bonus)
            if "chromatic" in t.flags:
                dt = "best type"
            else:
                dt = "{%s}%s{/}" % (DTYPE_COLOR.get(t.dtype, "white"), t.dtype)
            parts.append("%s to hit, %s%s %s" % (fmt_mod(hit), "%dx " % t.hits if t.hits > 1 else "", dmg, dt))
            if t.extra:
                parts.append("+%s {%s}%s{/}" % (dice_text(t.extra[0], tier), DTYPE_COLOR.get(t.extra[1], "white"),
                                                t.extra[1]))
        elif t.kind == "auto":
            parts.append("%dx %s {magenta}force{/}, never misses" % (t.hits, dice_text(t.dice, tier)))
        elif t.kind == "save":
            dc = 8 + m.prof + m.tmod(t) + focus
            s = "DC %d %s save" % (dc, t.save)
            if t.dice:
                dd = "1d8/1d12" if "death_knell" in t.flags else dice_text(t.dice, tier)
                s += ", %s {%s}%s{/}%s" % (dd, DTYPE_COLOR.get(t.dtype, "white"), t.dtype, " (half)" if t.half else "")
            parts.append(s)
        elif t.kind == "heal":
            parts.append("heals %s" % dice_text(t.dice, tier, m.tmod(t)))
        elif t.kind == "temphp":
            parts.append("+%s temp HP" % dice_text(t.dice, tier, m.tmod(t)))
        elif t.kind in ("buff", "curse"):
            parts.append("%s %s" % ("self:" if t.kind == "buff" else "foe:", cond_label(t.cond)))
        if t.cond and t.kind in ("attack", "save"):
            ch = "" if t.chance >= 1 else " %d%%" % int(t.chance * 100)
            parts.append("{%s}%s{/}%s" % (cond_color(t.cond), cond_label(t.cond).lower(), ch))
        if t.mastery:
            parts.append("{gray}%s{/}" % t.mastery)
        if t.prio > 0:
            parts.append("fast")
        if with_uses:
            if t.recharge:
                parts.append("{yellow}Recharge %d-6%s{/}" % (t.recharge, "" if m.uses.get(tid, 0) > 0 else " (spent)"))
            elif t.uses:
                parts.append("%d/%d uses" % (m.uses.get(tid, 0), m.max_uses(tid)))
            else:
                parts.append("{gray}at-will{/}")
        return ", ".join(parts)

    def tech_desc(self, m, tid):
        t = TQ.get(tid)
        area = " {gray}(Area: in a double battle it hits both foes for 75%.){/}" if is_area(t) else ""
        if targets_ally(t) and not partner_only(t):
            area = " {gray}(In a double battle you can use it on your partner.){/}"
        if "concentration" in t.flags:
            area += " {magenta}Concentration:{/}{gray} it lasts while the caster keeps its focus (damage forces a " \
                    "CON save), and the caster can hold only one such spell at a time.{/}"
        return "{cyan}%s{/} - %s\n%s%s" % (t.name, self.tech_line(m, tid), self.tech_blurb(m, tid), area)

    @staticmethod
    def tech_blurb(m, tid):
        """A technique's description as this monster uses it: weapon techniques name the weapon it holds."""
        t = TQ.get(tid)
        if "weapon" not in t.flags:
            return t.desc
        if m.weapon:
            from .. import items as IT_
            two = "Two swings" if tid == "extra_attack" else "Strikes"
            return "%s with its %s." % (two, IT_.name(m.weapon))
        return "%s bare-handed: it holds no weapon." % ("Two blows" if tid == "extra_attack" else "Strikes")
