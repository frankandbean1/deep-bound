"""The map view: town and dungeon drawing, the sidebar, the main loop, auto-move and look mode."""
import curses

from .. import tips as TP
from .. import replay as RP
from .. import dungeon as DG, items as IT, species as SP, town as TOWN
from ..core import RARITY_COLOR, strip_markup
from ..traits import FIELD_SKILLS
from .base import MOVES, RARITY_TAG


class FieldMixin:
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
            loc = "{%s}Floor %d{/} %s %s" % (color, g.floor_no, self.gl["dot"], name)
        gold = "{yellow}%dg{/}" % p.gold + (" {yellow}(+%d carried){/}" % p.run_gold if p.run_gold else "")
        s = " %s   %s   Rank %d %s   [?] help" % (loc, gold, p.rank(), p.rank_title())
        self.put(0, 0, " " * W, self.A("stone") | curses.A_REVERSE)
        self.put_mk(0, 0, s, base="stone", extra=curses.A_REVERSE)
        self.zone(0, len(strip_markup(s)) - 8, 1, 8, "?")

    def cam(self, px, py, mw, mh, W_, H_):
        cx = max(0, min(W_ - mw, px - mw // 2)) if W_ > mw else -((mw - W_) // 2)
        cy = max(0, min(H_ - mh, py - mh // 2)) if H_ > mh else -((mh - H_) // 2)
        return cx, cy

    def map_zone(self, ox, oy, mw, mh, cx, cy, z=1):
        """Clicking the map reads as "#tile:x,y", the map tile under the pointer."""
        self.zone(oy, ox, mh, mw, lambda sx, sy: "#tile:%d,%d" % (cx + (sx - ox) // z, cy + sy - oy))

    def draw_floor(self, ox, oy, mw, mh):
        g = self.game
        f = g.floor
        px, py = g.pos
        z = self.tile_w()
        mw //= z                                # (now: tiles across)
        cx, cy = self.cam(px, py, mw, mh, DG.W, DG.H)
        self.map_zone(ox, oy, mw * z, mh, cx, cy, z)
        self.map_origin = (ox, oy, cx, cy, z)
        _, bcol = SP.biome_for(g.floor_no)
        from ..layouts import HAZARDS, biome_index
        hcol = HAZARDS[biome_index(g.floor_no)][1]
        nose = g.field_active("keen_nose")
        tsense = g.field_active("treasure_sense")
        omens = g.field_active("omen_reader")
        gsense = g.field_active("gleam_sense")
        r = max(1, g.light_radius())
        wall, floor = self.gl["wall"], self.gl["floor"]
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
                if vis:                 # light fades from you to the edge of what you can see
                    t = ((x - px) ** 2 + (y - py) ** 2) ** 0.5 / r
                    band = 0 if t < 0.45 else (1 if t < 0.8 else 2)
                    if ch == "#":
                        a = self.A(("lit", "stone", "gray")[band])
                    elif ch == ".":
                        a = self.A(("stone", "gray", "dim")[band])
                    elif ch == ">":
                        a = self.A("yellow") | curses.A_BOLD
                    elif ch == "~":
                        a = self.A(hcol)
                    else:
                        a = self.A(bcol)
                else:                   # remembered, not seen now
                    a = self.A("deep")
                self.put(oy + sy, ox + sx * z, wall if ch == "#" else (floor if ch == "." else ch), a)
                if z == 2:
                    self.put(oy + sy, ox + sx * 2 + 1, wall if ch == "#" else " ", a)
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
            if not vis and omens and e.kind in ("npc", "shrine", "fountain", "cage", "waystone"):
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
            self.put(oy + sy, ox + sx * z, e.glyph, a)
        self.put(oy + py - cy, ox + (px - cx) * z, "@", self.A("white") | curses.A_BOLD)

    def draw_town(self, ox, oy, mw, mh):
        g = self.game
        t = g.town
        px, py = g.pos
        cx, cy = self.cam(px, py, mw, mh, TOWN.TW, TOWN.TH)
        self.map_zone(ox, oy, mw, mh, cx, cy)
        for sy in range(mh):
            y = cy + sy
            if not (0 <= y < TOWN.TH):
                continue
            for sx in range(mw):
                x = cx + sx
                if not (0 <= x < TOWN.TW):
                    continue
                ch = t.grid[y][x]
                if (x, y) in t.signs:
                    a = self.A("white") | curses.A_BOLD
                elif ch == '"':
                    a = self.A("green")
                elif ch == "T":
                    a = self.A("green") | curses.A_BOLD
                elif ch in "+-|":
                    a = self.A("yellow")
                    ch = self.wall_glyph(t.grid, x, y, ch)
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
        for bx, by, bw, bh, npc in t.buildings:          # what each building offers, under its sign
            what = TOWN.OFFERS.get(npc.id, "")
            if what and len(what) <= bw - 2:
                self.put(oy + by + bh // 2 + 1 - cy, ox + bx + (bw - len(what)) // 2 - cx, what, self.A("gray"))
        for n in t.npcs:
            self.put(oy + n.y - cy, ox + n.x - cx, "@", self.A(n.color) | curses.A_BOLD)
        self.put(oy + py - cy, ox + px - cx, "@", self.A("white") | curses.A_BOLD | curses.A_REVERSE)

    def draw_sidebar(self, x, y, w, h):
        g = self.game
        p = g.player
        for yy in range(y, y + h):
            self.put(yy, x, self.gl["v"], self.A("gray"))
        x += 2
        w -= 3
        self.draw_key_hints(x, y + h - 2, w)
        h -= 3                          # (the key reminder at the bottom)
        row = y
        self.side_rule(row, x, w, "Party " + self.dots(p.party))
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
        danger = g.team_danger() if g.mode == "dungeon" else None
        if danger and row < y + h - 3:
            self.put_mk(row, x, "{red}%s Team badly hurt{/}" % self.gl["arrow"], maxw=w)
            row += 1
            for l in self.wrap("{gray}Heal with draughts (i), or head home before the next fight.{/}", w)[:2]:
                self.put_mk(row, x, l, maxw=w)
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
        from ..layouts import LAYOUTS, CONDITIONS
        floor_lines = ["{gray}%s{/}" % LAYOUTS[f.layout][0]] + ["{magenta}%s{/}" % CONDITIONS[c][0] for c in f.mods]
        vis = []
        for e in f.entities:
            if e.kind in ("monster", "boss") and (e.x, e.y) in f.visible and not e.data.get("lurker"):
                vis.append(e)
        if vis and row < y + h - 1:
            self.side_rule(row, x, w, "In sight")
            row += 1
            for e in vis[:max(0, y + h - row - 4)]:
                m = e.mon
                known = p.dex(m.sid)["seen"]
                nm = m.sp["name"] if known else "???"
                bound = "{green}+{/}" if p.dex(m.sid)["bound"] else " "
                star = "{yellow}*{/}" if m.gleaming else ""
                if DG.notable_item(m):
                    star += "{yellow}${/}"
                tag = "G" if e.kind == "boss" else RARITY_TAG[m.rarity]
                pack = "{cyan}+1{/}" if e.data.get("pack") is not None else ""
                if e.data.get("band"):
                    pack = "{yellow}+%d{/}" % len(e.data["band"])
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
        from .. import crafting as CR
        eff += ["{yellow}%s{/}" % CR.BOONS[b]["name"] for b in CR.boons(p)]
        if row < y + h - 2:
            self.side_rule(row, x, w, "This floor")
            row += 1
            for l in floor_lines + self.wrap(" ".join(eff), w):
                if row >= y + h:
                    break
                self.put_mk(row, x, l, maxw=w)
                row += 1
        if g.pos == f.stairs and row < y + h:
            self.put_mk(row, x, "{yellow}Stairs down: press >{/}", maxw=w)

    def wall_glyph(self, grid, x, y, ch):
        """A building's outline in town, drawn with the screen's line characters."""
        gl = self.gl
        if ch == "-":
            return gl["h"]
        if ch == "|":
            return gl["v"]

        def at(xx, yy):
            return grid[yy][xx] if 0 <= yy < len(grid) and 0 <= xx < len(grid[yy]) else " "
        right = at(x + 1, y) in "-+D"
        down = at(x, y + 1) in "|+"
        if down:
            return gl["tl"] if right else gl["tr"]
        return gl["bl"] if right else gl["br"]

    def map_char(self, x, y):
        """What the map shows at (x, y): a thing you can see there, else the ground as drawn ("" if unknown)."""
        g = self.game
        f = g.floor
        if (x, y) == tuple(g.pos):
            return "@"
        if (x, y) in f.visible:
            for e in f.entities_at(x, y):
                if not getattr(e, "hidden", False):
                    return e.glyph
        if not f.explored[y][x]:
            return " "
        ch = f.tiles[y][x]
        return self.gl["wall"] if ch == "#" else (self.gl["floor"] if ch == "." else ch)

    def side_rule(self, y, x, w, title=None):
        """A section line across the sidebar, joined to its left edge."""
        self.rule(y, x - 2, w + 3, title)
        self.put(y, x - 2, self.gl["lt"], self.A("gray"))

    def draw_key_hints(self, x, y, w):
        """A reminder of the main keys, at the foot of the sidebar."""
        g = self.game
        d = self.gl["dot"]
        if g.mode == "town":
            hints = ["{yellow}i{/} items %s {yellow}p{/} party %s {yellow}h{/} history" % (d, d),
                     "{yellow}?{/} help %s {yellow}Esc{/} menu" % d]
        else:
            hints = ["{yellow}o{/} explore %s {yellow}>{/} stairs" % d,
                     "{yellow}i{/} items %s {yellow}p{/} party %s {yellow}?{/} help" % (d, d)]
        self.side_rule(y - 1, x, w)
        for i, l in enumerate(hints):
            self.put_mk(y + i, x, l, maxw=w)

    def draw_log(self, x, y, w, h):
        self.rule(y, x, w)
        lines = []
        msgs = list(self.msgs)[-h * 2:]
        fresh = max(0, self.msg_count - self.msg_mark)
        for i, m in enumerate(msgs):
            old = i < len(msgs) - fresh
            lines.extend("{gray}%s{/}" % strip_markup(l) if old else l for l in self.wrap(m, w - 2))
        lines = lines[-(h - 1):]
        for i, l in enumerate(lines):
            self.put_mk(y + 1 + i, x + 1, l, maxw=w - 2)

    # ================================================================ main loop
    def main_loop(self):
        g = self.game
        while True:
            if g.over:
                return
            self.music("town" if g.mode == "town" else "dungeon")
            self.redraw_bg()
            self.scr.refresh()
            tip = TP.field_tip(g)
            if tip:
                self.show_tip(tip, name=TP.hurt_name(g))
                continue
            k = self.key()
            self.msg_mark = self.msg_count          # (what this key brings is drawn bright)
            if k in MOVES:
                dx, dy = MOVES[k]
                g.try_move(dx, dy)
            elif k.startswith("#tile:"):
                self.click_tile(*map(int, k[6:].split(",")))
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
            elif k == "r" and g.mode == "dungeon":
                g.short_rest()
            elif k == "H":
                g.heal_party()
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
            elif k == "h":
                self.history_screen()
            elif k == "?":
                self.help_screen()
            elif k == "f":
                self.log("Battle speed: {yellow}%s{/} (f changes it)" % self.cycle_speed())
            elif k == "O":
                self.options_screen()
            elif k == "Q":
                mark = RP.key_count(g) - 1          # save-and-quit is not part of a run's replay
                if self.confirm("Save and quit?"):
                    RP.unrecord_since(g, max(0, mark))
                    g.save()
                    return "exit"
            elif k == "esc":
                left = self.game_menu(RP.key_count(g) - 1)
                if left:
                    return left

    GAME_MENU = [("Resume", None), ("Party", "party_screen"), ("Inventory", "inventory_screen"),
                 ("Binder sheet", "summoner_screen"), ("Contracts", "quest_screen"),
                 ("Bestiary", "bestiary_screen"), ("Message log", "log_screen"), ("History", "history_screen"),
                 ("Help", "help_screen"), ("Options", "options_screen"), ("Downtime (in town)", "downtime"),
                 ("Save game", "save"),
                 ("Save and quit to title", "title"), ("Save and exit the game", "exit")]

    def game_menu(self, mark):
        """The Escape menu: every screen in one list, plus saving and quitting. Returns "title" or "exit"
        when the player leaves (after saving), None when play goes on. `mark` is the replay key count
        before Escape, so leaving takes the menu's keys out of the run's recording."""
        g = self.game
        sel = 0
        while True:
            i = self.choose("Menu", [label for label, _ in self.GAME_MENU], start=sel)
            if i is None or i == 0:
                return None
            sel = i
            label, what = self.GAME_MENU[i]
            if what == "downtime":
                if g.mode != "town":
                    self.dialog("Downtime", "Downtime is for the days between trips: spend it in Lanternfall.")
                    continue
                from .. import downtime as DT
                DT.menu(g)
                continue
            if what == "save":
                g.save()
                self.log("{green}Game saved.{/}")
                return None
            if what in ("title", "exit"):
                if self.confirm(label + "?"):
                    RP.unrecord_since(g, max(0, mark))
                    g.save()
                    return what
                continue
            getattr(self, what)()

    def click_tile(self, x, y):
        """A click on the map: walk into the tile if it's next to you (attack, talk, open), go down if it's
        the stairs you stand on, or walk there if it's further."""
        g = self.game
        px, py = g.pos
        if g.mode == "dungeon":
            f = g.floor
            if not f.in_bounds(x, y) or not f.explored[y][x]:
                return
            if (x, y) == (px, py):
                if (x, y) == tuple(f.stairs):
                    g.descend()
                return
        elif not (0 <= x < TOWN.TW and 0 <= y < TOWN.TH) or (x, y) == (px, py):
            return
        elif g.town.building_at(x, y):                  # a click on a building: walk to its keeper
            n = g.town.building_at(x, y)
            x, y = n.x, n.y
        if max(abs(x - px), abs(y - py)) == 1:
            g.try_move(x - px, y - py)
        else:
            self.auto_move("to", (x, y))

    def auto_move(self, mode, goal=None):
        """Auto-explore, travel to the stairs, or walk to a clicked tile ('to', goal), one step at a time,
        until something worth stopping for happens or a key is pressed."""
        from .. import travel as TR
        g = self.game
        if mode != "to" and TR.threats(g):
            names = ", ".join(e.mon.label() for e in TR.threats(g)[:3])
            self.log("{yellow}Not with monsters in sight!{/} (%s)" % names)
            return
        reason = None
        self.scr.nodelay(True)
        try:
            for step in range(600):
                feats = TR.visible_features(g) if g.mode == "dungeon" else set()
                reason = g.auto_step(mode, goal)
                if reason is not None:
                    break
                self.redraw_bg()
                self.scr.refresh()
                self.nap(12)
                if self.auto_interrupt(step):
                    reason = "interrupted"
                    break
        finally:
            self.scr.nodelay(False)
        if g.mode != "dungeon" or reason in ("left", "fight", None) or (mode == "to" and reason == "arrived"):
            return
        if mode == "to" and reason == "unknown":
            self.log("You don't know a way there.")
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
                if e.kind == "boss" and m.surname:
                    nm = "%s, %s" % (m.full_name, nm)
                bits = ["Lv %d" % m.level, "{%s}%s{/}" % (RARITY_COLOR[m.rarity], m.rarity), m.ctype]
                if m.gleaming:
                    bits.append("{yellow}Gleaming!{/}")
                if getattr(m, "stray", False):
                    bits.append("{magenta}far from its usual depths{/}")
                rare = DG.notable_item(m)
                if rare:
                    bits.append("{yellow}carrying %s{/} {gray}(%s){/}" % (IT.name(rare), IT.get(rare)["rarity"]))
                note = " {gray}(guardian of this floor){/}" if e.kind == "boss" else (
                    " {green}(you have bound one){/}" if dex["bound"] else " {cyan}(new species!){/}")
                out.append("{%s}%s{/} - %s%s" % (e.color, nm, ", ".join(bits), note))
                if e.kind == "boss" and m.sp["minions"]:
                    mins = [" or ".join(SP.get(s)["name"] if p.dex(s)["seen"] else "something"
                                        for s in slot.split("|")) for slot in m.sp["minions"]]
                    out.append("{red}...with minions at its call:{/} %s. {gray}One fights beside it, the rest step "
                               "in when one falls; bring the guardian down and they scatter.{/}" % ", ".join(mins))
                band = e.data.get("band")
                if band:
                    names = [x.sp["name"] if p.dex(x.sid)["seen"] else "something" for x in band]
                    out.append("{yellow}...leading a war band%s:{/} %s. {gray}One fights beside the leader, the rest "
                               "step in when one falls; bring the leader down and the band breaks.{/}" % (
                        " (%s)" % e.data["band_name"] if e.data.get("band_name") else "", ", ".join(names)))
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
                            "rival": "%s, a rival binder." % e.data.get("name", "Someone"),
                            "adventurer": "%s, a delving %s. Trade, hire or duel?" % (
                                e.mon.full_name, e.mon.kind_name) if e.mon is not None else "A delver.",
                            "prisoners": "%s holds a prisoner (%s)." % (
                                e.data.get("band_name", "A war band"), e.data["captive"].kind_name)
                            if e.data.get("captive") is not None else "Prisoners.",
                            "ritual": "{red}A cult at its altar, chanting. Break it before it ends.{/}",
                            "lair": "{yellow}A dragon asleep on a hoard of gold.{/}",
                            "trader": "%s, a duergar trader with arms for sale." % e.data.get("name", "Someone"),
                            }.get(kind, "Someone."))
            else:
                out.append({"fountain": "A fountain.", "shrine": "A shrine.", "waystone": "A waystone.",
                            "cage": "A caged monster.", "exit": "The way back up to Lanternfall."}.get(e.kind, e.kind))
        if (x, y) == tuple(g.pos):
            out.insert(0, "You.")
        if (x, y) == tuple(f.stairs):
            out.append("{yellow}Stairs down.{/}")
        if not out and f.tiles[y][x] == DG.HAZARD:
            from ..layouts import HAZARDS, biome_index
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
            z = self.tile_w()
            camx, camy = self.cam(g.pos[0], g.pos[1], mw // z, mh, DG.W, DG.H)
            sx, sy = cx - camx, cy - camy
            if 0 <= sx < mw // z and 0 <= sy < mh:
                ch = self.map_char(cx, cy)
                self.put(1 + sy, sx * z, ch if ch.strip() else "X", self.A("yellow") | curses.A_REVERSE)
            y0 = H - logh
            self.put(y0, 0, " " * W)
            self.rule(y0, 0, W)
            for i in range(1, logh):
                self.put(y0 + i, 0, " " * W)
            self.put_mk(y0 + 1, 1, "{yellow}LOOK{/}  arrows move   Tab next thing   Enter details   Esc done", maxw=W - 2)
            for i, l in enumerate(self.wrap(self.describe_tile(cx, cy), W - 2)[:logh - 2]):
                self.put_mk(y0 + 2 + i, 1, l, maxw=W - 2)
            self.scr.refresh()
            k = self.key()
            if k in ("esc", "l", "q"):
                return
            if k.startswith("#tile:"):
                cx, cy = (max(0, min(n - 1, int(v))) for n, v in zip((DG.W, DG.H), k[6:].split(",")))
            elif k in MOVES:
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
