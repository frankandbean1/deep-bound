"""Curses front-end: map view, battle screen, menus, sheets."""
import curses
import re
from collections import deque

from .core import (MARK_RE, strip_markup, ABILS, ABIL_NAMES, fmt_mod, dice_text, RARITY_COLOR, DTYPE_COLOR,
                   xp_to_next, MAX_LEVEL, MAX_FLOOR, PARTY_MAX)
from . import species as SP
from . import techniques as TQ
from . import items as IT
from .conditions import CONDITIONS, cond_label, cond_color
from .traits import TRAITS, ability_name, ability_desc, FIELD_SKILLS
from .art import portrait
from .battle import targets_foe, is_area
from .monster import GRADE_COLOR, BOND_LEVELS
from . import dungeon as DG
from . import town as TOWN

MOVES = {
    "up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0),
    "w": (0, -1), "s": (0, 1), "a": (-1, 0), "d": (1, 0),
    "W": (0, -1), "S": (0, 1), "A": (-1, 0), "D": (1, 0),
    "8": (0, -1), "2": (0, 1), "4": (-1, 0), "6": (1, 0),
    "7": (-1, -1), "9": (1, -1), "1": (-1, 1), "3": (1, 1),
    "home": (-1, -1), "ppage": (1, -1), "end": (-1, 1), "npage": (1, 1),
}

# rarity as a letter, so it never depends on colour alone
RARITY_TAG = {"Common": "C", "Uncommon": "U", "Rare": "R", "Very Rare": "V", "Legendary": "L"}

KEYNAMES = {
    curses.KEY_UP: "up", curses.KEY_DOWN: "down", curses.KEY_LEFT: "left", curses.KEY_RIGHT: "right",
    curses.KEY_ENTER: "enter", 10: "enter", 13: "enter", 27: "esc", curses.KEY_BACKSPACE: "backspace",
    127: "backspace", 8: "backspace", curses.KEY_HOME: "home", curses.KEY_END: "end",
    curses.KEY_PPAGE: "ppage", curses.KEY_NPAGE: "npage", 9: "tab", curses.KEY_RESIZE: "resize",
    curses.KEY_A1: "home", curses.KEY_A3: "ppage", curses.KEY_C1: "end", curses.KEY_C3: "npage",
}

COLOR_IDS = {"white": 1, "red": 2, "green": 3, "yellow": 4, "blue": 5, "magenta": 6, "cyan": 7, "gray": 8}

LOGO = [
    r" ___  ___ ___ ___ ___  ___  _   _ _  _ ___  ",
    r"|   \| __| __| _ \ _ )/ _ \| | | | \| |   \ ",
    r"| |) | _|| _||  _/ _ \ (_) | |_| | .` | |) |",
    r"|___/|___|___|_| |___/\___/ \___/|_|\_|___/ ",
]


class CursesUI:
    def __init__(self, scr):
        self.scr = scr
        self.game = None
        self.msgs = deque(maxlen=300)
        self.battle = None
        self.blog = []
        self.unpaused = 0
        self.fast = False
        self.bg_fn = None
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        scr.keypad(True)
        self.init_colors()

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
                    "cyan": curses.COLOR_CYAN}
            for name, cid in COLOR_IDS.items():
                if name == "gray":
                    fg = 8 if curses.COLORS >= 16 else curses.COLOR_WHITE
                else:
                    fg = base[name]
                try:
                    curses.init_pair(cid, fg, bg)
                except curses.error:
                    curses.init_pair(cid, curses.COLOR_WHITE, curses.COLOR_BLACK)
            for name, cid in COLOR_IDS.items():
                a = curses.color_pair(cid)
                if name in ("red", "green", "yellow", "blue", "magenta", "cyan"):
                    a |= curses.A_BOLD
                if name == "gray" and curses.COLORS < 16:
                    a |= curses.A_DIM
                self.attrs[name] = a
            self.attrs["dim"] = curses.color_pair(COLOR_IDS["gray"]) | (curses.A_DIM if curses.COLORS < 16 else 0)
        else:
            for name in list(COLOR_IDS) + ["dim"]:
                self.attrs[name] = curses.A_DIM if name in ("gray", "dim") else 0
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
        self.put(y, x, "+" + "-" * (w - 2) + "+", attr)
        for yy in range(y + 1, y + h - 1):
            self.put(yy, x, "|", attr)
            self.put(yy, x + w - 1, "|", attr)
        self.put(y + h - 1, x, "+" + "-" * (w - 2) + "+", attr)
        if title:
            self.put(y, x + 2, " ", attr)
            n = self.put_mk(y, x + 3, title, maxw=w - 6, base="yellow")
            self.put(y, x + 3 + n, " ", attr)

    def key(self):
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
                self.redraw_bg()
                self.scr.refresh()
                continue
            return KEYNAMES.get(ch, str(ch))

    def bar(self, cur, mx, width):
        mx = max(1, mx)
        n = int(round(width * max(0, cur) / mx))
        frac = cur / mx
        color = "green" if frac > 0.5 else ("yellow" if frac > 0.25 else "red")
        return "{%s}%s{/}{gray}%s{/}" % (color, "#" * n, "." * (width - n))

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
            self.key()
            if not more:
                return
            i += page

    def choose(self, title, options, desc=None, cancel=True, anchor="center", start=0):
        if not options:
            return None
        H, W = self.size()
        sel = max(0, min(start, len(options) - 1))
        top = 0
        while True:
            H, W = self.size()
            self.redraw_bg()
            ow = max(len(strip_markup(o)) for o in options) + 7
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
                num = ("%d " % (i + 1)) if i < 9 else "  "
                if i == sel:
                    self.put(y + 1 + r, x + 1, " " * (w - 2), curses.A_REVERSE)
                    self.put(y + 1 + r, x + 2, ">" + num, curses.A_REVERSE | curses.A_BOLD)
                    self.put_mk(y + 1 + r, x + 5, label, maxw=w - 7, extra=curses.A_REVERSE)
                else:
                    self.put(y + 1 + r, x + 2, " " + num, self.A("gray"))
                    self.put_mk(y + 1 + r, x + 5, label, maxw=w - 7)
            if top > 0:
                self.put(y, x + w - 4, "^", self.A("yellow"))
            if top + rows < len(options):
                self.put(y + h - 1 - (len(dlines) + 1 if dlines else 0), x + w - 4, "v", self.A("yellow"))
            if dlines:
                yy = y + rows + 1
                self.put(yy, x + 1, "-" * (w - 2), self.A("gray"))
                for j, l in enumerate(dlines):
                    self.put_mk(yy + 1 + j, x + 2, l, maxw=w - 4)
            self.scr.refresh()
            k = self.key()
            if k in ("up", "w", "k"):
                sel = (sel - 1) % len(options)
            elif k in ("down", "s", "j"):
                sel = (sel + 1) % len(options)
            elif k == "ppage":
                sel = max(0, sel - rows)
            elif k == "npage":
                sel = min(len(options) - 1, sel + rows)
            elif k in ("enter", " ", "e"):
                return sel
            elif k in ("esc", "q", "backspace") and cancel:
                return None
            elif len(k) == 1 and k.isdigit() and k != "0":
                n = int(k) - 1
                if n < len(options):
                    return n

    def confirm(self, text):
        return self.choose(strip_markup(text) if len(strip_markup(text)) < 60 else "Confirm",
                           ["Yes", "No"], desc=(lambda i: text) if len(strip_markup(text)) >= 60 else None) == 0

    def ask_text(self, prompt, default=""):
        H, W = self.size()
        buf = default
        w = min(W - 4, max(len(prompt) + 6, 40))
        while True:
            self.redraw_bg()
            y, x = H // 2 - 2, (W - w) // 2
            self.box(y, x, 4, w, prompt, self.A("cyan"))
            self.put(y + 1, x + 2, "> " + buf + "_", self.A("bold"))
            self.put(y + 2, x + 2, "Enter to accept, Esc to skip", self.A("gray"))
            self.scr.refresh()
            k = self.key()
            if k == "enter":
                return buf.strip()
            if k == "esc":
                return ""
            if k == "backspace":
                buf = buf[:-1]
            elif len(k) == 1 and k.isprintable() and len(buf) < 16:
                buf += k

    # ================================================================ monster text helpers
    def mon_line(self, m, idx=None, lead=False):
        hp = "{red}FAINTED{/}" if m.hp <= 0 else "%3d/%-3d" % (m.hp, m.max_hp)
        star = "{yellow}*{/}" if m.gleaming else " "
        return "%s%s%-16s Lv%-2d %s  %s %s" % (
            "{yellow}>{/}" if lead else " ", star, m.name[:16], m.level, hp,
            "{%s}%s{/}" % (RARITY_COLOR[m.rarity], m.rarity[:4]), m.ctype)

    def tech_line(self, m, tid, with_uses=True):
        t = TQ.get(tid)
        tier = m.tier
        parts = []
        if t.kind == "attack":
            hit = m.prof + m.mod(t.stat) + m.hit_bonus
            dmg = dice_text(t.dice, tier, m.mod(t.stat) + m.trait_sum("dmg"))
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
            dc = 8 + m.prof + m.mod(t.stat)
            s = "DC %d %s save" % (dc, t.save)
            if t.dice:
                dd = "1d8/1d12" if "death_knell" in t.flags else dice_text(t.dice, tier)
                s += ", %s {%s}%s{/}%s" % (dd, DTYPE_COLOR.get(t.dtype, "white"), t.dtype, " (half)" if t.half else "")
            parts.append(s)
        elif t.kind == "heal":
            parts.append("heals %s" % dice_text(t.dice, tier, m.mod(t.stat)))
        elif t.kind == "temphp":
            parts.append("+%s temp HP" % dice_text(t.dice, tier, m.mod(t.stat)))
        elif t.kind in ("buff", "curse"):
            parts.append("%s %s" % ("self:" if t.kind == "buff" else "foe:", cond_label(t.cond)))
        if t.cond and t.kind in ("attack", "save"):
            ch = "" if t.chance >= 1 else " %d%%" % int(t.chance * 100)
            parts.append("{%s}%s{/}%s" % (cond_color(t.cond), cond_label(t.cond).lower(), ch))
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
        return "{cyan}%s{/} - %s\n%s%s" % (t.name, self.tech_line(m, tid), t.desc, area)

    # ================================================================ main view
    def draw_main(self):
        g = self.game
        H, W = self.size()
        side = 32 if W >= 96 else 27
        logh = 7 if H >= 30 else 6
        mw, mh = W - side, H - logh - 1
        self.draw_status(W)
        if g.mode == "town":
            self.draw_town(0, 1, mw, mh)
        else:
            self.draw_floor(0, 1, mw, mh)
        self.draw_sidebar(mw, 1, side, mh)
        self.draw_log(0, H - logh, W, logh)

    def draw_status(self, W):
        g = self.game
        p = g.player
        if g.mode == "town":
            loc = "{yellow}Lanternfall{/}"
        else:
            name, color = SP.biome_for(g.floor_no)
            loc = "{%s}Floor %d{/} - %s" % (color, g.floor_no, name)
        gold = "{yellow}%dg{/}" % p.gold + (" {yellow}(+%d carried){/}" % p.run_gold if p.run_gold else "")
        s = " %s   %s   Rank %d %s   [?] help" % (loc, gold, p.rank(), p.rank_title())
        self.put(0, 0, " " * W, curses.A_REVERSE)
        self.put_mk(0, 0, s, extra=curses.A_REVERSE)

    def cam(self, px, py, mw, mh, W_, H_):
        cx = max(0, min(W_ - mw, px - mw // 2)) if W_ > mw else -((mw - W_) // 2)
        cy = max(0, min(H_ - mh, py - mh // 2)) if H_ > mh else -((mh - H_) // 2)
        return cx, cy

    def draw_floor(self, ox, oy, mw, mh):
        g = self.game
        f = g.floor
        px, py = g.pos
        cx, cy = self.cam(px, py, mw, mh, DG.W, DG.H)
        _, bcol = SP.biome_for(g.floor_no)
        from .layouts import HAZARDS, biome_index
        hcol = HAZARDS[biome_index(g.floor_no)][1]
        nose = g.field_active("keen_nose")
        tsense = g.field_active("treasure_sense")
        gsense = g.field_active("gleam_sense")
        for sy in range(mh):
            y = cy + sy
            if not (0 <= y < DG.H):
                continue
            for sx in range(mw):
                x = cx + sx
                if not (0 <= x < DG.W):
                    continue
                ch = f.tiles[y][x]
                vis = (x, y) in f.visible
                if not f.explored[y][x]:
                    continue
                if vis:
                    if ch == "#":
                        a = self.A("white")
                    elif ch == ".":
                        a = self.A("gray")
                    elif ch == ">":
                        a = self.A("yellow") | curses.A_BOLD
                    elif ch == "~":
                        a = self.A(hcol)
                    else:
                        a = self.A(bcol)
                else:
                    a = self.A("dim")
                self.put(oy + sy, ox + sx, ch, a)
        for e in f.entities:
            vis = (e.x, e.y) in f.visible
            sx, sy = e.x - cx, e.y - cy
            if not (0 <= sx < mw and 0 <= sy < mh):
                continue
            if e.kind == "trap" and e.hidden:
                continue
            show = vis
            dim = False
            if not vis and nose and e.kind in ("monster", "boss"):
                show, dim = True, True
            if not vis and tsense and e.kind in ("chest", "item", "gold"):
                show, dim = True, True
            if not vis and gsense and e.kind == "monster" and e.mon.gleaming:
                show, dim = True, False
            if not vis and e.kind == "monster" and e.data.get("beacon"):
                show, dim = True, False
            if not vis and f.explored[e.y][e.x] and e.kind in ("fountain", "shrine", "waystone", "exit"):
                show, dim = True, True
            if not show:
                continue
            a = self.A(e.color)
            if e.kind == "boss":
                a |= curses.A_BOLD | curses.A_REVERSE
            elif e.kind == "monster" and e.mon.gleaming and not dim:
                a |= curses.A_BOLD | curses.A_UNDERLINE
            if dim:
                a = self.A("dim")
            self.put(oy + sy, ox + sx, e.glyph, a)
        self.put(oy + py - cy, ox + px - cx, "@", self.A("white") | curses.A_BOLD)

    def draw_town(self, ox, oy, mw, mh):
        g = self.game
        t = g.town
        px, py = g.pos
        cx, cy = self.cam(px, py, mw, mh, TOWN.TW, TOWN.TH)
        for sy in range(mh):
            y = cy + sy
            if not (0 <= y < TOWN.TH):
                continue
            for sx in range(mw):
                x = cx + sx
                if not (0 <= x < TOWN.TW):
                    continue
                ch = t.grid[y][x]
                if ch == '"':
                    a = self.A("green")
                elif ch == "T":
                    a = self.A("green") | curses.A_BOLD
                elif ch in "+-|":
                    a = self.A("yellow")
                elif ch == "#":
                    a = self.A("gray")
                elif ch == "D":
                    a = self.A("red")
                elif ch == ">":
                    a = self.A("cyan") | curses.A_BOLD
                elif ch in "o=":
                    a = self.A("gray")
                elif ch == ".":
                    a = self.A("dim")
                elif ch.isalpha():
                    a = self.A("white") | curses.A_BOLD
                else:
                    a = 0
                self.put(oy + sy, ox + sx, ch, a)
        for n in t.npcs:
            self.put(oy + n.y - cy, ox + n.x - cx, "@", self.A(n.color) | curses.A_BOLD)
        self.put(oy + py - cy, ox + px - cx, "@", self.A("white") | curses.A_BOLD | curses.A_REVERSE)

    def draw_sidebar(self, x, y, w, h):
        g = self.game
        p = g.player
        for yy in range(y, y + h):
            self.put(yy, x, "|", self.A("gray"))
        x += 2
        w -= 3
        row = y
        self.put(row, x, "PARTY", self.A("yellow"))
        row += 1
        lead = p.first_healthy()
        for m in p.party:
            if row >= y + h - 1:
                break
            star = "{yellow}*{/}" if m.gleaming else ""
            mark = "{yellow}>{/}" if m is lead else " "
            self.put_mk(row, x, "%s{%s}%s{/}%s %s" % (mark, m.color, m.name[:w - 9], star, "Lv%d" % m.level),
                        maxw=w)
            row += 1
            bw = max(5, w - 11)
            if m.hp <= 0:
                self.put_mk(row, x + 1, "{red}fainted{/}", maxw=w)
            else:
                self.put_mk(row, x + 1, self.bar(m.hp, m.max_hp, bw) + " %d/%d" % (m.hp, m.max_hp), maxw=w)
            row += 1
        row += 1
        if g.mode == "town":
            n = g.town.adjacent_npc()
            if n and row < y + h - 3:
                self.put_mk(row, x, "{%s}%s{/}" % (n.color, n.name), maxw=w)
                row += 1
                for l in self.wrap(n.title, w)[:2]:
                    self.put_mk(row, x, "{gray}%s{/}" % l, maxw=w)
                    row += 1
                self.put_mk(row, x, "{gray}(walk into them to talk){/}", maxw=w)
                row += 1
            elif row < y + h - 2:
                for l in self.wrap("{gray}Walk into townsfolk (@) to talk. The well ({cyan}>{/}{gray}) leads down into the Undervault.{/}", w)[:4]:
                    self.put_mk(row, x, l, maxw=w)
                    row += 1
            return
        f = g.floor
        from .layouts import LAYOUTS, CONDITIONS
        if row < y + h - 4:
            self.put_mk(row, x, "{gray}%s{/}" % LAYOUTS[f.layout][0], maxw=w)
            row += 1
            for c in f.mods:
                self.put_mk(row, x, "{magenta}%s{/}" % CONDITIONS[c][0], maxw=w)
                row += 1
            row += 1
        vis = []
        for e in f.entities:
            if e.kind in ("monster", "boss") and (e.x, e.y) in f.visible and not e.data.get("lurker"):
                vis.append(e)
        if vis and row < y + h - 1:
            self.put(row, x, "IN SIGHT", self.A("yellow"))
            row += 1
            for e in vis[:max(0, y + h - row - 4)]:
                m = e.mon
                known = p.dex(m.sid)["seen"]
                nm = m.sp["name"] if known else "???"
                bound = "{green}+{/}" if p.dex(m.sid)["bound"] else " "
                star = "{yellow}*{/}" if m.gleaming else ""
                tag = "G" if e.kind == "boss" else RARITY_TAG[m.rarity]
                pack = "{cyan}+1{/}" if e.data.get("pack") is not None else ""
                self.put_mk(row, x, "{%s}%s{/} %s%s%s Lv%d {%s}[%s]{/}%s" % (
                    e.color, e.glyph, bound, nm[:w - 18], star, m.level, RARITY_COLOR[m.rarity], tag, pack), maxw=w)
                row += 1
            row += 1
        eff = []
        if g.run.get("lure"):
            eff.append("{magenta}Lure %d{/}" % g.run["lure"])
        if g.run.get("ward"):
            eff.append("{cyan}Ward %d{/}" % g.run["ward"])
        if f.torch:
            eff.append("{yellow}Torch{/}")
        fields = sorted({m.field for m in p.party if m.hp > 0 and m.field})
        if fields:
            eff.append("{green}%s{/}" % ", ".join(FIELD_SKILLS[s][0] for s in fields))
        if f.boss_alive:
            eff.append("{red}Guardian awake{/}")
        for l in self.wrap(" ".join(eff), w):
            if row >= y + h:
                break
            self.put_mk(row, x, l, maxw=w)
            row += 1
        here = [e for e in f.entities_at(*g.pos) if e.kind != "trap"]
        if g.pos == f.stairs and row < y + h:
            self.put_mk(row, x, "{yellow}Stairs down: press >{/}", maxw=w)

    def draw_log(self, x, y, w, h):
        self.put(y, x, "-" * w, self.A("gray"))
        lines = []
        for m in list(self.msgs)[-h * 2:]:
            lines.extend(self.wrap(m, w - 2))
        lines = lines[-(h - 1):]
        for i, l in enumerate(lines):
            self.put_mk(y + 1 + i, x + 1, l, maxw=w - 2)

    # ================================================================ main loop
    def main_loop(self):
        g = self.game
        while True:
            if g.over:
                return
            self.redraw_bg()
            self.scr.refresh()
            k = self.key()
            if k in MOVES:
                dx, dy = MOVES[k]
                g.try_move(dx, dy)
            elif k in (">", "enter") and g.mode == "dungeon":
                if tuple(g.pos) == tuple(g.floor.stairs):
                    g.descend()
                elif k == ">":
                    self.auto_move("stairs")
            elif k == "o" and g.mode == "dungeon":
                self.auto_move("explore")
            elif k == "l" and g.mode == "dungeon":
                self.look_mode()
            elif k in (".", "5", "z") and g.mode == "dungeon":
                g.end_turn()
            elif k == "i":
                self.inventory_screen()
            elif k == "p":
                self.party_screen()
            elif k == "b":
                self.bestiary_screen()
            elif k == "j":
                self.quest_screen()
            elif k == "c":
                self.summoner_screen()
            elif k == "m":
                self.log_screen()
            elif k == "?":
                self.help_screen()
            elif k == "f":
                self.fast = not self.fast
                self.log("Fast battle text: %s" % ("ON" if self.fast else "OFF"))
            elif k == "Q":
                if self.confirm("Save and quit?"):
                    g.save()
                    return

    def auto_move(self, mode):
        """Auto-explore or travel to the stairs, one step at a time, until something worth
        stopping for happens or a key is pressed."""
        from . import travel as TR
        g = self.game
        if TR.threats(g):
            names = ", ".join(e.mon.label() for e in TR.threats(g)[:3])
            self.log("{yellow}Not with monsters in sight!{/} (%s)" % names)
            return
        reason = None
        self.scr.nodelay(True)
        try:
            for _ in range(600):
                feats = TR.visible_features(g) if g.mode == "dungeon" else set()
                reason = g.auto_step(mode)
                if reason is not None:
                    break
                self.redraw_bg()
                self.scr.refresh()
                curses.napms(12)
                if self.scr.getch() != -1:
                    reason = "interrupted"
                    break
        finally:
            self.scr.nodelay(False)
        if g.mode != "dungeon" or reason in ("left", "fight", None):
            return
        if reason == "done":
            self.log("Nothing left to explore here. Press {yellow}>{/} to head for the stairs.")
        elif reason == "unknown":
            self.log("You haven't found the stairs yet. Press {yellow}o{/} to explore.")
        elif reason == "arrived":
            self.log("You reach the stairs. Press {yellow}>{/} again to descend.")
        elif reason == "threat":
            self.log("{yellow}You spot %s.{/}" % ", ".join(e.mon.label() for e in TR.threats(g)[:3]))
        elif reason == "feature":
            f = g.floor
            new = [e for e in f.entities if id(e) in TR.visible_features(g) - feats]
            names = {"chest": "a chest", "fountain": "a fountain", "shrine": "a shrine", "waystone": "a waystone",
                     "cage": "a caged monster", "npc": "someone", "boss": "the floor's guardian"}
            self.log("You spot %s." % ", ".join(sorted({names.get(e.kind, e.kind) for e in new})) if new
                     else "You spot something.")
        elif reason == "hurt":
            self.log("{red}Something hurt you - stopping.{/}")

    def describe_tile(self, x, y):
        """One-line description of what's at a map tile, for look mode."""
        g = self.game
        f = g.floor
        p = g.player
        if not f.explored[y][x]:
            return "{gray}Unexplored.{/}"
        vis = (x, y) in f.visible
        out = []
        for e in f.entities_at(x, y):
            if e.kind == "trap" and e.hidden:
                continue
            if e.kind in ("monster", "boss"):
                if not vis and not e.data.get("beacon") and not (e.mon.gleaming and g.field_active("gleam_sense")) \
                        and not g.field_active("keen_nose"):
                    continue
                m = e.mon
                if e.data.get("lurker") and vis:
                    out.append("{yellow}A treasure chest.{/} {gray}(Is it breathing?){/}")
                    continue
                dex = p.dex(m.sid)
                nm = m.sp["name"] if dex["seen"] else "an unknown monster"
                bits = ["Lv %d" % m.level, "{%s}%s{/}" % (RARITY_COLOR[m.rarity], m.rarity), m.ctype]
                if m.gleaming:
                    bits.append("{yellow}Gleaming!{/}")
                note = " {gray}(guardian of this floor){/}" if e.kind == "boss" else (
                    " {green}(you have bound one){/}" if dex["bound"] else " {cyan}(new species!){/}")
                out.append("{%s}%s{/} - %s%s" % (e.color, nm, ", ".join(bits), note))
                mate = e.data.get("pack")
                if mate is not None:
                    mn = mate.sp["name"] if p.dex(mate.sid)["seen"] else "an unknown monster"
                    out.append("{cyan}...with a companion:{/} %s, Lv %d%s. {gray}They'll fight you together "
                               "(a double battle).{/}" % (mn, mate.level, " {yellow}Gleaming!{/}" if mate.gleaming else ""))
            elif e.kind == "chest":
                out.append("A chest%s." % (" {red}(locked){/}" if e.data.get("locked") else ""))
            elif e.kind == "item":
                out.append("{cyan}%s{/} lying on the floor." % IT.name(e.data["item"]))
            elif e.kind == "gold":
                out.append("{yellow}A pile of gold{/} (%d)." % e.data.get("amount", 0))
            elif e.kind == "trap":
                out.append("{red}A trap.{/}")
            elif e.kind == "npc":
                kind = e.data.get("npc")
                out.append({"peddler": "A wandering peddler.", "hermit": "An old hermit.",
                            "wounded": "A wounded delver.", "sphinx": "A sphinx, watching you.",
                            "lost": "%s, lost down here." % str(e.data.get("who", "Someone")).capitalize(),
                            "rival": "%s, a rival binder." % e.data.get("name", "Someone")}.get(kind, "Someone."))
            else:
                out.append({"fountain": "A fountain.", "shrine": "A shrine.", "waystone": "A waystone.",
                            "cage": "A caged monster.", "exit": "The way back up to Lanternfall."}.get(e.kind, e.kind))
        if (x, y) == tuple(g.pos):
            out.insert(0, "You.")
        if (x, y) == tuple(f.stairs):
            out.append("{yellow}Stairs down.{/}")
        if not out and f.tiles[y][x] == DG.HAZARD:
            from .layouts import HAZARDS, biome_index
            out.append("%s - you can see across, but not cross." % HAZARDS[biome_index(g.floor_no)][0].capitalize())
        if not out:
            out.append("Wall." if not f.walkable(x, y) else "Floor.")
        return "  ".join(out)

    def look_mode(self):
        """Move a cursor over the map to identify things. Tab jumps between monsters and features."""
        g = self.game
        f = g.floor
        cx, cy = g.pos
        H, W = self.size()
        interesting = [e for e in f.entities if e.kind in ("monster", "boss", "chest", "item", "fountain", "shrine",
                                                           "waystone", "cage", "npc", "exit")
                       and ((e.x, e.y) in f.visible or e.data.get("beacon"))
                       and not (e.kind == "monster" and e.data.get("lurker") and (e.x, e.y) not in f.visible)]
        interesting.sort(key=lambda e: max(abs(e.x - g.pos[0]), abs(e.y - g.pos[1])))
        idx = -1
        while True:
            self.redraw_bg()
            side = 32 if W >= 96 else 27
            logh = 7 if H >= 30 else 6
            mw, mh = W - side, H - logh - 1
            camx, camy = self.cam(g.pos[0], g.pos[1], mw, mh, DG.W, DG.H)
            sx, sy = cx - camx, cy - camy
            if 0 <= sx < mw and 0 <= sy < mh:
                try:
                    ch = chr(self.scr.inch(1 + sy, sx) & 0xFF)
                except curses.error:
                    ch = " "
                self.put(1 + sy, sx, ch if ch.strip() else "X", self.A("yellow") | curses.A_REVERSE)
            y0 = H - logh
            self.put(y0, 0, " " * W)
            self.put(y0, 0, "-" * W, self.A("gray"))
            for i in range(1, logh):
                self.put(y0 + i, 0, " " * W)
            self.put_mk(y0 + 1, 1, "{yellow}LOOK{/}  arrows move   Tab next thing   Enter details   Esc done", maxw=W - 2)
            for i, l in enumerate(self.wrap(self.describe_tile(cx, cy), W - 2)[:logh - 2]):
                self.put_mk(y0 + 2 + i, 1, l, maxw=W - 2)
            self.scr.refresh()
            k = self.key()
            if k in ("esc", "l", "q"):
                return
            if k in MOVES:
                dx, dy = MOVES[k]
                cx = max(0, min(DG.W - 1, cx + dx))
                cy = max(0, min(DG.H - 1, cy + dy))
            elif k in ("tab", " ") and interesting:
                idx = (idx + 1) % len(interesting)
                cx, cy = interesting[idx].x, interesting[idx].y
            elif k == "enter":
                for e in f.entities_at(cx, cy):
                    if e.kind in ("monster", "boss") and g.player.dex(e.mon.sid)["seen"] and not e.data.get("lurker"):
                        self.show_species(e.mon.sid)
                        break

    # ================================================================ screens
    def inventory_screen(self):
        g = self.game
        p = g.player
        while True:
            inv = sorted(p.inv.items(), key=lambda kv: (IT.get(kv[0])["kind"], IT.name(kv[0])))
            opts = ["%-20s x%d" % (IT.name(i), c) for i, c in inv]
            keys = ["{gray}%s (key item){/}" % IT.name(k) for k in p.keyitems]
            if not opts and not keys:
                self.dialog("Inventory", "Your pack is empty.")
                return
            i = self.choose("Inventory  (Enter: use)", opts + keys,
                            desc=lambda i: IT.get(inv[i][0])["desc"] if i < len(inv) else IT.get(p.keyitems[i - len(inv)])["desc"])
            if i is None:
                return
            if i >= len(inv):
                continue
            iid = inv[i][0]
            it = IT.get(iid)
            if it["use"] not in ("field", "both"):
                self.dialog(it["name"], it["desc"] + "\n\n{gray}This is used in battle.{/}" if it["use"] == "battle"
                            else it["desc"])
                continue
            needs_target = it["kind"] in ("heal", "revive", "restore", "catalyst", "growth", "tome") and iid != "trail_rations"
            if it["kind"] == "gear":
                k = self.choose_monster("Give the %s to which monster?" % it["name"], p.party)
                if k is not None:
                    g.use_field_item(iid, p.party[k])
                continue
            if needs_target:
                k = self.choose_monster("Use %s on which monster?" % it["name"], p.party)
                if k is None:
                    continue
                g.use_field_item(iid, p.party[k])
            else:
                g.use_field_item(iid)
                if g.mode == "town" and iid == "recall_scroll":
                    pass
            if iid == "recall_scroll":
                return

    def choose_monster(self, title, mons, cancel=True):
        if not mons:
            return None
        lead = self.game.player.first_healthy() if self.game else None
        return self.choose(title, [self.mon_line(m, lead=(m is lead)) for m in mons], cancel=cancel,
                           desc=lambda i: self.mon_brief(mons[i]))

    def mon_brief(self, m):
        techs = ", ".join(TQ.get(t).name for t in m.techs)
        fld = (" | Field: %s" % FIELD_SKILLS[m.field][0]) if m.field else ""
        tr = ", ".join(TRAITS[t]["name"] for t in m.traits) or "no traits"
        gear = " | Gear: %s" % IT.name(m.gear) if m.gear else ""
        if m.bond_level:
            gear += " | Bond: %s" % m.bond_name
        return "{%s}%s{/} %s | AC %d | Grade {%s}%s{/}%s\nAbility: %s | Traits: %s%s\n%s" % (
            RARITY_COLOR[m.rarity], m.rarity, m.ctype, m.ac, GRADE_COLOR[m.grade()], m.grade(), fld,
            ability_name(m.ability), tr, gear, techs)

    def party_screen(self):
        g = self.game
        p = g.player
        while True:
            k = self.choose_monster("Party (Enter: options)", p.party)
            if k is None:
                return
            m = p.party[k]
            opts = ["Inspect", "Make lead", "Move down", "Use item on", "Rename", "Gear", "Back"]
            j = self.choose(m.name, opts)
            if j == 0:
                self.show_monster(m)
            elif j == 1:
                p.party.insert(0, p.party.pop(k))
            elif j == 2 and k < len(p.party) - 1:
                p.party[k], p.party[k + 1] = p.party[k + 1], p.party[k]
            elif j == 3:
                usable = [(i, c) for i, c in p.inv.items() if IT.get(i)["kind"] in
                          ("heal", "revive", "restore", "catalyst", "growth", "tome") and i != "trail_rations"]
                if not usable:
                    self.dialog("Items", "You have nothing to use on it.")
                    continue
                u = self.choose("Use which item on %s?" % m.name, ["%s x%d" % (IT.name(i), c) for i, c in usable],
                                desc=lambda u: IT.get(usable[u][0])["desc"])
                if u is not None:
                    g.use_field_item(usable[u][0], m)
            elif j == 4:
                n = self.ask_text("New name for %s" % m.name, m.nick)
                m.nick = n[:16]
            elif j == 5:
                self.gear_for(m)

    def gear_for(self, m):
        """Fit, swap or remove one monster's gear."""
        g = self.game
        p = g.player
        while True:
            pack = sorted([i for i in p.inv if IT.get(i)["kind"] == "gear"], key=IT.name)
            opts = ["Hold: %s" % IT.name(i) for i in pack]
            if m.gear:
                opts.append("Take off the %s" % IT.name(m.gear))
            opts.append("Done")
            now = ("Holding {cyan}%s{/}: %s" % (IT.name(m.gear), IT.get(m.gear)["desc"])) if m.gear \
                else "{gray}Holding nothing.{/}"
            k = self.choose("%s's gear" % m.name, opts, desc=lambda k: IT.get(pack[k])["desc"] + "\n\n" + now
                            if k < len(pack) else now)
            if k is None or opts[k] == "Done":
                return
            if k < len(pack):
                g.equip(m, pack[k])
            else:
                g.unequip(m)

    def gear_menu(self):
        """Pick any monster you own and change its gear."""
        p = self.game.player
        while True:
            mons = p.party + p.vault
            k = self.choose("Gear - choose a monster", [
                "%-16s %s" % (m.name, ("{cyan}%s{/}" % IT.name(m.gear)) if m.gear else "{gray}-{/}") +
                ("  {gray}(vault){/}" if m in p.vault else "") for m in mons],
                desc=lambda k: self.mon_brief(mons[k]))
            if k is None:
                return
            self.gear_for(mons[k])

    def loadout_menu(self):
        p = self.game.player
        while True:
            labels = []
            for slot in ("1", "2", "3"):
                mons, missing = p.loadout_members(slot)
                if not mons and not missing:
                    labels.append("Slot %s: {gray}(empty){/}" % slot)
                else:
                    labels.append("Slot %s: %s%s" % (slot, ", ".join(m.name for m in mons),
                                                     " {red}(%d gone){/}" % missing if missing else ""))
            k = self.choose("Party loadouts - save a team, swap it in later", labels)
            if k is None:
                return
            slot = str(k + 1)
            mons, _ = p.loadout_members(slot)
            acts = (["Load this team"] if mons else []) + ["Save current party here", "Back"]
            a = self.choose("Slot %s" % slot, acts)
            if a is None or acts[a] == "Back":
                continue
            if acts[a] == "Load this team":
                missing = p.apply_loadout(slot)
                self.dialog("Ollo", "Swapped! Your party is now %s.%s" % (
                    ", ".join(m.name for m in p.party),
                    "\n{gray}(%d of the saved team are no longer with you.){/}" % missing if missing else ""))
            else:
                p.save_loadout(slot)
                self.dialog("Ollo", "Got it - I'll remember that team as slot %s." % slot)

    def menagerie(self):
        g = self.game
        p = g.player
        while True:
            opts = ["Withdraw from vault (%d stored)" % len(p.vault), "Deposit into vault",
                    "Swap a party member with the vault", "Inspect vault monsters", "Release a monster",
                    "Stash items (safe from wipes)", "Retrieve stashed items", "Party loadouts", "Monster gear", "Leave"]
            i = self.choose("Ollo's Menagerie  (party %d/%d)" % (len(p.party), PARTY_MAX), opts)
            if i is None or i == 9:
                return
            if i == 8:
                self.gear_menu()
                continue
            if i == 7:
                self.loadout_menu()
                continue
            if i == 0:
                if len(p.party) >= PARTY_MAX:
                    self.dialog("Ollo", "Your party's full! Deposit someone first, or use Swap.")
                    continue
                k = self.choose_monster("Withdraw which monster?", p.vault)
                if k is not None:
                    p.party.append(p.vault.pop(k))
            elif i == 1:
                if len(p.party) <= 1:
                    self.dialog("Ollo", "You can't go down there with nobody!")
                    continue
                k = self.choose_monster("Deposit which monster?", p.party)
                if k is not None:
                    p.vault.append(p.party.pop(k))
            elif i == 2:
                if not p.vault:
                    self.dialog("Ollo", "The vault's empty.")
                    continue
                k = self.choose_monster("Send which party member to the vault?", p.party)
                if k is None:
                    continue
                v = self.choose_monster("Bring out which monster?", p.vault)
                if v is None:
                    continue
                p.party[k], p.vault[v] = p.vault[v], p.party[k]
            elif i == 3:
                if not p.vault:
                    self.dialog("Ollo", "The vault's empty.")
                    continue
                k = self.choose_monster("Vault", p.vault)
                if k is not None:
                    self.show_monster(p.vault[k])
            elif i == 4:
                pool = p.vault + p.party
                k = self.choose_monster("Release which monster? (permanent!)", pool)
                if k is None:
                    continue
                m = pool[k]
                if m in p.party and len(p.party) <= 1:
                    self.dialog("Ollo", "That's your last party member!")
                    continue
                if self.confirm("Release %s forever?" % m.name):
                    if m.gear:
                        g.unequip(m)
                    (p.vault if m in p.vault else p.party).remove(m)
                    self.dialog("Ollo", "%s scampers off into the hills. Be well, little one." % m.name)
            elif i == 5:
                inv = sorted(p.inv.items())
                if not inv:
                    self.dialog("Ollo", "You aren't carrying anything.")
                    continue
                k = self.choose("Stash which item? (all of them)", ["%s x%d" % (IT.name(a), c) for a, c in inv])
                if k is not None:
                    iid, c = inv[k]
                    p.take_item(iid, c)
                    p.stash[iid] = p.stash.get(iid, 0) + c
            elif i == 6:
                st = sorted(p.stash.items())
                if not st:
                    self.dialog("Ollo", "Nothing in storage.")
                    continue
                k = self.choose("Retrieve which item? (all of them)", ["%s x%d" % (IT.name(a), c) for a, c in st])
                if k is not None:
                    iid, c = st[k]
                    del p.stash[iid]
                    p.add_item(iid, c)

    def show_monster(self, m, foe=False):
        page = 0
        pages = ["Stats", "Techniques", "Lore"]
        while True:
            self.scr.erase()
            H, W = self.size()
            p = self.game.player
            known = not foe or p.dex(m.sid)["bound"]
            title = "%s%s  Lv %d" % (m.label(), "" if not m.nick else " {gray}(%s){/}" % m.sp["name"], m.level)
            self.box(0, 0, H, W, title, self.A("cyan"))
            tabs = "  ".join(("{yellow}[%s]{/}" if i == page else "{gray} %s {/}") % n for i, n in enumerate(pages))
            self.put_mk(1, 2, tabs + "   {gray}(left/right to switch, Esc to close){/}", maxw=W - 4)
            art = portrait(m.sp["art"], m.gleaming)
            ax = W - 17
            for i, l in enumerate(art):
                self.put(3 + i, ax, l, self.A(m.color))
            lines = []
            if page == 0:
                lines += ["{%s}%s{/} %s   %s" % (RARITY_COLOR[m.rarity], m.rarity, m.ctype,
                                                "{yellow}* GLEAMING *{/}" if m.gleaming else "")]
                if not foe:
                    lines.append("Grade {%s}%s{/}   XP %s" % (
                        GRADE_COLOR[m.grade()], m.grade(),
                        "MAX" if m.level >= MAX_LEVEL else "%d/%d" % (m.xp, xp_to_next(m.level))))
                lines.append("HP %s %d/%d" % (self.bar(m.hp, m.max_hp, 16), m.hp, m.max_hp))
                lines.append("AC %d   Initiative %s   Proficiency +%d   Passive Perception %d" % (
                    m.ac, fmt_mod(m.init_bonus), m.prof, m.passive_perception))
                lines.append("")
                row = []
                for a in ABILS:
                    row.append("%s %2d (%s)" % (a, m.score(a), fmt_mod(m.mod(a))))
                lines.append("   ".join(row[:3]))
                lines.append("   ".join(row[3:]))
                lines.append("Saves: " + "  ".join("%s%s %s" % ("{yellow}" if a in m.sp["saves"] else "", a,
                                                                 fmt_mod(m.save_bonus(a)) + ("{/}" if a in m.sp["saves"] else ""))
                                                    for a in ABILS))
                lines.append("")
                if known:
                    def dl(xs):
                        return ", ".join("{%s}%s{/}" % (DTYPE_COLOR.get(x, "white"), x) for x in sorted(xs)) or "-"
                    lines.append("Resists: " + dl(m.resists))
                    lines.append("Vulnerable: " + dl(m.vulns))
                    lines.append("Immune: " + dl(m.immunes))
                    ci = sorted(m.cond_immunes)
                    lines.append("Condition immunities: " + (", ".join(cond_label(c) for c in ci) or "-"))
                else:
                    lines.append("{gray}Resistances unknown - bind one to learn more.{/}")
                lines.append("")
                hid = " {magenta}(hidden){/}" if m.ability == m.sp["hidden"] else ""
                lines.append("Ability: {cyan}%s{/}%s - %s" % (ability_name(m.ability), hid, ability_desc(m.ability)))
                if m.traits:
                    for t in m.traits:
                        tt = TRAITS[t]
                        c = "green" if tt["good"] == 1 else ("yellow" if tt["good"] == 0 else "red")
                        lines.append("Trait: {%s}%s{/} - %s" % (c, tt["name"], tt["desc"]))
                else:
                    lines.append("Traits: none")
                if m.field:
                    lines.append("Field skill: {green}%s{/} - %s" % FIELD_SKILLS[m.field])
                if m.gear:
                    lines.append("Gear: {cyan}%s{/} - %s" % (IT.name(m.gear), IT.get(m.gear)["desc"].removeprefix("Gear: ")))
                if not foe:
                    lv = m.bond_level
                    if lv + 1 < len(BOND_LEVELS):
                        need = BOND_LEVELS[lv + 1][0]
                        n = min(10, int(10 * m.bond // need))
                        prog = "{magenta}%s{/}{gray}%s{/} %d/%d to %s" % ("#" * n, "." * (10 - n), m.bond, need,
                                                                       BOND_LEVELS[lv + 1][1])
                    else:
                        prog = "{magenta}max{/}"
                    lines.append("Bond: {magenta}%s{/}  %s" % (m.bond_name, prog))
                    for i in range(1, lv + 1):
                        lines.append("  {gray}%s: %s{/}" % (BOND_LEVELS[i][1], BOND_LEVELS[i][2]))
                if m.legres:
                    lines.append("{magenta}Legendary Resistance (%d/battle){/}" % m.legres)
                if m.heart:
                    lines.append("{red}Heart-bound{/}: gains 50% more XP.")
                evo = m.sp["evo"]
                if evo and not foe:
                    to = SP.get(evo["to"])["name"] if p.dex(evo["to"])["seen"] else "???"
                    how = ("at level %d" % evo["level"]) if evo.get("level") else ("with a %s" % IT.name(evo["item"]))
                    lines.append("Ascends into {yellow}%s{/} %s." % (to, how))
            elif page == 1:
                for t in m.techs:
                    tq = TQ.get(t)
                    lines.append("{cyan}%s{/}" % tq.name)
                    lines.append("  " + self.tech_line(m, t))
                    lines.append("  {gray}%s{/}" % tq.desc)
                    lines.append("")
                if not foe:
                    up = [(lv, t) for lv, t in m.sp["learnset"] if lv > m.level]
                    if up:
                        lines.append("Will learn: " + ", ".join("%s (Lv%d)" % (TQ.get(t).name, lv) for lv, t in up))
            else:
                lines.append(m.sp["desc"])
                lines.append("")
                dex = p.dex(m.sid)
                lines.append("Bestiary: %s, defeated %d" % ("bound" if dex["bound"] else ("seen" if dex["seen"] else "?"),
                                                           dex.get("defeated", 0)))
                if m.sp["floors"]:
                    lo, hi = m.sp["floors"]
                    lines.append("Found on floors %d-%s" % (lo, "deepest" if hi > MAX_FLOOR else hi))
                if not foe:
                    lines.append("Bound on floor %d. Monsters felled: %d." % (m.caught_floor, m.kills))
            wrapped = []
            for l in lines:
                wrapped.extend(self.wrap(l, W - 22 if len(wrapped) < 6 else W - 4))
            for i, l in enumerate(wrapped[:H - 4]):
                self.put_mk(3 + i, 2, l, maxw=(W - 22 if i < 6 else W - 4))
            self.scr.refresh()
            k = self.key()
            if k in ("right", "tab", "d"):
                page = (page + 1) % len(pages)
            elif k in ("left", "a"):
                page = (page - 1) % len(pages)
            elif k in ("esc", "q", "enter", " "):
                return

    def bestiary_screen(self):
        p = self.game.player
        ids = SP.ORDER
        sel = 0
        while True:
            opts = []
            for n, sid in enumerate(ids):
                s = SP.get(sid)
                d = p.dex(sid)
                if d["seen"]:
                    mark = "{green}#{/}" if d["bound"] else "{gray}o{/}"
                    g = "{yellow}*{/}" if d.get("gbound") else ("{yellow}.{/}" if d.get("gseen") else " ")
                    opts.append("%03d %s%s {%s}%-26s{/} {%s}%s{/}" % (
                        n + 1, mark, g, s["color"], s["name"], RARITY_COLOR[s["rarity"]], s["rarity"]))
                else:
                    opts.append("{gray}%03d    ???{/}" % (n + 1))
            title = "Bestiary - seen %d, bound %d of %d" % (p.seen_species(), p.bound_species(), len(ids))
            i = self.choose(title, opts, start=sel, desc=lambda i: self.dex_desc(ids[i]))
            if i is None:
                return
            sel = i
            sid = ids[i]
            if p.dex(sid)["bound"]:
                self.show_species(sid)

    def dex_desc(self, sid):
        p = self.game.player
        s = SP.get(sid)
        d = p.dex(sid)
        if not d["seen"]:
            return "{gray}You haven't encountered this monster yet.{/}"
        lines = ["{%s}%s{/} - %s %s" % (s["color"], s["name"], s["rarity"], s["ctype"]), s["desc"]]
        if s["floors"]:
            lines.append("Floors %d-%s" % (s["floors"][0], "deepest" if s["floors"][1] > MAX_FLOOR else s["floors"][1]))
        if d["bound"]:
            lines.append("{green}Bound.{/} Enter for full entry.")
        else:
            lines.append("{gray}Bind one to unlock its full entry.{/}")
        return "\n".join(lines)

    def show_species(self, sid):
        s = SP.get(sid)
        H, W = self.size()
        lines = ["{%s}%s{/} %s - %s" % (RARITY_COLOR[s["rarity"]], s["rarity"], s["ctype"], s["desc"]), ""]
        lines.append("Base scores: " + "  ".join("%s %d" % (a, v) for a, v in zip(ABILS, s["scores"])))
        lines.append("Hit die d%d   Base AC %d   Saves: %s" % (s["hd"], s["ac"], ", ".join(s["saves"]) or "-"))
        lines.append("Resists: %s   Vulnerable: %s   Immune: %s" % (
            ", ".join(s["res"]) or "-", ", ".join(s["vul"]) or "-", ", ".join(s["imm"]) or "-"))
        lines.append("Abilities: %s / %s   Hidden: {magenta}%s{/}" % (
            ability_name(s["abilities"][0]), ability_name(s["abilities"][1]), ability_name(s["hidden"])))
        if s["field"]:
            lines.append("Field skill: {green}%s{/} - %s" % FIELD_SKILLS[s["field"]])
        lines.append("")
        lines.append("Learnset: " + ", ".join("%s (%d)" % (TQ.get(t).name, lv) for lv, t in s["learnset"]))
        if s["wild"]:
            lines.append("Rare wild techniques: " + ", ".join(TQ.get(t).name for t in s["wild"]))
        if s["evo"]:
            e = s["evo"]
            lines.append("Ascends into %s %s." % (
                SP.get(e["to"])["name"] if self.game.player.dex(e["to"])["seen"] else "???",
                "at level %d" % e["level"] if e.get("level") else "with a %s" % IT.name(e["item"])))
        if s["prevo"]:
            lines.append("Ascended from %s." % SP.get(s["prevo"])["name"])
        if s["legres"]:
            lines.append("{magenta}Legendary Resistance %d{/}" % s["legres"])
        self.scr.erase()
        self.box(0, 0, H, W, s["name"], self.A("cyan"))
        art = portrait(s["art"])
        for i, l in enumerate(art):
            self.put(2 + i, W - 17, l, self.A(s["color"]))
        wrapped = []
        for l in lines:
            wrapped.extend(self.wrap(l, W - 22 if len(wrapped) < 6 else W - 4))
        for i, l in enumerate(wrapped[:H - 3]):
            self.put_mk(2 + i, 2, l)
        self.scr.refresh()
        self.key()

    def quest_screen(self):
        p = self.game.player
        if not p.quests:
            self.dialog("Contracts", "No active contracts. Visit Captain Ysolde at the Delvers' Guild.")
            return
        from .town import _quest_desc, _qstatus
        self.choose("Active contracts", ["%s %s" % (q["title"], _qstatus(q)) for q in p.quests],
                    desc=lambda i: _quest_desc(p.quests[i]))

    def summoner_screen(self):
        p = self.game.player
        s = p.stats
        from .summoner import PATHS, BACKGROUNDS, TALENTS
        origin = []
        if p.path:
            pd, bd = PATHS[p.path], BACKGROUNDS.get(p.background)
            origin = ["{cyan}%s{/}%s" % (pd["name"], (" - " + bd["name"]) if bd else ""),
                      "{gray}%s{/}" % pd["perks"],
                      "{gray}%s{/}" % bd["perks"] if bd else "",
                      "Power: {yellow}%s{/} - %s" % (pd["power_name"], pd["power_desc"]),
                      "Talents: " + (", ".join(TALENTS[t]["name"] for t in p.talents) or "none yet") +
                      ("  {yellow}(%d to choose){/}" % p.pending_talents() if p.pending_talents() else ""),
                      ""]
        self.dialog("Binder %s" % p.name, "\n".join([x for x in origin if x != ""] + ([""] if origin else []) + [
            "Binder Rank {yellow}%d{/} - %s  (binding DC base %d)" % (p.rank(), p.rank_title(), 8 + p.rank()),
            "Gold: %d banked, %d carried" % (p.gold, p.run_gold),
            "Deepest floor: %d    Waystones: %s" % (p.deepest, ", ".join(map(str, p.waystones)) or "none"),
            "Bestiary: %d seen / %d bound of %d" % (p.seen_species(), p.bound_species(), len(SP.SPECIES)),
            "Bound: %d (Gleaming %d)   Defeated: %d   Rivals beaten: %d" % (
                s.get("bound", 0), s.get("gleam_bound", 0), s.get("defeated", 0), s.get("rivals", 0)),
            "Vault: %d monsters   Lost: %d" % (len(p.vault), len(p.lost)),
            "Key items: %s" % (", ".join(IT.name(k) for k in p.keyitems) or "none"),
        ]))

    def log_screen(self):
        H, W = self.size()
        lines = []
        for m in self.msgs:
            lines.extend(self.wrap(m, W - 4))
        top = max(0, len(lines) - (H - 2))
        while True:
            self.scr.erase()
            self.box(0, 0, H, W, "Message log (up/down, Esc)", self.A("cyan"))
            for i, l in enumerate(lines[top:top + H - 2]):
                self.put_mk(1 + i, 2, l, maxw=W - 4)
            self.scr.refresh()
            k = self.key()
            if k in ("up", "w", "8"):
                top = max(0, top - 1)
            elif k in ("down", "s", "2"):
                top = min(max(0, len(lines) - (H - 2)), top + 1)
            elif k == "ppage":
                top = max(0, top - (H - 3))
            elif k == "npage":
                top = min(max(0, len(lines) - (H - 2)), top + H - 3)
            else:
                return

    def help_screen(self):
        self.dialog("How to play", HELP_TEXT)

    def victory(self, first):
        p = self.game.player
        self.dialog("VICTORY", (
            "{yellow}The Maw of the Deep is still.{/}\n\n"
            "For the first time in an age, nothing stirs at the bottom of the Undervault. Word travels up the well "
            "faster than you do: when you climb into Lanternfall, every lantern in town is lit.\n\n"
            "You have conquered the Undervault, Binder %s.\n\n"
            "But the stairs keep going down. Into the Endless Below, where every monster is at its peak, and "
            "legends walk more often than they should...\n\n"
            "{gray}(You can keep descending, and keep filling your bestiary: %d/%d bound.){/}" % (
                p.name, p.bound_species(), len(SP.SPECIES))) if first else
            "{yellow}The Maw falls again.{/} Lanternfall cheers, a little more tiredly this time.")

    # ================================================================ battle UI
    def battle_start(self, b):
        self.battle = b
        self.blog = []
        self.unpaused = 0

    def battle_end(self, b):
        if self.unpaused:
            self.battle_pause(b)
        res = {"win": "{green}Victory!{/}", "bound": "{green}Bound!{/}", "fled": "You escaped.",
               "foe_fled": "The battle is over.", "lose": "{red}Defeat...{/}"}.get(b.result, "")
        self.blog.append(res)
        self.draw_battle(b)
        self.put(self.size()[0] - 1, 2, " [any key] ", self.A("gray"))
        self.scr.refresh()
        self.key()
        self.battle = None
        for l in b.log:
            if "gains" in l and "XP" in l or "grew to level" in l or "learned" in l:
                self.log(l)
        self.log("Battle: %s" % strip_markup(res))

    def battle_msg(self, b, text):
        self.blog.append(text)
        self.unpaused += 1
        if self.fast:
            return
        self.draw_battle(b)
        self.scr.refresh()

    def battle_pause(self, b):
        if not self.unpaused:
            return
        self.unpaused = 0
        if self.fast:
            return
        self.draw_battle(b)
        H, W = self.size()
        self.put(H - 1, W - 8, " [v] ", self.A("yellow"))
        self.scr.refresh()
        self.key()

    def draw_battle(self, b):
        if b.double:
            return self.draw_battle_double(b)
        self.scr.erase()
        H, W = self.size()
        f, a = b.foe, b.ally
        top = "Rival: %s" % b.trainer["name"] if b.kind == "trainer" else (
            "{red}GUARDIAN{/}" if b.kind == "boss" else "Wild encounter")
        self.box(0, 0, 7, W, "%s  -  Round %d" % (top, b.round), self.A("red" if b.kind != "wild" else "gray"))
        self.draw_combatant(f, 1, 2, W - 20, foe=True)
        art = portrait(f.mon.sp["art"], f.mon.gleaming)
        for i, l in enumerate(art):
            self.put(1 + i, W - 16, l, self.A(f.mon.color))
        if b.kind == "trainer":
            left = len(b.foe_list) - b.foe_idx
            self.put_mk(6, W - 22, " team: %s " % ("o" * left + "x" * b.foe_idx), maxw=20)
        self.box(7, 0, 7, W, "Your side", self.A("gray"))
        art = portrait(a.mon.sp["art"], a.mon.gleaming)
        for i, l in enumerate(art):
            self.put(8 + i, 2, l, self.A(a.mon.color))
        self.draw_combatant(a, 8, 18, W - 20, foe=False)
        p = b.player
        dots = "".join("{green}o{/}" if m.hp > 0 else "{red}x{/}" for m in p.party)
        self.put_mk(13, W - 14, " party %s " % dots)
        self.draw_battle_log(14)

    def draw_battle_double(self, b):
        """Two foes above, your two monsters below, side by side (no portraits: there isn't room)."""
        self.scr.erase()
        H, W = self.size()
        top = "Rival: %s" % b.trainer["name"] if b.kind == "trainer" else "Wild pack"
        self.box(0, 0, 7, W, "%s  -  Round %d  -  Double battle" % (top, b.round),
                 self.A("red" if b.kind != "wild" else "gray"))
        half = (W - 5) // 2
        for i, c in enumerate(b.foes):
            self.draw_combatant(c, 1, 2 + i * (half + 2), half, foe=True, compact=True)
        if b.kind == "trainer":
            team = "".join("{green}o{/}" if m.hp > 0 else "{red}x{/}" for m in b.foe_list)
            self.put_mk(6, W - 18, " team %s " % team, maxw=16)
        self.box(7, 0, 7, W, "Your side", self.A("gray"))
        for i, c in enumerate(b.allies):
            self.draw_combatant(c, 8, 2 + i * (half + 2), half, foe=False, compact=True,
                                acting=len(b.allies) > 1 and i == b._ai)
        for y in range(1, 6):
            self.put(y, 2 + half, "|", self.A("gray"))
            self.put(y + 7, 2 + half, "|", self.A("gray"))
        dots = "".join("{green}o{/}" if m.hp > 0 else "{red}x{/}" for m in b.player.party)
        self.put_mk(13, W - 14, " party %s " % dots)
        self.draw_battle_log(14)

    def draw_battle_log(self, logy):
        H, W = self.size()
        logh = H - logy
        self.box(logy, 0, logh, W, None, self.A("gray"))
        lines = []
        for m in self.blog[-(logh * 2):]:
            lines.extend(self.wrap(m, W - 4))
        lines = lines[-(logh - 2):]
        for i, l in enumerate(lines):
            self.put_mk(logy + 1 + i, 2, l, maxw=W - 4)

    def draw_combatant(self, c, y, x, w, foe, compact=False, acting=False):
        m = c.mon
        p = self.game.player
        star = " {yellow}* Gleaming *{/}" if m.gleaming else ""
        known = p.dex(m.sid)["bound"]
        if compact:
            star = ""                     # the label already carries the Gleaming star
            mark = "{yellow}>{/} " if acting else ""
            self.put_mk(y, x, "%s%s  Lv %d {%s}[%s]{/}%s" % (mark, m.label(), m.level, RARITY_COLOR[m.rarity],
                                                           RARITY_TAG[m.rarity], star), maxw=w)
            if not c.alive:
                why = "bound!" if c.gone and m in self.battle_bound() else ("gone" if c.gone else "fainted")
                self.put_mk(y + 1, x, "{gray}(%s){/}" % why, maxw=w)
                return
        hp = "HP %s %d/%d" % (self.bar(m.hp, m.max_hp, 12 if compact else 20), m.hp, m.max_hp)
        if c.temp_hp:
            hp += " {cyan}+%d{/}" % c.temp_hp
        self.put_mk(y + 1, x, hp + "   AC %d%s" % (c.ac(), " {red}(-%d){/}" % c.ac_pen if c.ac_pen else ""), maxw=w)
        conds = []
        for s, d in c.st.items():
            col = cond_color(s)
            t = d.get("t", 0)
            conds.append("{%s}%s{/}%s" % (col, cond_label(s), "" if t >= 99 else "(%d)" % t))
        self.put_mk(y + 2, x, ("Status: " + " ".join(conds)) if conds else "{gray}Status: -{/}", maxw=w)
        info = []
        if foe:
            if known:
                info.append("Ability: %s" % ability_name(m.ability))
                if m.vulns:
                    info.append("{yellow}Weak: %s{/}" % ", ".join(sorted(m.vulns)))
            else:
                info.append("{gray}(bind one to learn its weaknesses){/}")
            if c.legres:
                info.append("{magenta}Legendary Res. %d{/}" % c.legres)
        else:
            info.append("Ability: %s" % ability_name(m.ability))
            if m.level < MAX_LEVEL:
                info.append("XP %d/%d" % (m.xp, xp_to_next(m.level)))
        self.put_mk(y + 3, x, "   ".join(info), maxw=w)

    def battle_bound(self):
        return self.battle.bound_all if self.battle is not None else []

    def choose_foe(self, b, title, tid=None):
        """Double battles: which foe? Returns its index, or None to go back. Skips the question when only one
        foe is standing."""
        alive = [i for i, c in enumerate(b.foes) if c.alive]
        if len(alive) <= 1:
            return alive[0] if alive else None
        fi0 = b._fi

        def desc(j):
            c = b.foes[alive[j]]
            b._fi = alive[j]
            s = "%s  HP %d/%d  AC %d" % (c.name, c.mon.hp, c.mon.max_hp, c.ac())
            if c.st:
                s += "\n" + " ".join("{%s}%s{/}" % (cond_color(k), cond_label(k)) for k in c.st)
            if tid:
                s += self.matchup(b, tid)
            return s
        j = self.choose(title, [b.foes[i].name for i in alive], desc=desc, anchor="br",
                        start=alive.index(fi0) if fi0 in alive else 0)
        b._fi = alive[j] if j is not None else fi0
        return alive[j] if j is not None else None

    def choose_action(self, b):
        p = b.player
        spent = b.double and b.summoner_used     # one summoner action per round in a double battle
        while True:
            self.draw_battle(b)
            g = (lambda t: "{gray}%s{/}" % t) if spent else (lambda t: t)
            opts = ["Fight", g("Bind") if b.kind != "trainer" else "{gray}Bind{/}", g("Items"), g("Party"),
                    g("Run") if b.kind == "wild" else "{gray}Run{/}", "Inspect"]
            again = b.last_vessel if (b.last_vessel and p.count(b.last_vessel) and b.kind != "trainer") else None
            extra = []
            pw = p.power()
            if pw:
                extra.append(("power", "%s%s (%d)%s" % ("" if b.power_left else "{gray}", pw[1], b.power_left,
                                                         "" if b.power_left else "{/}")))
            if again:
                extra.append(("again", "Bind again: %s x%d" % (IT.name(again), p.count(again))))
            if spent:
                extra = [(k, "{gray}%s{/}" % strip_markup(label)) for k, label in extra]
            opts = opts[:6] + [label for _, label in extra]

            def adesc(i):
                if spent and i in (1, 2, 3, 4) or (spent and i >= 6):
                    return "{gray}You've already acted as summoner this round. This monster must fight.{/}"
                if i >= 6 and extra[i - 6][0] == "power":
                    return "{yellow}%s:{/} %s" % (pw[1], pw[2])
                return ""
            title = "%s - command?" % b.ally.mon.name
            if b.double and len(b.allies) > 1:
                title = "%s (%s) - command?" % (b.ally.mon.name, "left" if b._ai == 0 else "right")
            i = self.choose(title, opts, anchor="br", cancel=False, desc=adesc,
                            start=len(opts) - 1 if (again and not spent) else 0)
            if spent and (i in (1, 2, 3, 4) or i >= 6):
                self.flash(b, "You've already acted as summoner this round.")
                continue
            if i is not None and i >= 6:
                if extra[i - 6][0] == "again":
                    fi = self.choose_foe(b, "Bind which?") if b.double else None
                    if b.double and fi is None:
                        continue
                    return ("bind", again, fi) if b.double else ("bind", again)
                if not b.power_left:
                    self.flash(b, "You've used your %s this battle." % pw[1])
                    continue
                if b.double and pw[0] in ("binding_glyph", "arcane_bolt", "flash_powder"):
                    fi = self.choose_foe(b, "%s - at which foe?" % pw[1])
                    if fi is None:
                        continue
                    return ("power", fi)
                return ("power",)
            if i == 0:
                a = self.fight_menu(b)
                if a and b.double:
                    t = TQ.get(a[1])
                    if not targets_foe(t) or is_area(t):
                        return a
                    fi = self.choose_foe(b, "%s - at which foe?" % t.name, a[1])
                    if fi is None:
                        continue
                    return ("tech", a[1], fi)
                if a:
                    return a
            elif i == 1:
                if b.kind == "trainer":
                    self.flash(b, "You can't bind another binder's monster!")
                    continue
                vs = [v for v in IT.ITEMS if IT.get(v)["kind"] == "vessel" and p.count(v)]
                if not vs:
                    self.flash(b, "You have no binding vessels!")
                    continue
                fi = None
                if b.double:
                    fi = self.choose_foe(b, "Bind which?")
                    if fi is None:
                        continue
                lens = p.has_key("binders_lens")

                def vdesc(j):
                    dc, parts = b.bind_dc(vs[j])
                    s = "Binding DC {yellow}%d{/} vs its will %s\n" % (dc, fmt_mod(b.foe.mon.will) if lens else "(?)")
                    s += "{gray}" + ", ".join("%s %s" % (n, fmt_mod(v)) for n, v in parts) + "{/}\n"
                    if lens:
                        o = b.bind_odds(vs[j])
                        s += "Binder's Lens: {cyan}~%d%% chance{/}" % int(round(o * 100))
                        if b.sovereign_blocks():
                            s += " {magenta}(Sovereign: wear it below half HP first){/}"
                        elif b.foe.legres:
                            s += " {magenta}(%d Legendary Resistance will cancel failed seals - burn it with " \
                                 "control techniques first){/}" % b.foe.legres
                    else:
                        s += "{gray}The monster must fail 2 saves before it passes 2. Wounds, conditions and bait help.{/}"
                    return s + "\n" + IT.get(vs[j])["desc"]
                j = self.choose("Throw which vessel?", ["%s x%d" % (IT.name(v), p.count(v)) for v in vs],
                                desc=vdesc, anchor="br",
                                start=vs.index(b.last_vessel) if b.last_vessel in vs else 0)
                if j is not None:
                    return ("bind", vs[j], fi) if b.double else ("bind", vs[j])
            elif i == 2:
                its = [v for v in sorted(p.inv) if IT.get(v)["use"] in ("battle", "both")
                       and IT.get(v)["kind"] not in ("vessel", "catalyst", "growth", "tome")]
                if not its:
                    self.flash(b, "You have no usable items.")
                    continue
                j = self.choose("Use which item?", ["%s x%d" % (IT.name(v), p.count(v)) for v in its],
                                desc=lambda j: IT.get(its[j])["desc"], anchor="br")
                if j is None:
                    continue
                iid = its[j]
                kind = IT.get(iid)["kind"]
                if kind in ("heal", "revive", "restore"):
                    t = self.choose_monster("Use on which monster?", p.party)
                    if t is None:
                        continue
                    return ("item", iid, t)
                if kind == "cure":
                    return ("item", iid, p.party.index(b.ally.mon))
                if b.double and iid in ("honey_bait", "binding_net", "sleep_dust", "alchemist_fire"):
                    fi = self.choose_foe(b, "%s - at which foe?" % IT.name(iid))
                    if fi is None:
                        continue
                    return ("item", iid, None, fi)
                return ("item", iid, None)
            elif i == 3:
                k = self.choose_monster("Party", p.party)
                if k is None:
                    continue
                m = p.party[k]
                j = self.choose(m.name, ["Switch in", "Inspect", "Back"])
                if j == 0:
                    if m.hp <= 0:
                        self.flash(b, "%s has fainted!" % m.name)
                    elif m is b.ally.mon or b.on_field(m):
                        self.flash(b, "%s is already fighting!" % m.name)
                    else:
                        return ("switch", k)
                elif j == 1:
                    self.show_monster(m)
            elif i == 4:
                if b.kind != "wild":
                    self.flash(b, "There's no running from this fight!")
                    continue
                return ("flee",)
            elif i == 5:
                cs = [c for c in b.foes if c.alive] + [c for c in b.allies if c.alive]
                j = self.choose("Inspect", ["%s: %s" % ("Foe" if c.side == "foe" else "Yours", c.mon.name)
                                            for c in cs] + ["Conditions glossary"])
                if j is not None and j < len(cs):
                    self.show_monster(cs[j].mon, foe=cs[j].side == "foe")
                elif j == len(cs):
                    seen = set().union(*[set(c.st) for c in cs]) if cs else set()
                    self.dialog("Conditions", "\n".join("{%s}%s{/}: %s" % (cond_color(c), CONDITIONS[c]["label"],
                                                                          CONDITIONS[c]["desc"])
                                                        for c in (sorted(seen) or sorted(CONDITIONS))))

    def fight_menu(self, b):
        m = b.ally.mon
        techs = list(m.techs) + ["struggle"]
        goaded = b.ally.has("goaded")
        labels = []
        for t in techs:
            tq = TQ.get(t)
            ok = m.has_uses(t) and not (goaded and not tq.damaging)
            if tq.recharge:
                u = "rdy" if m.uses.get(t, 0) > 0 else "chg"
            elif tq.uses:
                u = "%d/%d" % (m.uses.get(t, 0), m.max_uses(t))
            else:
                u = "--"
            nm = "%-18s %5s" % (tq.name, u)
            labels.append(nm if ok else "{gray}%s{/}" % nm)
        while True:
            j = self.choose("Techniques", labels, desc=lambda j: self.tech_desc(m, techs[j]) + self.matchup(b, techs[j]),
                            anchor="br")
            if j is None:
                return None
            t = techs[j]
            if not m.has_uses(t):
                self.flash(b, "No uses left! (Rest in town, or use a Focus Elixir)")
                continue
            if goaded and not TQ.get(t).damaging:
                self.flash(b, "%s is goaded and can only attack!" % m.name)
                continue
            return ("tech", t)

    def matchup(self, b, tid):
        t = TQ.get(tid)
        fm = b.foe.mon
        if not t.dtype or not self.game.player.dex(fm.sid)["bound"]:
            return ""
        if t.dtype in fm.immunes:
            return "\n{red}The foe is immune to %s!{/}" % t.dtype
        if t.dtype in fm.vulns:
            return "\n{yellow}Super effective: the foe is vulnerable to %s!{/}" % t.dtype
        if t.dtype in fm.resists:
            return "\n{gray}The foe resists %s.{/}" % t.dtype
        return ""

    def flash(self, b, text):
        self.blog.append("{red}%s{/}" % text)
        self.draw_battle(b)
        self.scr.refresh()

    def choose_switch(self, b, forced):
        p = b.player
        while True:
            k = self.choose_monster("Choose your next monster!", p.party, cancel=False)
            if k is not None and p.party[k].hp > 0 and not b.on_field(p.party[k]):
                return k

    def choose_asi(self, m):
        opts = ["+2 %s (%d -> %d)" % (ABIL_NAMES[a], m.score(a), m.score(a) + 2) for a in ABILS] + ["+1 to two abilities"]
        i = self.choose("%s: Ability Score Improvement!" % m.name, opts, cancel=False,
                        desc=lambda i: "STR: physical attacks. DEX: AC, initiative, finesse attacks. CON: hit points.\n"
                                       "INT/WIS/CHA: power the techniques that use them. CHA also helps you bind.\n"
                                       "Techniques: " + ", ".join("%s (%s)" % (TQ.get(t).name, TQ.get(t).stat) for t in m.techs))
        if i < 6:
            return ABILS[i], None
        a = self.choose("First +1", ["%s (%d)" % (ABIL_NAMES[x], m.score(x)) for x in ABILS], cancel=False)
        b = self.choose("Second +1", ["%s (%d)" % (ABIL_NAMES[x], m.score(x)) for x in ABILS], cancel=False)
        return ABILS[a], ABILS[b]

    def choose_forget(self, m, t):
        opts = ["Forget %s" % TQ.get(x).name for x in m.techs] + ["Don't learn %s" % TQ.get(t).name]
        i = self.choose("%s wants to learn %s!" % (m.name, TQ.get(t).name), opts, cancel=False,
                        desc=lambda i: "NEW: " + self.tech_desc(m, t) + "\n\n" +
                        (("OLD: " + self.tech_desc(m, m.techs[i])) if i < len(m.techs) else ""))
        if i is None or i >= len(m.techs):
            return None
        return m.techs[i]

    def confirm_evolve(self, m, to):
        seen = self.game.player.dex(to)["seen"]
        nm = SP.get(to)["name"] if seen else "something new"
        return self.choose("%s is glowing!" % m.name, ["Let it ascend", "Not yet"], cancel=False,
                           desc=lambda i: "%s is ready to ascend into %s! Ascended forms are stronger and learn new "
                                          "techniques. (If you wait, you'll be asked again next level.)" % (m.name, nm)) == 0

    def choose_tech(self, title, opts, m):
        return self.choose(title, [TQ.get(t).name for t in opts], desc=lambda i: self.tech_desc(m, opts[i]))

    # ================================================================ title / new game
    def draw_logo(self):
        H, W = self.size()
        y = max(0, H // 2 - 11)
        for i, l in enumerate(LOGO):
            self.put(y + i, max(0, (W - len(l)) // 2), l, self.A("cyan"))
        sub = "Binders of the Undervault"
        self.put(y + 5, (W - len(sub)) // 2, sub, self.A("yellow"))
        tip = "a monster-binding roguelite with d20 dice"
        self.put(y + 6, (W - len(tip)) // 2, tip, self.A("gray"))

    def title_screen(self):
        from .game import Game
        self.bg_fn = self.draw_logo
        while True:
            opts = ["New game", "Continue", "How to play", "Quit"] if Game.has_save() else \
                ["New game", "How to play", "Quit"]
            self.battle = None
            i = self.choose("Main menu", opts, cancel=False)
            choice = opts[i]
            if choice == "Quit":
                return None
            if choice == "How to play":
                self.dialog("How to play", HELP_TEXT)
                continue
            if choice == "Continue":
                return "continue"
            if Game.has_save() and not self.confirm("Start over? This overwrites your saved game."):
                continue
            return "new"

    def choose_origin(self, name):
        """Pick a path and a background. Returns (path, background)."""
        from .summoner import PATHS, BACKGROUNDS
        paths, bgs = sorted(PATHS), sorted(BACKGROUNDS)
        while True:
            i = self.choose("Choose your path, %s" % name, [PATHS[k]["name"] for k in paths], cancel=False,
                            desc=lambda i: "%s\n\n{green}%s{/}\n\n{yellow}Power - %s:{/} %s" % (
                                PATHS[paths[i]]["desc"], PATHS[paths[i]]["perks"], PATHS[paths[i]]["power_name"],
                                PATHS[paths[i]]["power_desc"]))
            j = self.choose("Choose your background", [BACKGROUNDS[k]["name"] for k in bgs], cancel=False,
                            desc=lambda j: "%s\n\n{green}%s{/}" % (BACKGROUNDS[bgs[j]]["desc"], BACKGROUNDS[bgs[j]]["perks"]))
            if self.confirm("%s %s, %s?" % (BACKGROUNDS[bgs[j]]["name"], "turned " + PATHS[paths[i]]["name"],
                                            "is that you")):
                return paths[i], bgs[j]

    def choose_talent(self, opts):
        from .summoner import TALENTS
        p = self.game.player
        i = self.choose("Binder Rank %d - choose a talent (%d to pick)" % (p.rank(), p.pending_talents()),
                        [TALENTS[t]["name"] for t in opts], cancel=False,
                        desc=lambda i: TALENTS[opts[i]]["desc"] + "\n\n{gray}You gain a talent each time your "
                                       "Binder Rank rises. Thessaly can help you retrain them.{/}")
        return opts[i]

    def new_game_flow(self):
        g = self.game
        name = self.ask_text("What is your name, binder?", "") or "Wren"
        path, background = self.choose_origin(name)
        from .monster import generate
        from .game import Game
        previews = {sid: Game.make_starter(sid) for sid in SP.STARTERS}
        blurb = {"emberkit": "Fast fire fox. Hits first, hits hard, burns things. Fragile.",
                 "mossling": "Sturdy plant healer. Regenerates, restrains, outlasts. Heals the party between floors.",
                 "pebblet": "Living rock. Huge AC, shrugs off blows, grows into a walking mountain."}
        self.dialog("Old Pell", "So you want to be a binder, eh, %s? Down the well's the Undervault: floor after "
                                "floor of monsters, getting meaner the deeper you go.\n\n"
                                "Every binder needs a first friend. I've got three that need a home." % name)
        while True:
            i = self.choose("Choose your first companion", [SP.get(s)["name"] for s in SP.STARTERS], cancel=False,
                            desc=lambda i: blurb[SP.STARTERS[i]] + "\n\n" + self.mon_brief(previews[SP.STARTERS[i]]))
            sid = SP.STARTERS[i]
            if self.confirm("Take the %s?" % SP.get(sid)["name"]):
                break
        m = g.new_game(name, sid, previews[sid], path=path, background=background)
        self.bg_fn = None
        self.dialog("Old Pell", "A fine %s! It's yours. Name it, if you like." % m.name)
        n = self.ask_text("Name your %s (Enter to skip)" % m.sp["name"], "")
        if n:
            m.nick = n[:16]
        self.dialog("Old Pell", INTRO_TEXT)
        self.log("{yellow}Welcome to Lanternfall.{/} Walk into townsfolk to talk. Press {yellow}?{/} for help.")
        g.save()

    def run(self):
        from .game import Game
        H, W = self.size()
        if H < 24 or W < 80:
            self.scr.erase()
            self.put(0, 0, "Deepbound needs a terminal of at least 80x24 (yours is %dx%d)." % (W, H))
            self.put(1, 0, "Resize the window and press any key, or press q to quit.")
            self.scr.refresh()
            if self.key() == "q":
                return
        while True:
            choice = self.title_screen()
            if choice is None:
                return
            self.game = Game(self)
            if choice == "continue":
                try:
                    self.game.load()
                    self.bg_fn = None
                    self.log("{yellow}Welcome back, %s.{/}" % self.game.player.name)
                    p = self.game.player
                    if not p.path:
                        self.dialog("Old Pell", "Before you head down again, %s - binders these days walk a path. "
                                                "Tell me who you are." % p.name)
                        self.game.set_origin(*self.choose_origin(p.name))
                        self.game.check_talents()
                        self.game.save()
                except Exception as e:
                    self.game = None
                    self.dialog("Error", "Couldn't load the save: %s" % e)
                    continue
            else:
                self.new_game_flow()
            self.main_loop()
            return


INTRO_TEXT = (
    "Here's what you need to know:\n\n"
    "{yellow}Fighting.{/} Walk into a monster to battle. Battles are turn-based with real dice: attacks roll "
    "a d20 against Armor Class, some techniques force saving throws, and every hit has a damage type. "
    "Resistances halve damage, vulnerabilities double it.\n\n"
    "{yellow}Binding.{/} Weaken a wild monster, then throw a vessel. It must fail two saves before it passes two. "
    "Wounds, conditions like Asleep or Restrained, bait, and better vessels all raise the DC.\n\n"
    "{yellow}Danger.{/} If your whole party falls, you lose the party you brought, your items and the gold you "
    "carried. Monsters left with Ollo at the Menagerie are always safe.\n\n"
    "Talk to everyone in town. Then head for the well in the middle of the square."
)

HELP_TEXT = (
    "{yellow}MOVEMENT{/}  Arrow keys / WASD / numpad (7 9 1 3 for diagonals). Walk into things to interact.\n"
    "{yellow}>{/} descend (or walk to known stairs)   {yellow}o{/} auto-explore   {yellow}l{/} look   "
    "{yellow}.{/} or {yellow}z{/} wait a turn\n"
    "{yellow}i{/} inventory   {yellow}p{/} party   {yellow}b{/} bestiary   {yellow}j{/} contracts   "
    "{yellow}c{/} binder sheet   {yellow}m{/} message log   {yellow}f{/} fast battle text   {yellow}Q{/} save & quit\n"
    "In menus: arrows + Enter, number keys, Esc to go back.\n\n"
    "{yellow}MAP{/}  {white}@{/} you   letters = monsters, colored by rarity: white Common, {green}green Uncommon{/}, "
    "{cyan}cyan Rare{/}, {magenta}magenta Very Rare{/}, {red}red Legendary{/}. {yellow}Underlined yellow = Gleaming!{/}  "
    "{red}Reversed red{/} = floor guardian.\n"
    "{yellow}${/} gold  {cyan}!{/} item  {yellow}&{/} chest ({red}red{/} = locked; some chests bite)  "
    "{red}^{/} trap  {cyan}{{/} fountain  {yellow}_{/} shrine  {cyan}0{/} waystone  {cyan}={/} caged monster  "
    "@ people  {yellow}>{/} stairs down  < way back to town (first floor of a run only)\n"
    "{blue}~{/} water, lava or rifts: you can see across but not cross\n\n"
    "Floors come in different layouts (halls, caverns, pillared halls, warrens), and some have a\n"
    "condition, shown on the right: Blood Moon, Teeming, Gleaming Vein, Sanctuary and more.\n\n"
    "{yellow}BATTLE{/}  Each turn either your monster uses a technique, or you act as the summoner "
    "(bind, use an item, switch, run, or your path power). Summoner actions go first.\n"
    "Double battles (wild pairs marked +1, some rivals): two monsters a side. Each of yours picks a technique "
    "and a target, or gives its turn to you; one summoner action per round. Area techniques hit both foes "
    "for 75%.\n"
    "Attack: d20 + proficiency + ability mod vs AC. Natural 20 crits (double dice). Natural 1 misses.\n"
    "Saves: d20 + save bonus vs DC (8 + proficiency + ability mod). Many conditions let the target re-save each turn.\n"
    "Advantage = roll 2d20 keep high (prone, restrained, blinded, outlined targets...). Disadvantage = keep low.\n"
    "Damage types: acid bludgeoning cold fire force lightning necrotic piercing poison psychic radiant slashing thunder.\n"
    "Damage dice grow at levels 5, 11 and 17. At-will techniques never run out; others have limited uses "
    "(restored in town) or Recharge 5-6.\n\n"
    "{yellow}BINDING{/}  Throw a vessel: the DC is 8 + your Binder Rank + vessel bonus + wounds + the target's "
    "worst condition + bait + your lead's Charisma. The monster rolls its will save until it has failed twice "
    "(bound) or passed twice (escaped). Natural 1 = instant bind, natural 20 = instant escape. Rarer, stronger, "
    "Gleaming and higher-level monsters have more will. Legendaries can refuse failed seals with Legendary Resistance, "
    "so burn it first with control techniques. Thessaly's sigils call a legendary to you.\n"
    "Binding new species raises your Binder Rank.\n\n"
    "{yellow}YOU{/}  Your path (Sealwright, Beastwarden, Battlemage, Delver) gives a perk and a power you can use "
    "once per battle from the command menu. Your background adds a smaller perk. Each new Binder Rank brings a "
    "talent of your choice; Thessaly can retrain them. Press {yellow}c{/} to see yours.\n\n"
    "{yellow}GROWTH{/}  Monsters level to 20, gain Ability Score Improvements at 4/8/12/16/19, learn techniques, "
    "and some ascend (evolve) by level or with a catalyst from Thessaly. Every individual has random aptitudes "
    "(Grade F-S), an ability (rarely a hidden one) and 0-2 traits. Gleaming individuals are stronger and recolored.\n\n"
    "{yellow}FIELD SKILLS{/}  Some monsters help outside battle while in your party: light, sensing monsters, "
    "treasure or Gleaming ones, spotting traps, picking locks, finding gold or herbs, extra chest loot, "
    "healing, mapping, finding the stairs, and scaring off weaker monsters.\n\n"
    "{yellow}RUNS{/}  Gold you carry is banked when you return safely (the < stairs, a waystone, or a Recall Scroll). "
    "If your party wipes, you lose your party, items and carried gold. The Menagerie vault, stashed items and "
    "banked gold are always safe. Waystones on floors 5, 10, 15 and 20 let later runs start deeper."
)
