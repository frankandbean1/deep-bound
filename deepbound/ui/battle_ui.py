"""The battle screen and battle menus."""
import curses
import re

from .. import tips as TP
from .. import items as IT, species as SP, techniques as TQ
from ..monster import stars
from ..art import portrait
from ..battlelog import render as render_log
from ..battle import SUPPORT, is_area, partner_only, targets_ally, targets_foe
from ..conditions import CONDITIONS, cond_color, cond_label
from ..core import ABILS, ABIL_NAMES, MAX_LEVEL, RARITY_COLOR, fmt_mod, strip_markup
from ..traits import FEATS, ability_name
from .base import RARITY_TAG


def message_cue(text):
    """The sound a battle message makes, if any."""
    if "CRITICAL HIT" in text:
        return "crit"
    if "faints" in text or "fainted" in text:
        return "faint"
    if "Miss" in text and "[d20" not in text.split("Miss")[1]:
        return "miss"
    if " damage" in text and "takes" in text:
        return "hit"
    if "[d20" in text or " uses " in text:
        return "dice"
    if "breaks free" in text or "bursts free" in text:
        return "break"
    return None


def b_double(b):
    return b is not None and b.double


class BattleMixin:
    # ================================================================ battle UI
    def battle_start(self, b):
        self.battle = b
        self.music("boss" if b.kind == "boss" else "battle")
        self.blog = []
        self.unpaused = 0
        self.blog_round = 0
        self.round_at = {}          # round -> where its lines start in the log (older rounds are drawn dim)
        self.shown_hp = {}          # HP as the bars show it (slides toward the real HP: see slide_hp)
        self.battle_hp0 = {m.uid: m.hp for m in b.player.party}
        self.encounter_banner(b)

    # ---- the moment a battle starts: the map, the foe marked, and who it is
    def encounter_banner(self, b):
        g = self.game
        self.cue("encounter")
        if g is None or g.player is None or g.mode != "dungeon" or self.replay_keys is not None and self.fast:
            return
        H, W = self.size()
        self.battle = None
        self.scr.erase()
        self.draw_main()
        self.battle = b
        spot = getattr(g, "battle_spot", None)
        if spot is not None and self.map_origin is not None:
            sx, sy = self.map_xy(*spot)
            e = next(iter(g.floor.entities_at(*spot)), None)
            glyph = e.glyph if e is not None else "!"
            self.put(sy, sx, glyph, self.A("red") | curses.A_REVERSE | curses.A_BOLD)
        kind, color = self.battle_kind(b)
        foes = [c.mon for c in b.foes]
        if b.kind == "trainer":
            line = "{magenta}%s{/} wants to battle!" % b.trainer["name"]
        elif b.kind == "boss":
            gm = foes[0]
            who = "{yellow}%s{/} {gray}(%s){/}" % (gm.full_name, gm.kind_name) if gm.surname else gm.full_label()
            line = "%s, guardian of floor %d, blocks the way!" % (who, g.floor_no)
        elif b.band:
            line = "{red}%s!{/} %s leads %d more." % (b.band_name or "A war band", b.foe_list[0].full_label(),
                                                       len(b.foe_list) - 1)
        elif len(foes) > 1:
            line = "A wild pair: %s!" % " and ".join("%s Lv %d" % (m.full_label(), m.level) for m in foes)
        else:
            m = foes[0]
            line = "%s %s (Lv %d, {%s}%s{/}) attacks!" % ("A wild" if m.name == m.sp["name"] else "", m.full_label(),
                                                         m.level, RARITY_COLOR[m.rarity], m.rarity)
            line = line.strip()
            from ..dungeon import notable_item
            rare = notable_item(m)
            if rare:
                line += " It carries {%s}%s{/}!" % (RARITY_COLOR.get(IT.get(rare)["rarity"], "cyan"), IT.name(rare))
        w = min(W - 4, max(44, len(strip_markup(line)) + 8))
        y, x = H // 2 - 3, (W - w) // 2
        if spot is not None and self.map_origin is not None and y - 1 <= sy <= y + 5:
            y = max(2, sy - 7) if sy > H // 2 else min(H - 6, sy + 3)      # (don't hide the foe)
        self.box(y, x, 5, w, kind, self.A(color))
        n = len(strip_markup(line))
        self.put_mk(y + 2, x + max(2, (w - n) // 2), line, maxw=w - 4)
        self.scr.refresh()
        self.nap({"slow": 1300, "normal": 900, "fast": 250}[self.speed])

    def battle_kind(self, b):
        """(title, colour) for a battle."""
        if b.kind == "trainer":
            return "Rival: %s" % b.trainer["name"], "magenta"
        if b.kind == "boss":
            return "Guardian", "red"
        if b.band:
            return "War band", "yellow"
        return ("Wild pair" if b.double else "Wild encounter"), "cyan"

    # ---- the end: a card with what happened, then back to the map
    def battle_end(self, b):
        if self.unpaused:
            self.battle_pause(b)
        head, color = {"win": ("Victory!", "green"), "bound": ("Bound!", "green"), "fled": ("You got away", "yellow"),
                       "foe_fled": ("The battle is over", "yellow"),
                       "lose": ("Defeat...", "red")}.get(b.result, ("The battle is over", "yellow"))
        lines = self.battle_results(b)
        self.cue({"win": "victory", "bound": "bind", "lose": "defeat"}.get(b.result, "end"))
        if any("grew to level" in l for l in b.log):
            self.cue("levelup")
        self.draw_battle(b)
        H, W = self.size()
        w = min(W - 4, max(46, max([len(strip_markup(l)) for l in lines] + [0]) + 6))
        body = []
        for l in lines:
            body.extend(self.wrap(l, w - 4))
        body = body[:max(1, H - 8)]
        h = len(body) + 4
        y, x = max(1, (H - h) // 2), (W - w) // 2
        self.box(y, x, h, w, "{%s}%s{/}" % (color, head), self.A(color))
        for i, l in enumerate(body):
            self.put_mk(y + 2 + i, x + 2, l, maxw=w - 4)
        self.put(y + h - 1, x + w - 18, " [any key] ", self.A("gray"))
        self.scr.refresh()
        self.any_key()
        if b.result == "bound" and TP.due(b.player, "bound"):
            self.show_tip("bound")
        self.battle = None
        names = ", ".join(strip_markup(m.label()) for m in b.defeated + list(b.bound_all)) or \
            ", ".join(c.name for c in b.foes)
        gold = " +%d gold" % b.gold_won if b.gold_won else ""
        self.log("{%s}%s{/} %s%s" % (color, head, names, gold))
        for l in b.log:
            if "grew to level" in l or "learned" in l:
                self.log(l)

    def battle_results(self, b):
        """Lines for the end-of-battle card."""
        out = []
        if b.bound_all:
            out.append("Bound: %s" % ", ".join(m.label() for m in b.bound_all))
        beaten = [m for m in b.defeated if m not in b.bound_all]
        if beaten:
            out.append("Defeated: %s" % ", ".join(m.label() for m in beaten))
        if b.gold_won:
            out.append("Gold found: {yellow}%d{/}" % b.gold_won)
        xp, order = {}, []
        for l in b.log:
            m = re.match(r"(.+) gains \{cyan\}(\d+) XP\{/\}\.$", l)
            if m:
                if m.group(1) not in xp:
                    order.append(m.group(1))
                xp[m.group(1)] = xp.get(m.group(1), 0) + int(m.group(2))
        if order:
            out.append("XP: " + ", ".join("%s {cyan}+%d{/}" % (k, xp[k]) for k in order))
        out.extend(l for l in b.log if "grew to level" in l or "learned" in l)
        down = [m for m in b.player.party if m.hp <= 0 and self.battle_hp0.get(m.uid, 0) > 0]
        if down and b.result != "lose":
            out.append("{red}Fainted:{/} %s {gray}(heal them, or Maren will in town){/}" % ", ".join(
                m.label() for m in down))
        if b.result == "lose":
            out.append("{red}Your whole team has fallen.{/}")
        elif b.result == "fled":
            out.append("You slip away. Nothing gained, nothing lost.")
        hp = [(m, m.hp) for m in b.player.party if m.hp > 0 and m.uid in b.participants]
        if hp and b.result != "lose":
            out.append("{gray}Team:{/} " + "  ".join("%s %d/%d" % (m.name, h, m.max_hp) for m, h in hp[:4]))
        return out or ["The battle is over."]

    # ---- the log
    def battle_msg(self, b, text):
        if b.round != self.blog_round and b.round > 0:
            self.blog_round = b.round
            self.round_at[b.round] = len(self.blog)
            self.blog.append("{gray}%s Round %d %s{/}" % (self.gl["h"] * 2, b.round, self.gl["h"] * 2))
        self.blog.append(text)
        self.unpaused += 1
        cue = message_cue(text)
        if cue:
            self.cue(cue)
        if self.fast:
            self.shown_hp = {}
            return
        if cue == "crit" and not self.in_browser:
            try:
                curses.flash()                  # (the browser flashes the screen itself)
            except curses.error:
                pass
        self.draw_battle(b)
        self.scr.refresh()
        self.slide_hp(b)
        if self.speed == "slow":
            self.nap(260)                       # (one message at a time)

    def shown(self, m):
        return self.shown_hp.get(id(m), m.hp)

    def slide_hp(self, b, steps=6):
        """Let changed health bars slide to their new value over a few quick frames, instead of jumping."""
        mons = list(b.foe_list) + list(b.player.party)
        start = {id(m): self.shown_hp[id(m)] for m in mons if id(m) in self.shown_hp and self.shown_hp[id(m)] != m.hp}
        # (a hit jolts the card and tints it red; healing tints it green)
        self.jolt = {i: ("red" if m.hp < start[i] else "green") for m in mons for i in [id(m)] if i in start}
        try:
            for k in range(1, steps + 1 if start else 1):
                self.jolt_frame = k if k < steps else 0
                for m in mons:
                    if id(m) in start:
                        a = start[id(m)]
                        self.shown_hp[id(m)] = int(round(a + (m.hp - a) * k / steps))
                self.draw_battle(b)
                self.scr.refresh()
                self.nap(28)
        finally:
            self.jolt, self.jolt_frame = {}, 0
        for m in mons:
            self.shown_hp[id(m)] = m.hp

    def battle_pause(self, b):
        if not self.unpaused:
            return
        self.unpaused = 0
        if self.fast:
            return
        while True:
            self.battle_waiting = True
            try:
                self.draw_battle(b)
            finally:
                self.battle_waiting = False
            H, W = self.size()
            self.put(H - 1, W - 8, " [v] ", self.A("yellow"))
            self.scr.refresh()
            k = self.any_key()
            if k == "c":
                self.toggle("compact")
            elif k == "f":
                if self.cycle_speed() == "fast":
                    return
            elif k == "tab":
                self.peek_map(b)
            else:
                return

    # ---- glancing at the dungeon mid-fight
    def peek_map(self, b):
        g = self.game
        if g is None or g.mode != "dungeon":
            return
        self.battle = None
        try:
            while True:
                self.scr.erase()
                self.draw_main()
                H, W = self.size()
                spot = getattr(g, "battle_spot", None)
                if spot is not None and self.map_origin is not None:
                    sx, sy = self.map_xy(*spot)
                    self.put(sy, sx, "!", self.A("red") | curses.A_REVERSE)
                kind, color = self.battle_kind(b)
                bar = " %s %s Round %d %s the battle is paused: any key goes back to it " % (
                    kind, self.gl["dot"], b.round, self.gl["dot"])
                self.put(0, 0, " " * W, self.A(color) | curses.A_REVERSE)
                self.put(0, max(0, (W - len(bar)) // 2), bar[:W], self.A(color) | curses.A_REVERSE)
                self.scr.refresh()
                k = self.key()
                if not k.startswith("#wheel") and k != "resize":
                    return
        finally:
            self.battle = b

    # ---- drawing
    def battle_header(self, b, W):
        kind, color = self.battle_kind(b)
        g = self.game
        where = ""
        if g is not None and g.mode == "dungeon":
            name, _ = SP.biome_for(g.floor_no)
            where = "Floor %d %s %s" % (g.floor_no, self.gl["dot"], name)
        left = " %s %s Round %d" % (kind, self.gl["dot"], max(1, b.round))
        if b.double:
            left += " %s two on two" % self.gl["dot"]
        right = "%s   [Tab] map " % where
        attr = self.A(color) | curses.A_REVERSE
        self.put(0, 0, " " * W, attr)
        self.put(0, 0, left, attr | curses.A_BOLD)
        if W - len(right) > len(left) + 2:
            self.put(0, W - len(right), right, attr)
            self.zone(0, W - 10, 1, 10, "tab")

    def card(self, c, y, x, w, foe, title, color, portrait_side=None, acting=False):
        """One monster: a box with its name, HP, status and what you know of it, and its portrait beside it
        (portrait_side 'left' or 'right', if there's room)."""
        tint = getattr(self, "jolt", {}).get(id(c.mon)) if getattr(self, "jolt_frame", 0) else None
        shake = (1 if self.jolt_frame % 2 else -1) if tint == "red" and self.jolt_frame < 4 else 0
        self.box(y, x, 6, w, title, self.A(tint or ("yellow" if acting else color)))
        self.draw_combatant(c, y + 1, x + 2, w - 4, foe=foe, compact=b_double(self.battle), acting=acting)
        if portrait_side:
            art = portrait(c.mon.sp["art"], c.mon.gleaming)
            ax = x - 15 if portrait_side == "left" else x + w + 2
            ax = max(0, min(self.size()[1] - 15, ax + shake))
            for i, l in enumerate(art[:6]):
                self.put(y + i, ax, l, self.A(tint) if tint else (self.A(c.mon.color) if c.alive else self.A("gray")))

    def draw_battle(self, b):
        self.scr.erase()
        H, W = self.size()
        self.battle_header(b, W)
        kind, color = self.battle_kind(b)
        p = b.player
        team = "  " + self.dots(b.foe_list) if b.kind == "trainer" or (b.kind == "boss" and len(b.foe_list) > 1) else ""
        mine = "Your team  " + self.dots(p.party)
        if b.double:
            half = W // 2
            for i, c in enumerate(b.foes[:2]):
                t = ("Foes" + team) if i == 0 else ""
                self.card(c, 1, i * half, half if i == 0 else W - half, True, t, color)
            for i, c in enumerate(b.allies[:2]):
                acting = len(b.allies) > 1 and i == b._ai
                t = (mine if i == 0 else "") + ("  {yellow}%s acting{/}" % self.gl["arrow"] if acting else "")
                self.card(c, 7, i * half, half if i == 0 else W - half, False, t.strip(), "gray", acting=acting)
        else:
            cw = min(W, max(50, W * 58 // 100))
            room = W - cw >= 17
            self.card(b.foe, 1, W - cw, cw, True, ("Foe" + team) if team else None, color,
                      portrait_side="left" if room else None)
            self.card(b.ally, 7, 0, cw, False, mine, "gray", portrait_side="right" if room else None)
        self.draw_battle_log(13)

    def draw_battle_log(self, logy):
        """What has happened, newest at the bottom. This round's lines are bright; earlier ones dim. On wide
        screens the log keeps clear of the corner where the command menu opens."""
        H, W = self.size()
        logh = H - logy - 1                     # (the bottom row holds key hints)
        lw = W - 48 if W >= 110 else W
        d = self.gl["dot"]
        lead = "{yellow}any key{/} continue %s " % d if self.battle_waiting else ""
        self.put_mk(H - 1, 1, "%s{yellow}Tab{/} map %s {yellow}c{/} %s log %s {yellow}f{/} %s" % (
            lead, d, "full" if self.settings["compact"] else "short", d,
            "speed: %s" % self.speed),
            maxw=W - 10)
        self.box(logy, 0, logh, lw, "Battle log", self.A("gray"))
        width = lw - 4
        b = self.battle
        mark = self.round_at.get(b.round - 1, 0) if b is not None and b.round > 1 else 0
        mark = min(mark, len(self.blog))        # (the last round and this one stay bright)
        old = render_log(self.blog[max(0, mark - logh * 3):mark], self.settings["compact"])
        new = render_log(self.blog[mark:], self.settings["compact"])
        lines = []
        for m in old:
            lines.extend("{gray}%s{/}" % strip_markup(l) for l in self.wrap(m, width))
        for m in new:
            lines.extend(self.wrap(m, width))
        lines = lines[-(logh - 2):]
        for i, l in enumerate(lines):
            self.put_mk(logy + 1 + i, 2, l, maxw=width)
        if lw < W:
            self.draw_battle_side(logy, lw, W - lw, logh)

    def draw_battle_side(self, y, x, w, h):
        """The corner beside the log (wide screens): your team's health, under where menus open."""
        b = self.battle
        p = b.player
        self.box(y, x, h, w, "Team", self.A("gray"))
        row = y + 1
        for m in p.party:
            if row >= y + h - 1:
                break
            on = b.on_field(m)
            mark = "{yellow}%s{/}" % self.gl["arrow"] if on else " "
            shown = self.shown(m)
            hp = "{red}fainted{/}" if shown <= 0 else "%s %d/%d" % (self.bar(shown, m.max_hp, 10), shown, m.max_hp)
            self.put_mk(row, x + 2, "%s %-12s %s" % (mark, m.name[:12], hp), maxw=w - 4)
            row += 1

    def draw_combatant(self, c, y, x, w, foe, compact=False, acting=False):
        m = c.mon
        p = self.game.player
        star = " {yellow}* Gleaming *{/}" if m.gleaming else ""
        known = p.knows(m.sid)
        if compact:
            star = ""                     # the label already carries the Gleaming star
            self.put_mk(y, x, "%s  Lv %d {%s}[%s]{/}%s" % (m.label(), m.level, RARITY_COLOR[m.rarity],
                                                         RARITY_TAG[m.rarity], star), maxw=w)
            if not c.alive:
                why = "bound!" if c.gone and m in self.battle_bound() else ("gone" if c.gone else "fainted")
                self.put_mk(y + 1, x, "{gray}(%s){/}" % why, maxw=w)
                return
        else:
            what = m.kind_name if m.name != m.kind_name else m.ctype
            self.put_mk(y, x, "%s  Lv %d  {%s}%s{/} %s%s" % (m.label(), m.level, RARITY_COLOR[m.rarity], m.rarity,
                                                             what, star), maxw=w)
        bw = max(8, min(24, w - 22))
        shown = self.shown(m)
        hp = "HP %s %d/%d" % (self.bar(shown, m.max_hp, bw), max(0, shown), m.max_hp)
        if c.temp_hp:
            hp += " {cyan}+%d{/}" % c.temp_hp
        self.put_mk(y + 1, x, hp + "  {gray}AC{/} %d%s" % (c.ac(), " {red}(-%d){/}" % c.ac_pen if c.ac_pen else ""),
                    maxw=w)
        conds = []
        for s, d in c.st.items():
            col = cond_color(s)
            t = d.get("t", 0)
            conds.append("{%s}%s{/}%s" % (col, cond_label(s), "" if t >= 99 else "(%d)" % t))
        self.put_mk(y + 2, x, " ".join(conds) if conds else "{gray}no conditions{/}", maxw=w)
        info = []
        if foe:
            if known:
                if m.vulns:
                    info.append("{yellow}Weak to %s{/}" % ", ".join(sorted(m.vulns)))
                info.append("{gray}%s{/}" % ability_name(m.ability))
            else:
                info.append("{gray}beat or bind one to learn its weaknesses{/}")
            if c.legres:
                info.append("{magenta}Legendary Res. %d{/}" % c.legres)
        else:
            info.append("{gray}%s{/}" % ability_name(m.ability))
            if m.level < MAX_LEVEL:
                info.append("{gray}XP %d/%d{/}" % (m.xp, m.xp_needed()))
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

    def choose_ally(self, b, title):
        """Double battles: your acting monster or its partner, for a heal. Returns a target reference, or None."""
        mine = [b.ally, b.partner(b.ally)]

        def desc(j):
            c = mine[j]
            s = "%s  HP %d/%d" % (c.name, c.mon.hp, c.mon.max_hp)
            if c.temp_hp:
                s += " (+%d temp)" % c.temp_hp
            if c.st:
                s += "\n" + " ".join("{%s}%s{/}" % (cond_color(k), cond_label(k)) for k in c.st)
            return s
        j = self.choose(title, ["%s (itself)" % mine[0].name, mine[1].name], desc=desc, anchor="br",
                        start=1 if mine[1].mon.hp * mine[0].mon.max_hp < mine[0].mon.hp * mine[1].mon.max_hp else 0)
        return None if j is None else b.target_ref(mine[j])

    def choose_action(self, b):
        p = b.player
        tip = TP.battle_tip(b)
        if tip:
            self.draw_battle(b)
            self.show_tip(tip)
        spent = b.double and b.summoner_used     # one summoner action per round in a double battle
        while True:
            self.draw_battle(b)
            g = (lambda t: "{gray}%s{/}" % t) if spent else (lambda t: t)
            opts = ["Fight", g("Bind") if not b.no_bind_reason() else "{gray}Bind{/}", g("Items"), g("Party"),
                    g("Run") if b.kind == "wild" else "{gray}Run{/}", "Inspect"]
            again = b.last_vessel if (b.last_vessel and p.count(b.last_vessel) and not b.no_bind_reason()) else None
            extra = []
            pw = p.power()
            if pw:
                extra.append(("power", "%s%s (%d)%s" % ("" if b.power_left else "{gray}", pw[1], b.power_left,
                                                         "" if b.power_left else "{/}")))
            if again:
                extra.append(("again", "Bind again: %s x%d" % (IT.name(again), p.count(again))))
            if spent:
                extra = [(k, "{gray}%s{/}" % strip_markup(label)) for k, label in extra]
            undo = getattr(b, "undo_name", "")
            if undo:                            # (double battles: go back and re-choose the first monster's move)
                extra.append(("back", "{cyan}Undo: re-choose %s's move{/}" % undo))
            opts = opts[:6] + [label for _, label in extra]

            def adesc(i):
                if i >= 6 and extra[i - 6][0] == "back":
                    return "Go back and choose again for %s. {gray}(Esc does this too.){/}" % undo
                if spent and i in (1, 2, 3, 4) or (spent and i >= 6):
                    return "{gray}You've already acted as summoner this round. This monster must fight.{/}"
                if i >= 6 and extra[i - 6][0] == "power":
                    return "{yellow}%s:{/} %s" % (pw[1], pw[2])
                return ""
            title = "%s - command?" % b.ally.mon.name
            if b.double and len(b.allies) > 1:
                title = "%s (%s) - command?" % (b.ally.mon.name, "left" if b._ai == 0 else "right")
            i = self.choose(title, opts, anchor="br", cancel=bool(undo), desc=adesc,
                            start=(len(opts) - 1 - bool(undo)) if (again and not spent) else 0, keys=("tab", "c", "f"))
            if undo and (i is None or (isinstance(i, int) and i >= 6 and extra[i - 6][0] == "back")):
                return ("back",)
            if i == "tab":
                self.peek_map(b)
                continue
            if i in ("c", "f"):
                if i == "c":
                    self.toggle("compact")
                else:
                    self.cycle_speed()
                continue
            if i is None:
                continue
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
                    pa = b.partner(b.ally)
                    if partner_only(t):
                        return ("tech", a[1], b.target_ref(pa))
                    if targets_ally(t) and pa is not None:
                        who = self.choose_ally(b, "%s - on whom?" % t.name)
                        if who is None:
                            continue
                        return ("tech", a[1], who)
                    if not targets_foe(t) or is_area(t):
                        return a
                    fi = self.choose_foe(b, "%s - at which foe?" % t.name, a[1])
                    if fi is None:
                        continue
                    return ("tech", a[1], fi)
                if a:
                    return a
            elif i == 1:
                if b.no_bind_reason():
                    self.flash(b, b.no_bind_reason())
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
                    if b.vessel_too_weak(vs[j]):
                        return ("{red}Too weak to hold %s.{/} It holds up to %s Potential; %s has %s.\n\n%s" % (
                            b.foe.name, stars(IT.vessel_holds(vs[j])), b.foe.name, stars(b.foe.mon.potential),
                            IT.get(vs[j])["desc"]))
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
        techs = m.battle_techs() + (list(SUPPORT) if b.double and b.partner(b.ally) else []) + ["struggle"]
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
            tag = self.matchup_tag(b, t)
            labels.append((nm + tag) if ok else "{gray}%s{/}" % (nm + strip_markup(tag)))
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

    def matchup_tag(self, b, tid):
        """A short mark for the technique list against a foe you know: x2 (it's weak to this), 1/2 (it
        resists), 0 (immune). Blank for foes you don't know yet, and for techniques without a damage type."""
        t = TQ.get(tid)
        fm = b.foe.mon
        if not t.dtype or not t.damaging or not self.game.player.knows(fm.sid):
            return "    "
        if t.dtype in fm.immunes:
            return " {red}  0{/}"
        if t.dtype in fm.vulns:
            return " {yellow} x2{/}"
        if t.dtype in fm.resists:
            return " {gray}1/2{/}"
        return "    "

    def matchup(self, b, tid):
        t = TQ.get(tid)
        fm = b.foe.mon
        if not t.dtype or not self.game.player.knows(fm.sid):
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

    def choose_feat(self, m, opts):
        """Index into opts of the feat m takes."""
        return self.choose("%s can take a feat!" % m.name, [FEATS[f]["name"] for f in opts], cancel=False,
                           desc=lambda i: FEATS[opts[i]]["desc"] + "\n\n{gray}Feats are special perks. Creatures "
                           "of modest Potential earn them as they grow; mighty ones don't need them.{/}")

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

    def choose_evolve(self, m, opts):
        """A branching ascension: which form (index into opts), or None to wait."""
        p = self.game.player
        names = [SP.get(s)["name"] if p.dex(s)["seen"] else "something new (%s)" % SP.get(s)["name"] for s in opts]
        i = self.choose("%s is ready to ascend - but into what?" % m.name, names + ["Not yet"], cancel=False,
                        desc=lambda i: (SP.get(opts[i])["desc"] + "\n\n{gray}The choice is for life.{/}")
                        if i < len(opts) else "Wait. You'll be asked again next level.")
        return i if i < len(opts) else None

    def choose_tech(self, title, opts, m, prices=None):
        names = [TQ.get(t).name + ("  {yellow}%dg{/}" % prices[i] if prices else "") for i, t in enumerate(opts)]
        return self.choose(title, names, desc=lambda i: self.tech_desc(m, opts[i]))
