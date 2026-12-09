"""Full screens: inventory, party, gear, loadouts, Menagerie, monster sheets, bestiary, contracts and the summoner sheet."""
import curses

from .. import hiring as HR
from .. import history as HI, items as IT, milestones as MS, species as SP, techniques as TQ
from ..art import portrait
from ..conditions import cond_label
from ..core import ABILS, DTYPE_COLOR, MAX_FLOOR, MAX_LEVEL, PARTY_MAX, RARITY_COLOR, fmt_mod
from ..monster import BOND_LEVELS, GRADE_COLOR, stars
from ..traits import FEATS, FIELD_SKILLS, PEOPLES, PERSONALITIES, SCHOOLS, TRAITS, ability_desc, ability_name
from .base import RARITY_TAG
from .text import HELP_TEXT


def _cr_text(cr):
    return {0.125: "1/8", 0.25: "1/4", 0.5: "1/2"}.get(cr, "%d" % cr)


REACTION_TEXT = {"parry": ("Parry", "once a round it turns a melee blow that would just hit aside: +3 AC against it."),
                 "deflect": ("Deflect", "once a round it turns an attack that would just hit aside: +3 AC against it.")}
KIND_NAME = {"heal": "Healing", "revive": "Revival", "restore": "Restoration", "vessel": "Binding vessel",
             "gear": "Gear (a monster holds it)", "catalyst": "Ascension catalyst", "growth": "Growth", "tome": "Tome",
             "key": "Key item", "weapon": "Weapon (for creatures with hands)",
             "armor": "Armour (for creatures with hands)", "shield": "Shield (for creatures with hands)"}
USE_NAME = {"field": "Used on the map", "battle": "Used in battle", "both": "Used on the map or in battle"}


class ScreensMixin:
    # ================================================================ list + details screens
    def item_name_cell(self, iid, width):
        """An item's name padded (or cut with "...") to width columns, in its rarity's colour; the detail
        panel beside the list shows it whole."""
        name = IT.name(iid)
        if len(name) > width:
            name = name[:max(1, width - 3)].rstrip(" ,") + "..."
        cell = name.ljust(width)
        rarity = IT.get(iid).get("rarity")
        if rarity:
            cell = "{%s}%s{/}%s" % (RARITY_COLOR.get(rarity, "white"), name, " " * (width - len(name)))
        return cell

    def list_width(self, wide=False):
        """The width of a list screen's left-hand list (wide: for long rows, such as the Menagerie's)."""
        H, W = self.size()
        return min(56, max(40, W // 2)) if wide else min(46, max(30, W * 2 // 5))

    def list_screen(self, title, rows, detail, start=0, hint="", keys=(), tabs=None, tab=0, wide=False):
        """A full screen: a list on the left (rows, with markup) and details of the selected one on the
        right, drawn by detail(i, y, x, w, h). Returns the index picked (Enter or a click), None (Esc), or
        one of `keys` as it is. With tabs (names), a row of tabs heads the list (tab is the current one);
        Left/Right or a click on another tab returns "#tabN". wide: a wider list (see list_width)."""
        sel, top = max(0, min(start, len(rows) - 1)), 0
        d = self.gl["dot"]
        hint = hint or "{yellow}Enter{/} choose %s {yellow}Esc{/} back" % d
        while True:
            self.scr.erase()
            H, W = self.size()
            lw = self.list_width(wide)
            if tabs:                            # (room for the row of tabs)
                lw = max(lw, min(W // 2, sum(len(t) + 3 for t in tabs) + 3))
            self.box(0, 0, H - 1, lw, title, self.A("yellow"))
            self.box(0, lw, H - 1, W - lw, None, self.A("gray"))
            y0 = 1
            if tabs:
                tx = 2
                for n, name in enumerate(tabs):
                    label = " %s " % name
                    self.zone(1, tx, 1, len(label), "#tab%d" % n)
                    self.put(1, tx, label, (self.A("yellow") | curses.A_REVERSE) if n == tab else self.A("gray"))
                    tx += len(label) + 1
                self.rule(2, 0, lw, joined=True)
                y0 = 3
            rows_h = H - 2 - y0
            if sel < top:
                top = sel
            if sel >= top + rows_h:
                top = sel - rows_h + 1
            for r in range(rows_h):
                i = top + r
                if i >= len(rows):
                    break
                y = y0 + r
                self.zone(y, 1, 1, lw - 2, "#pick%d" % i)
                if i == sel:                    # (bold with a marker: inverted colours turn bars to noise)
                    self.put(y, 2, self.gl["arrow"], self.A("yellow") | curses.A_BOLD)
                    self.put_mk(y, 4, rows[i], maxw=lw - 6, extra=curses.A_BOLD)
                else:
                    self.put_mk(y, 4, rows[i], maxw=lw - 6)
            if top > 0:
                self.put(y0 - 1, lw - 4, "^", self.A("yellow"))
            if top + rows_h < len(rows):
                self.put(H - 2, lw - 4, "v", self.A("yellow"))
            if rows:
                detail(sel, 1, lw + 2, W - lw - 4, H - 3)
            elif tabs:
                self.put_mk(y0, 4, "{gray}(nothing here){/}", maxw=lw - 6)
            self.put_mk(H - 1, 1, hint, maxw=W - 2)
            self.scr.refresh()
            k = self.key()
            if k in keys:
                return k
            if tabs and k.startswith("#tab"):
                return k
            if tabs and k in ("left", "right", "tab"):
                return "#tab%d" % ((tab + (-1 if k == "left" else 1)) % len(tabs))
            if k.startswith("#pick"):
                return int(k[5:])
            if k in ("up", "w", "k", "#wheelup") and rows:
                sel = (sel - 1) % len(rows)
            elif k in ("down", "s", "j", "#wheeldown") and rows:
                sel = (sel + 1) % len(rows)
            elif k == "ppage":
                sel = max(0, sel - rows_h)
            elif k == "npage":
                sel = min(len(rows) - 1, sel + rows_h)
            elif k in ("enter", " ", "e") and rows:
                return sel
            elif k in ("esc", "q", "backspace"):
                return None
            elif len(k) == 1 and k.isdigit() and k != "0" and int(k) <= len(rows):
                return int(k) - 1

    def pick(self, title, rows, detail, hint=""):
        """A full-screen list with details on the right: detail(i) gives the lines (markup) for entry i.
        Returns the index picked, or None."""
        return self.list_screen(title, rows, lambda i, y, x, w, h: self.detail_text(detail(i), y, x, w, h),
                                hint=hint)

    def detail_text(self, lines, y, x, w, h, art=None, color="white"):
        """Draw wrapped markup lines in a details panel, with a portrait at its top right if given."""
        aw = 15 if art and w >= 50 else 0
        if aw:
            for i, l in enumerate(art):
                self.put(y + i, x + w - 14, l, self.A(color))
        out = []
        for l in lines:
            out.extend(self.wrap(l, (w - aw - 1) if len(out) < len(art or []) + 1 and aw else w) if l else [""])
        for i, l in enumerate(out[:h]):
            if l.startswith("\x00"):           # a section heading
                self.rule(y + i, x - 2, w + 4, l[1:], joined=True)
                self.put(y + i, x + w + 1, self.gl["rt"], self.A("gray"))
            else:
                self.put_mk(y + i, x, l, maxw=w if i > len(art or []) or not aw else w - aw - 1)

    def section(self, title):
        """A heading line for detail_text."""
        return "\x00" + title

    def potential_line(self, m, foe=False):
        """Its Potential as stars, and where it stands against its peak; None for the original bestiary."""
        pot = m.potential
        if pot is None:
            return None
        line = "Potential {yellow}%s{/} %s" % (stars(pot), m.potential_name)
        if foe:
            return line
        if m.peak >= MAX_LEVEL:
            return line + "{gray}, never stops growing{/}"
        if m.level >= m.peak:
            more = "" if m.breakthrough or pot >= 5 else "; Loyal bond breaks through"
            return line + "{gray}, peaked at Lv %d%s{/}" % (m.peak, more)
        return line + "{gray}, grows fast until Lv %d{/}" % m.peak

    def mon_detail_lines(self, m):
        """Everything worth knowing about one of your monsters at a glance."""
        p = self.game.player
        nick = " {gray}(%s){/}" % m.kind_name if m.name != m.kind_name else ""
        out = ["%s%s  Lv %d" % (m.label(), nick, m.level),
               "{%s}%s{/} %s   Grade {%s}%s{/}" % (RARITY_COLOR[m.rarity], m.rarity, m.ctype,
                                                  GRADE_COLOR[m.grade()], m.grade())]
        if self.potential_line(m):
            out.append(self.potential_line(m))
        out.append("")
        out.append("HP  %s %s" % (self.bar(m.hp, m.max_hp, 14), "{red}fainted{/}" if m.hp <= 0 else
                                   "%d/%d" % (m.hp, m.max_hp)))
        if m.level < MAX_LEVEL:
            need = m.xp_needed()
            n = int(round(14 * m.xp / max(1, need)))
            out.append("XP  {cyan}%s{/}{gray}%s{/} %d/%d" % (self.gl["full"] * n, self.gl["empty"] * (14 - n),
                                                            m.xp, need))
        else:
            out.append("XP  {gray}max level{/}")
        out.append("AC {white}%d{/}   Initiative %s   Hit Dice %d/%d {gray}(d%d){/}" % (
            m.ac, fmt_mod(m.init_bonus), m.hit_dice_left, m.hit_dice, m.hit_die))
        out.append(self.section("Techniques"))
        from .. import crafting as CR
        for t in m.techs:
            rank = CR.tech_rank(m, t)
            grown = " {yellow}%s{/}" % CR.RANK_NAMES[rank] if rank else ""
            out.append("{cyan}%s{/}%s {gray}%s{/} %s" % (TQ.get(t).name, grown, self.gl["dot"], self.tech_line(m, t)))
        out.append(self.section("Ability and traits"))
        out.append("{cyan}%s{/}: %s" % (ability_name(m.ability), ability_desc(m.ability)))
        for t in m.traits:
            tt = TRAITS[t]
            c = "green" if tt["good"] == 1 else ("yellow" if tt["good"] == 0 else "red")
            out.append("{%s}%s{/}: %s" % (c, tt["name"], tt["desc"]))
        if m.people:
            out.append("{cyan}%s{/} (people): %s" % (PEOPLES[m.people]["name"], PEOPLES[m.people]["desc"]))
        if m.school in SCHOOLS:
            out.append("{magenta}%s{/} (magic): %s" % (SCHOOLS[m.school]["name"], SCHOOLS[m.school]["desc"]))
        out += ["{cyan}%s{/} (reaction): %s" % REACTION_TEXT[r] for r in m.sp.get("reactions", [])]
        if "shield" in m.techs:
            out.append("{cyan}Shield{/} (reaction): once a round it can cast Shield as a blow lands, +5 AC against it.")
        for f in m.feats:
            out.append("{yellow}%s{/} (feat): %s" % (FEATS[f]["name"], FEATS[f]["desc"]))
        for x in m.infusions:
            if x in CR.INFUSIONS:
                out.append("{magenta}%s{/} (infusion): %s" % (CR.INFUSIONS[x]["name"], CR.INFUSIONS[x]["desc"]))
        if len(m.infusions) < CR.slots(m):
            out.append("{gray}Infusion slots: %d of %d used (Ione, in town).{/}" % (len(m.infusions), CR.slots(m)))
        if m.field:
            out.append("{green}%s{/} (field skill): %s" % FIELD_SKILLS[m.field])
        out.append(self.section("Gear and bond"))
        worn = m.worn()
        out.append(", ".join(self.worn_label(m, i) for _, i in worn) if worn else "{gray}Wearing no gear{/}")
        out.append("Bond: {magenta}%s{/}  %s" % (m.bond_name, self.bond_bar(m)))
        if m.inspired:
            out.append("{yellow}Inspired:{/} it can reroll one missed attack or failed save.")
        if HR.status_line(m):
            out.append(HR.status_line(m))
        if p is not None and m.evo_waits_on_bond():
            out.append("{magenta}Ready to ascend once its bond grows.{/}")
        return out

    def bond_bar(self, m):
        lv = m.bond_level
        if lv + 1 >= len(BOND_LEVELS):
            return "{magenta}max{/}"
        need = BOND_LEVELS[lv + 1][0]
        n = min(10, int(10 * m.bond // need))
        return "{magenta}%s{/}{gray}%s{/} %d/%d to %s" % (self.gl["full"] * n, self.gl["empty"] * (10 - n), m.bond,
                                                       need, BOND_LEVELS[lv + 1][1])

    def mon_row(self, m, lead=False):
        """One monster as a list row: name, level, and a small health bar."""
        mark = "{yellow}%s{/}" % self.gl["alive"] if lead else " "
        if m.dead:
            hp = "{red}dead{/}"
        elif m.dying:
            hp = "{red}dying{/} {green}%s{/}{red}%s{/}" % ("*" * m.death_succ, "x" * m.death_fail)
        elif m.hp <= 0:
            hp = "{cyan}stable{/}" if m.stable else "{red}fainted{/}"
        else:
            hp = self.bar(m.hp, m.max_hp, 8)
        return "%s {%s}%-13s{/} Lv%-2d %s" % (mark, m.color, m.name[:13], m.level, hp)

    # ================================================================ screens
    def inventory_screen(self):
        g = self.game
        p = g.player
        sel = 0
        while True:
            inv = sorted(p.inv.items(), key=lambda kv: (IT.get(kv[0])["kind"], IT.name(kv[0])))
            room = self.list_width() - 6 - 5                 # (less " x99")
            opts = ["%s {gray}x{/}%d" % (self.item_name_cell(i, room), c) for i, c in inv]
            keys = ["{gray}%s (key item){/}" % IT.name(k) for k in p.keyitems]
            if not opts and not keys:
                self.dialog("Inventory", "Your pack is empty.")
                return

            def detail(i, y, x, w, h):
                iid = inv[i][0] if i < len(inv) else p.keyitems[i - len(inv)]
                it = IT.get(iid)
                lines = ["{yellow}%s{/}" % it["name"],
                         "{gray}%s%s{/}" % (KIND_NAME.get(it["kind"], it["kind"].title()),
                                            " %s %s" % (self.gl["dot"], USE_NAME[it["use"]]) if it.get("use") in USE_NAME
                                            else ""), ""]
                if i < len(inv):
                    lines.append("You have {white}%d{/}." % inv[i][1])
                lines += ["", it["desc"]]
                if i < len(inv) and it.get("use") in ("field", "both"):
                    lines += ["", "{gray}Enter uses it.{/}"]
                self.detail_text(lines, y, x, w, h)
            i = self.list_screen("Items", opts + keys, detail, start=sel,
                                 hint="{yellow}Enter{/} use %s {yellow}Esc{/} back" % self.gl["dot"])
            if i is None:
                return
            sel = i
            if i >= len(inv):
                continue
            if i >= len(inv):
                continue
            iid = inv[i][0]
            it = IT.get(iid)
            if it["use"] not in ("field", "both"):
                self.dialog(it["name"], it["desc"] + "\n\n{gray}This is used in battle.{/}" if it["use"] == "battle"
                            else it["desc"])
                continue
            needs_target = it["kind"] in ("heal", "revive", "restore", "catalyst", "growth", "tome", "geas") and iid != "trail_rations"
            if IT.wearable(iid):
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

    def choose_monster(self, title, mons, cancel=True, compare=None):
        """Pick one of mons on a full screen, with the selected monster's card beside the list; with
        compare (another monster), the selected one side by side with it instead."""
        if not mons:
            return None
        lead = self.game.player.first_healthy() if self.game else None

        def detail(i, y, x, w, h):
            m = mons[i]
            if compare is not None and m is not compare:
                self.draw_compare(m, compare, y, x, w, h)
                return
            self.detail_text(self.mon_detail_lines(m), y, x, w, h, art=portrait(m.sp["art"], m.gleaming),
                             color=m.color)
        hint = "{yellow}Enter{/} choose" + ("   {yellow}Esc{/} back" if cancel else "")
        while True:
            rows = [self.mon_row(m, m is lead) + (" {cyan}new{/}" if m is compare else "") for m in mons]
            k = self.list_screen(title, rows, detail, hint=hint)
            if k is not None or cancel:
                return k

    def compare_rows(self, a, b):
        """(label, a's value, b's value, which is better: 1 a, -1 b, 0 neither) for a side-by-side look."""
        from ..core import ABILS as AB_
        sa, sb = self.gear_stats(a), self.gear_stats(b)

        def num(label, x, y, signed=False):
            better = 0 if x == y else (1 if x > y else -1)
            f = fmt_mod if signed else str
            return (label, f(x), f(y), better)
        grades = "FEDCBAS"
        rows = [("", "%s Lv %d" % (a.sp["name"], a.level), "%s Lv %d" % (b.sp["name"], b.level), 0),
                ("Rarity", "{%s}%s{/}" % (RARITY_COLOR[a.rarity], a.rarity), "{%s}%s{/}" % (RARITY_COLOR[b.rarity], b.rarity), 0),
                ("Type", a.ctype, b.ctype, 0)]
        ga, gb = a.grade(), b.grade()
        rows.append(("Grade", "{%s}%s{/}" % (GRADE_COLOR[ga], ga), "{%s}%s{/}" % (GRADE_COLOR[gb], gb),
                     0 if ga == gb else (1 if grades.find(ga[0]) > grades.find(gb[0]) else -1)))
        if a.potential is not None and b.potential is not None:
            rows.append(("Potential", "{yellow}%s{/}" % stars(a.potential), "{yellow}%s{/}" % stars(b.potential),
                         0 if a.potential == b.potential else (1 if a.potential > b.potential else -1)))
        rows.append(num("Max HP", a.max_hp, b.max_hp))
        rows.append(("HP now", "%d/%d" % (a.hp, a.max_hp), "%d/%d" % (b.hp, b.max_hp), 0))
        rows.append(num("AC", sa["AC"], sb["AC"]))
        if "hit" in sa and "hit" in sb:
            rows.append(num("To hit", sa["hit"], sb["hit"], signed=True))
            rows.append(("Damage", sa["damage"], sb["damage"], 0))
        rows.append(num("Initiative", sa["Init"], sb["Init"], signed=True))
        for x in AB_:
            rows.append(num(x, sa[x], sb[x]))
        rows.append(("Ability", ability_name(a.ability), ability_name(b.ability), 0))
        ta, tb = [TQ.get(t).name for t in a.techs], [TQ.get(t).name for t in b.techs]
        for i in range(max(len(ta), len(tb))):
            rows.append(("Moves" if i == 0 else "", ta[i] if i < len(ta) else "", tb[i] if i < len(tb) else "", 0))
        rows.append(("Traits", ", ".join(TRAITS[t]["name"] for t in a.traits) or "-",
                     ", ".join(TRAITS[t]["name"] for t in b.traits) or "-", 0))
        rows.append(("Gear", ", ".join(IT.name(i) for _, i in a.worn()) or "-",
                     ", ".join(IT.name(i) for _, i in b.worn()) or "-", 0))
        rows.append(("Bond", a.bond_name, b.bond_name, 0 if a.bond_level == b.bond_level else
                     (1 if a.bond_level > b.bond_level else -1)))
        return rows

    def draw_compare(self, a, b, y, x, w, h):
        """a and b side by side, the better number of each pair in green."""
        lw = 11
        cw = max(10, (w - lw - 2) // 2)
        self.put_mk(y, x + lw, a.label(), maxw=cw - 1)
        self.put_mk(y, x + lw + cw + 2, b.label(), maxw=cw - 1)
        self.rule(y + 1, x - 2, w + 4, joined=True)
        rows = self.compare_rows(a, b)
        if len(rows) > h - 3:                   # (a small window: moves matter more than the six scores)
            rows = [r for r in rows if r[0] not in ABILS]
        for i, (label, va, vb, better) in enumerate(rows[:h - 3]):
            yy = y + 2 + i
            self.put(yy, x, label, self.A("gray"))
            for n, (v, good) in enumerate(((va, better > 0), (vb, better < 0))):
                text = ("{green}%s{/}" % v) if good else v
                self.put_mk(yy, x + lw + n * (cw + 2), text, maxw=cw - 1)
        self.put_mk(y + h - 1, x, "{gray}Green marks the better of each pair.{/}", maxw=w)

    def compare_screen(self, m):
        """Pick any other monster you own and see it side by side with m."""
        p = self.game.player
        others = [o for o in p.party + p.vault if o is not m]
        if not others:
            self.dialog("Ollo", "There's nobody else to compare with.")
            return
        self.choose_monster("Compare with %s" % m.name, others, compare=m)

    def mon_brief(self, m):
        techs = ", ".join(TQ.get(t).name for t in m.techs)
        fld = (" | Field: %s" % FIELD_SKILLS[m.field][0]) if m.field else ""
        tr = ", ".join(TRAITS[t]["name"] for t in m.traits) or "no traits"
        gear = " | Gear: %s" % ", ".join(IT.name(i) for _, i in m.worn()) if m.worn() else ""
        if m.bond_level:
            gear += " | Bond: %s" % m.bond_name
        return "{%s}%s{/} %s | AC %d | Grade {%s}%s{/}%s\nAbility: %s | Traits: %s%s\n%s" % (
            RARITY_COLOR[m.rarity], m.rarity, m.ctype, m.ac, GRADE_COLOR[m.grade()], m.grade(), fld,
            ability_name(m.ability), tr, gear, techs)

    def party_screen(self):
        g = self.game
        p = g.player
        sel = 0
        while True:
            lead = p.first_healthy()

            def detail(i, y, x, w, h):
                m = p.party[i]
                self.detail_text(self.mon_detail_lines(m), y, x, w, h, art=portrait(m.sp["art"], m.gleaming),
                                 color=m.color)
            k = self.list_screen("Party  %s" % self.dots(p.party), [self.mon_row(m, m is lead) for m in p.party],
                                 detail, start=sel,
                                 hint="{yellow}Enter{/} options (inspect, lead, gear...) %s {yellow}Esc{/} back" %
                                      self.gl["dot"])
            if k is None:
                return
            sel = k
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

    SLOT_NAMES = dict(weapon="Weapon", offhand="Shield", armor="Armour", gear="Trinket")

    @staticmethod
    def worn_label(m, iid):
        """A worn piece's name, marked attuned, or working as plain arms until it is."""
        if not IT.needs_attunement(iid):
            return IT.label(iid)
        if iid == m.attuned:
            return IT.label(iid) + " {magenta}(attuned){/}"
        return IT.label(iid) + " {gray}(not attuned: works as a plain %s){/}" % IT.plain_name(iid).lower()

    @staticmethod
    def gear_stats(m):
        """The numbers a piece of gear can change: AC, to hit and damage with its main attack, HP, saves."""
        from ..core import ABILS as AB_
        t = m.armed(TQ.get("weapon_attack")) if "weapon_attack" in m.techs or m.weapon else None
        if t is None:
            dmg = [TQ.get(x) for x in m.techs if TQ.get(x).kind == "attack"]
            t = dmg[0] if dmg else None
        out = dict(AC=m.ac, HP=m.max_hp, Init=m.init_bonus, Saves=sum(m.save_bonus(a) for a in AB_))
        if t is not None:
            out["hit"] = m.prof + m.tmod(t) + m.hit_bonus + t.bonus
            out["damage"] = "%s%s" % (t.dice or "-", fmt_mod(m.tmod(t)) if t.dice else "")
        for a in AB_:
            out[a] = m.score(a)
        return out

    def gear_compare(self, m, iid):
        """ "+1 AC, -1 to hit, damage 1d8+3 -> 1d10+3" for wearing iid in place of what m wears now."""
        from ..core import RNG as R_
        from ..monster import Monster
        state = R_.getstate()                   # (a copy draws a fresh id; keep the dice still)
        twin = Monster.from_dict(m.to_dict())
        R_.setstate(state)
        setattr(twin, IT.slot_of(iid), iid)
        if IT.slot_of(iid) == "weapon" and "two_handed" in IT.get(iid).get("props", []) and twin.offhand:
            twin.offhand = ""
        if IT.needs_attunement(iid):
            twin.attuned = iid                  # (as it would be once attuned)
        a, b = self.gear_stats(m), self.gear_stats(twin)
        parts = []
        for k in ("AC", "hit", "HP", "Init", "Saves", "STR", "DEX", "CON", "INT", "WIS", "CHA"):
            if k in a and k in b and a[k] != b[k]:
                d = b[k] - a[k]
                parts.append("{%s}%+d %s{/}" % ("green" if d > 0 else "red", d, "to hit" if k == "hit" else k))
        if a.get("damage") != b.get("damage") and "damage" in b:
            parts.append("{cyan}damage %s -> %s{/}" % (a.get("damage", "-"), b["damage"]))
        out = ", ".join(parts) or "{gray}no change to its numbers{/}"
        if IT.needs_attunement(iid):
            kept = m.attuned if m.attuned in [i for s, i in m.worn() if s != IT.slot_of(iid)] else ""
            out += ("\n{magenta}Needs attunement.{/} " + (
                "{gray}(Once attuned; its %s would then work as a plain %s.){/}" % (
                    IT.name(kept), IT.plain_name(kept).lower()) if kept else "{gray}It attunes as it puts it on.{/}"))
        return out

    def gear_for(self, m):
        """Fit, swap or remove one monster's gear: its trinket, and arms if it has hands."""
        g = self.game
        p = g.player
        while True:
            pack = sorted([i for i in p.inv if m.can_wear(i)], key=lambda i: (m.slots().index(IT.slot_of(i)),
                                                                              IT.name(i)))
            worn = m.worn()
            attune = [i for _, i in m.unattuned()]
            opts = ["%s: %s" % (self.SLOT_NAMES[IT.slot_of(i)], IT.label(i)) for i in pack]
            opts += ["Take off %s" % IT.label(i) for _, i in worn]
            opts += ["Attune to %s" % IT.label(i) for i in attune]
            opts.append("Done")
            now = "\n".join("%s: %s" % (self.SLOT_NAMES[s], self.worn_label(m, i)) for s, i in worn) \
                or "{gray}Wearing nothing.{/}"
            if len(m.slots()) == 1:
                now += "\n{gray}(No hands for weapons or armour: a trinket only.){/}"

            def desc(k):
                if k < len(pack):
                    cur = getattr(m, IT.slot_of(pack[k]))
                    return "%s\n\n{yellow}Versus %s:{/} %s\n\n%s" % (
                        IT.get(pack[k])["desc"], IT.name(cur) if cur else "nothing", self.gear_compare(m, pack[k]), now)
                if k < len(pack) + len(worn):
                    return IT.get(worn[k - len(pack)][1])["desc"]
                if k < len(pack) + len(worn) + len(attune):
                    i = attune[k - len(pack) - len(worn)]
                    return "%s\n\n{yellow}Attuning:{/} %s\n\n%s" % (IT.get(i)["desc"], self.gear_compare(m, i), now)
                return now
            k = self.choose("%s's gear" % m.name, opts, desc=desc)
            if k is None or opts[k] == "Done":
                return
            if k < len(pack):
                g.equip(m, pack[k])
            elif k < len(pack) + len(worn):
                g.unequip(m, worn[k - len(pack)][0])
            else:
                g.attune(m, attune[k - len(pack) - len(worn)], ask=False)

    def gear_menu(self):
        """Pick any monster you own and change its gear."""
        p = self.game.player
        while True:
            mons = p.party + p.vault
            k = self.choose("Gear - choose a monster", [
                "%-16s %s" % (m.name, ("{cyan}%s{/}" % ", ".join(IT.name(i) for _, i in m.worn()))
                              if m.worn() else "{gray}-{/}") +
                ("  {gray}(vault){/}" if m in p.vault else "") for m in mons],
                desc=lambda k: self.mon_brief(mons[k]))
            if k is None:
                return
            self.gear_for(mons[k])

    MENAGERIE_TABS = ["Party", "Storage", "Items", "Loadouts", "Fallen"]

    def menagerie(self):
        """Ollo's Menagerie: Party, Storage, Items, Loadouts and Fallen tabs."""
        g = self.game
        p = g.player
        tab, sel = 0, [0, 0, 0, 0, 0]
        d = self.gl["dot"]
        while True:
            if tab in (0, 1):
                mons = p.party if tab == 0 else p.vault
                rows = [self.mon_row(m, m is p.first_healthy() and tab == 0) +
                        (" {cyan}%s{/}" % self.gl["arrow"] if m.worn() else "") for m in mons]

                def detail(i, y, x, w, h, mons=mons):
                    m = mons[i]
                    self.detail_text(self.mon_detail_lines(m), y, x, w, h, art=portrait(m.sp["art"], m.gleaming),
                                     color=m.color)
                where = "Party %d/%d" % (len(p.party), PARTY_MAX) if tab == 0 else "%d stored" % len(p.vault)
                hint = "{yellow}Enter{/} %s %s {yellow}Left/Right{/} tabs %s {yellow}Esc{/} leave" % (
                    "send to storage, gear, release..." if tab == 0 else "bring into party, gear, release...", d, d)
            elif tab == 2:
                pack = sorted(p.inv.items(), key=lambda kv: IT.name(kv[0]))
                stash = sorted(p.stash.items(), key=lambda kv: IT.name(kv[0]))
                items = [("pack", i, c) for i, c in pack] + [("stash", i, c) for i, c in stash]
                room = self.list_width(wide=True) - 6 - 12       # (less " x99 stored")
                rows = ["%s {gray}x{/}%-3d %s" % (self.item_name_cell(i, room), c, "{gray}pack{/}" if w == "pack"
                                                   else "{cyan}stored{/}") for w, i, c in items]

                def detail(i, y, x, w, h, items=items):
                    where_, iid, c = items[i]
                    self.detail_text(["{yellow}%s{/}  {gray}x%d{/}" % (IT.name(iid), c),
                                      "{gray}%s{/}" % ("In your pack" if where_ == "pack" else
                                                       "In storage: safe even if your team is wiped out"),
                                      "", IT.get(iid)["desc"], "",
                                      "{gray}Enter %s.{/}" % ("stores all of them" if where_ == "pack"
                                                             else "takes them back into your pack")],
                                     y, x, w, h)
                where = "Items"
                hint = "{yellow}Enter{/} moves between pack and storage %s {yellow}Left/Right{/} tabs %s " \
                       "{yellow}Esc{/} leave" % (d, d)
            elif tab == 4:
                from ..monster import Monster
                fallen = list(reversed(p.graveyard))
                rows = []
                for f in fallen:
                    fm = Monster.from_dict(f["mon"])
                    rows.append("{gray}%s{/} %-13s Lv%-2d {gray}fl %s{/}" % (
                        self.gl["down"], fm.name[:13], fm.level, f.get("floor") or "-"))

                def detail(i, y, x, w, h, fallen=fallen):
                    from ..monster import Monster as M_
                    f = fallen[i]
                    fm = M_.from_dict(f["mon"])
                    lines = ["{red}%s{/}" % fm.full_label(), "Level %d %s" % (fm.level, fm.kind_name),
                             "Died on floor %s%s." % (f.get("floor") or "?", (", fighting %s" % f["cause"])
                                                      if f.get("cause") else ""),
                             "Bound on floor %d; it felled %d foes." % (fm.caught_floor, fm.kills), ""]
                    if self.game.raisable(fm):
                        lines.append("{magenta}A humanoid: Mortimer the necromancer, by the old chapel, "
                                     "could raise it as undead.{/}")
                    lines.append("{gray}Under Nuzlocke rules the dead stay dead.{/}")
                    self.detail_text(lines, y, x, w, h, art=portrait(fm.sp["art"], fm.gleaming), color="gray")
                where = "Fallen (%d)" % len(fallen)
                hint = "{yellow}Left/Right{/} tabs %s {yellow}Esc{/} leave" % d
            else:
                rows = []
                for slot in ("1", "2", "3"):
                    lm, missing = p.loadout_members(slot)
                    rows.append("Team %s  %s" % (slot, ("{gray}%d monsters{/}" % len(lm)) if lm or missing
                                                 else "{gray}empty{/}"))

                def detail(i, y, x, w, h):
                    lm, missing = p.loadout_members(str(i + 1))
                    lines = ["{yellow}Team %d{/}" % (i + 1), ""]
                    lines += ["  " + self.mon_row(m) for m in lm] or ["{gray}Nothing saved here yet.{/}"]
                    if missing:
                        lines.append("{red}%d of this team are no longer with you.{/}" % missing)
                    lines += ["", "{gray}Enter to load this team, or save your current party here. A saved team "
                              "swaps in all at once; the rest of the party goes to storage.{/}"]
                    self.detail_text(lines, y, x, w, h)
                where = "Loadouts"
                hint = "{yellow}Enter{/} load or save %s {yellow}Left/Right{/} tabs %s {yellow}Esc{/} leave" % (d, d)
            k = self.list_screen("Ollo's Menagerie  %s  %s" % (d, where), rows, detail, start=sel[tab], hint=hint,
                                 tabs=self.MENAGERIE_TABS, tab=tab, wide=tab == 2)
            if k is None:
                return
            if isinstance(k, str):
                tab = int(k[4:])
                continue
            sel[tab] = k
            if tab == 0:
                self.menagerie_party(p.party[k])
            elif tab == 1:
                self.menagerie_stored(p.vault[k])
            elif tab == 2:
                where_, iid, c = items[k]
                if where_ == "pack":
                    p.take_item(iid, c)
                    p.stash[iid] = p.stash.get(iid, 0) + c
                else:
                    del p.stash[iid]
                    p.add_item(iid, c)
            elif tab == 3:
                self.menagerie_loadout(str(k + 1))

    def menagerie_party(self, m):
        p = self.game.player
        acts = ["Send to storage", "Swap with a stored monster", "Compare with...", "Gear", "Look", "Release",
                "Back"]
        a = self.choose(m.name, acts)
        if a is None or acts[a] == "Back":
            return
        if acts[a] == "Compare with...":
            self.compare_screen(m)
        elif acts[a] == "Look":
            self.show_monster(m)
        elif acts[a] == "Gear":
            self.gear_for(m)
        elif acts[a] == "Release":
            self.release(m)
        elif len(p.party) <= 1 and acts[a] == "Send to storage":
            self.dialog("Ollo", "You can't go down there with nobody!")
        elif acts[a] == "Send to storage":
            p.vault.append(p.party.pop(p.party.index(m)))
        elif not p.vault:
            self.dialog("Ollo", "Storage is empty: there's nobody to swap with.")
        else:
            v = self.choose_monster("Bring out which monster for %s?" % m.name, p.vault, compare=m)
            if v is not None:
                i = p.party.index(m)
                p.party[i], p.vault[v] = p.vault[v], p.party[i]

    def menagerie_stored(self, m):
        p = self.game.player
        acts = ["Bring into the party", "Compare with...", "Gear", "Look", "Release", "Back"]
        a = self.choose(m.name, acts)
        if a is None or acts[a] == "Back":
            return
        if acts[a] == "Compare with...":
            self.compare_screen(m)
        elif acts[a] == "Look":
            self.show_monster(m)
        elif acts[a] == "Gear":
            self.gear_for(m)
        elif acts[a] == "Release":
            self.release(m)
        elif len(p.party) < PARTY_MAX:
            p.party.append(p.vault.pop(p.vault.index(m)))
        else:
            k = self.choose_monster("Your party's full. Send whom to storage for %s?" % m.name, p.party,
                                    compare=m)
            if k is not None:
                v = p.vault.index(m)
                p.party[k], p.vault[v] = p.vault[v], p.party[k]

    def release(self, m):
        g = self.game
        p = g.player
        if m in p.party and len(p.party) <= 1:
            self.dialog("Ollo", "That's your last party member!")
            return
        if self.confirm("Release %s forever?" % m.name):
            g.unequip_all(m)
            (p.vault if m in p.vault else p.party).remove(m)
            self.dialog("Ollo", "%s scampers off into the hills. Be well, little one." % m.name)

    def menagerie_loadout(self, slot):
        p = self.game.player
        lm, _ = p.loadout_members(slot)
        acts = (["Load this team"] if lm else []) + ["Save the current party here", "Back"]
        a = self.choose("Team %s" % slot, acts)
        if a is None or acts[a] == "Back":
            return
        if acts[a] == "Load this team":
            missing = p.apply_loadout(slot)
            self.dialog("Ollo", "Swapped! Your party is now %s.%s" % (
                ", ".join(m.name for m in p.party),
                "\n{gray}(%d of the saved team are no longer with you.){/}" % missing if missing else ""))
        else:
            p.save_loadout(slot)
            self.dialog("Ollo", "Got it: I'll remember that team as team %s." % slot)

    def show_monster(self, m, foe=False):
        page = 0
        pages = ["Stats", "Techniques", "Lore"]
        d = self.gl["dot"]
        while True:
            self.scr.erase()
            H, W = self.size()
            p = self.game.player
            known = not foe or p.knows(m.sid)
            title = "%s%s  Lv %d" % (m.label(), "" if m.name == m.kind_name else " {gray}(%s){/}" % m.kind_name,
                                     m.level)
            self.box(0, 0, H - 1, W, title, self.A("cyan"))
            tx = 2
            for i, n in enumerate(pages):
                label = " %s " % n
                self.zone(1, tx, 1, len(label), "#tab%d" % i)
                self.put(1, tx, label, (self.A("yellow") | curses.A_REVERSE) if i == page else self.A("gray"))
                tx += len(label) + 1
            lines = []
            if page == 0:
                if m.full_name != m.name:
                    lines.append("{white}%s{/}" % m.full_name)
                lines += ["{%s}%s{/} %s%s" % (RARITY_COLOR[m.rarity], m.rarity, m.ctype,
                                             "   {yellow}* Gleaming *{/}" if m.gleaming else "")]
                if not foe:
                    lines.append("Grade {%s}%s{/}" % (GRADE_COLOR[m.grade()], m.grade()))
                if self.potential_line(m, foe):
                    lines.append(self.potential_line(m, foe))
                lines.append("")
                lines.append("HP  %s %d/%d" % (self.bar(m.hp, m.max_hp, 16), max(0, m.hp), m.max_hp))
                if not foe:
                    if m.level >= MAX_LEVEL:
                        lines.append("XP  {gray}max level{/}")
                    else:
                        need = m.xp_needed()
                        n = int(round(16 * m.xp / max(1, need)))
                        lines.append("XP  {cyan}%s{/}{gray}%s{/} %d/%d" % (self.gl["full"] * n,
                                                                          self.gl["empty"] * (16 - n), m.xp, need))
                lines.append("AC {white}%d{/}   Initiative %s   Proficiency +%d   Passive Perception %d" % (
                    m.ac, fmt_mod(m.init_bonus), m.prof, m.passive_perception))
                lines.append(self.section("Ability scores"))
                row = ["%s {white}%2d{/} {gray}(%s){/}" % (a, m.score(a), fmt_mod(m.mod(a))) for a in ABILS]
                lines.append("   ".join(row[:3]))
                lines.append("   ".join(row[3:]))
                lines.append("Saves  " + "  ".join("%s%s %s" % ("{yellow}" if a in m.sp["saves"] else "{gray}", a,
                                                                 fmt_mod(m.save_bonus(a)) + "{/}")
                                                    for a in ABILS))
                lines.append(self.section("Defences"))
                if known:
                    def dl(xs):
                        return ", ".join("{%s}%s{/}" % (DTYPE_COLOR.get(x, "white"), x) for x in sorted(xs)) or \
                            "{gray}none{/}"
                    lines.append("Resists %s   Weak to %s   Immune to %s" % (dl(m.resists), dl(m.vulns),
                                                                          dl(m.immunes)))
                    ci = sorted(m.cond_immunes)
                    if ci:
                        lines.append("Can't be " + ", ".join(cond_label(c) for c in ci))
                else:
                    lines.append("{gray}Unknown: beat or bind one to learn its resistances and weaknesses.{/}")
                lines.append(self.section("Ability and traits"))
                hid = " {magenta}(hidden){/}" if m.ability == m.sp["hidden"] else ""
                lines.append("{cyan}%s{/}%s: %s" % (ability_name(m.ability), hid, ability_desc(m.ability)))
                for t in m.traits:
                    tt = TRAITS[t]
                    c = "green" if tt["good"] == 1 else ("yellow" if tt["good"] == 0 else "red")
                    lines.append("{%s}%s{/}: %s" % (c, tt["name"], tt["desc"]))
                if m.people:
                    lines.append("{cyan}%s{/} (people): %s" % (PEOPLES[m.people]["name"], PEOPLES[m.people]["desc"]))
                for f in m.feats:
                    lines.append("{yellow}%s{/} (feat): %s" % (FEATS[f]["name"], FEATS[f]["desc"]))
                if not foe and m.feat_levels():
                    left = [lv for lv in m.feat_levels() if lv > m.level]
                    if left:
                        lines.append("{gray}Next feat at level %d.{/}" % left[0])
                if m.field:
                    lines.append("{green}%s{/} (field skill): %s" % FIELD_SKILLS[m.field])
                if m.worn():
                    lines.append(self.section("Gear"))
                for slot, iid in m.worn():
                    desc = IT.get(iid)["desc"].split(": ", 1)[-1]
                    lines.append("%s %s: %s" % (self.SLOT_NAMES[slot], self.worn_label(m, iid), desc))
                if m.armor and m.slowed_by_armor:
                    lines.append("{red}Too weak for its armour: -2 initiative.{/}")
                if m.legres:
                    lines.append("{magenta}Legendary Resistance (%d per battle){/}" % m.legres)
                if m.heart:
                    lines.append("{red}Heart-bound{/}: gains 50% more XP.")
                if not foe:
                    lv = m.bond_level
                    pers = PERSONALITIES[m.personality]
                    bt = TQ.get(pers["tech"])
                    lines.append(self.section("Bond"))
                    lines.append("{magenta}%s{/}  %s" % (m.bond_name, self.bond_bar(m)))
                    if HR.status_line(m):
                        lines.append(HR.status_line(m))
                    for i in range(1, lv + 1):
                        lines.append("  {gray}%s: %s{/}" % (BOND_LEVELS[i][1], BOND_LEVELS[i][2]))
                    lines.append("Personality {cyan}%s{/}: %s" % (pers["name"], pers["desc"]))
                    lines.append("{gray}Bond technique at Loyal: %s%s{/}" % (bt.name, " (unlocked)" if m.bond_tech else ""))
                    evo = m.sp["evo"]
                    if evo:
                        to = " or ".join("{yellow}%s{/}" % (SP.get(t)["name"] if p.dex(t)["seen"] else "???")
                                         for t in m.evo_options())
                        how = ("at level %d" % evo["level"]) if evo.get("level") else ("with a %s" % IT.name(evo["item"]))
                        if evo.get("bond"):
                            how += " once its bond is %s" % BOND_LEVELS[evo["bond"]][1]
                        lines.append("Ascends into %s %s." % (to, how))
                        if m.evo_waits_on_bond():
                            lines.append("  {magenta}It is ready in body, but not yet in heart.{/}")
            elif page == 1:
                for t in m.battle_techs() if not foe else m.techs:
                    tq = TQ.get(t)
                    lines.append(self.section(tq.name))
                    lines.append(self.tech_line(m, t))
                    lines.append("{gray}%s{/}" % self.tech_blurb(m, t))
                if not foe:
                    up = [(lv, t) for lv, t in m.learnset if lv > m.level]
                    if up:
                        lines.append(self.section("Still to learn"))
                        lines.append(", ".join("%s {gray}(Lv %d){/}" % (TQ.get(t).name, lv) for lv, t in up))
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
            self.detail_text(lines, 3, 2, W - 4, H - 5, art=portrait(m.sp["art"], m.gleaming), color=m.color)
            self.put_mk(H - 1, 1, "{yellow}Left/Right{/} pages %s {yellow}Esc{/} close" % d, maxw=W - 2)
            self.scr.refresh()
            k = self.key()
            if k.startswith("#tab"):
                page = int(k[4:])
            elif k in ("right", "tab", "d"):
                page = (page + 1) % len(pages)
            elif k in ("left", "a"):
                page = (page - 1) % len(pages)
            elif k in ("esc", "q", "enter", " ", "#click"):
                return

    BESTIARY_FILTERS = ["All kinds", "Seen but not bound", "By zone", "By creature type", "By challenge rating"]
    CR_BANDS = [(0, 1, "CR 0-1"), (2, 4, "CR 2-4"), (5, 9, "CR 5-9"), (10, 15, "CR 10-15"), (16, 99, "CR 16+")]

    def bestiary_filter(self):
        """Ask for a filter: returns (label, test(sid) -> bool), or None to keep the current one."""
        p = self.game.player
        k = self.choose("Show which kinds?", self.BESTIARY_FILTERS)
        if k is None:
            return None
        if k == 0:
            return "", lambda sid: True
        if k == 1:
            return "seen, not bound", lambda sid: p.dex(sid)["seen"] and not p.dex(sid)["bound"]
        if k == 2:
            zones = list(SP.BIOMES) + [(MAX_FLOOR + 1, 999, "The Endless Below", "red")]
            j = self.choose("Which zone?", [z[2] for z in zones])
            if j is None:
                return None
            lo, hi, name, _ = zones[j]
            return name, lambda sid: bool(SP.get(sid)["floors"]) and SP.get(sid)["floors"][0] <= hi and \
                SP.get(sid)["floors"][1] >= lo
        if k == 3:
            types = sorted({SP.get(x)["ctype"] for x in SP.ORDER})
            j = self.choose("Which type?", types)
            if j is None:
                return None
            return types[j], lambda sid: SP.get(sid)["ctype"] == types[j]
        j = self.choose("Which challenge ratings?", [c[2] for c in self.CR_BANDS])
        if j is None:
            return None
        lo, hi, name = self.CR_BANDS[j]
        return name, lambda sid: SP.get(sid).get("cr") is not None and lo <= SP.get(sid)["cr"] < hi + 1

    def bestiary_screen(self):
        p = self.game.player
        sel = 0
        label, test = "", (lambda sid: True)
        while True:
            ids = [sid for sid in SP.ORDER if test(sid)]
            rows = []
            for sid in ids:
                n = SP.ORDER.index(sid)
                sp = SP.get(sid)
                d = p.dex(sid)
                if d["seen"]:
                    mark = "{green}%s{/}" % self.gl["alive"] if d["bound"] else "{gray}%s{/}" % self.gl["down"]
                    g = "{yellow}*{/}" if d.get("gbound") else ("{yellow}.{/}" if d.get("gseen") else " ")
                    rows.append("%03d %s%s {%s}%-18s{/} {%s}%s{/}" % (
                        n + 1, mark, g, sp["color"], sp["name"][:18], RARITY_COLOR[sp["rarity"]],
                        RARITY_TAG[sp["rarity"]]))
                else:
                    rows.append("{gray}%03d    ???{/}" % (n + 1))

            def detail(i, y, x, w, h, ids=ids):
                if not ids:
                    self.detail_text(["{gray}Nothing matches. Press f to filter differently.{/}"], y, x, w, h)
                    return
                sid = ids[i]
                if not p.dex(sid)["seen"]:
                    self.detail_text(["{gray}You haven't met this monster yet.{/}"], y, x, w, h)
                    return
                sp = SP.get(sid)
                self.detail_text(self.species_lines(sid), y, x, w, h, art=portrait(sp["art"]), color=sp["color"])
            title = "Bestiary  %d seen  %d bound%s" % (p.seen_species(), p.bound_species(),
                                                       ("  %s %s" % (self.gl["dot"], label)) if label else "")
            if not rows:
                rows = ["{gray}(none of these yet){/}"]
            i = self.list_screen(title, rows, detail, start=min(sel, len(rows) - 1), keys=("f",),
                                 hint="{yellow}f{/} filter   {yellow}%s{/} bound  {gray}%s{/} seen  {yellow}*{/} "
                                      "Gleaming   {yellow}Esc{/} close" % (self.gl["alive"], self.gl["down"]))
            if i is None:
                return
            if i == "f":
                got = self.bestiary_filter()
                if got:
                    label, test = got
                    sel = 0
                continue
            sel = i

    LORE_HINT = ["", "Beat one to learn its defences.", "Beat three (or bind one) to learn where it lives and "
                 "what it can do.", "Bind one, or beat six, to learn its full nature and what it becomes."]
    LORE_STUDY = "Or research it during downtime in town."

    def lore_level(self, sid):
        """How much of a kind's entry you know: 0 seen, 1 beaten once, 2 beaten three times or bound,
        3 bound or beaten six times."""
        from .. import downtime as DT
        return DT.lore(self.game.player, sid)

    def species_lines(self, sid):
        """A species' entry: it fills in as you fight and bind more of its kind (see lore_level)."""
        p = self.game.player
        s = SP.get(sid)
        d = p.dex(sid)
        lv = self.lore_level(sid)
        lines = ["{%s}%s{/}" % (s["color"], s["name"]),
                 "{%s}%s{/} %s%s" % (RARITY_COLOR[s["rarity"]], s["rarity"], s["ctype"],
                                     "   {gray}CR %s, %s{/}" % (_cr_text(s["cr"]), stars(s["potential"]))
                                     if lv >= 1 and s.get("cr") is not None else "")]
        lines.append("{gray}Defeated %d%s{/}" % (d.get("defeated", 0), "   bound" if d["bound"] else ""))
        lines += ["", s["desc"]]
        if lv >= 1:
            lines.append(self.section("Defences"))
            lines.append("Resists %s   Weak to %s   Immune to %s" % (
                ", ".join(s["res"]) or "{gray}none{/}", ", ".join(s["vul"]) or "{gray}none{/}",
                ", ".join(s["imm"]) or "{gray}none{/}"))
            if s["cimm"]:
                lines.append("Can't be " + ", ".join(cond_label(c) for c in s["cimm"]))
        if lv >= 2:
            lines.append(self.section("Habitat and habits"))
            if s["floors"]:
                zones = sorted({SP.biome_for(f)[0] for f in range(s["floors"][0], min(s["floors"][1], MAX_FLOOR + 1) + 1)})
                lines.append("Floors %d-%s: %s" % (s["floors"][0], "deepest" if s["floors"][1] > MAX_FLOOR
                                                   else s["floors"][1], ", ".join(zones)))
            else:
                lines.append("{gray}Never found wild: it only comes from ascension, or guards a floor.{/}")
            lines.append("%s or %s   hidden {magenta}%s{/}" % (
                ability_name(s["abilities"][0]), ability_name(s["abilities"][1]), ability_name(s["hidden"])))
            if s["field"]:
                lines.append("{green}%s{/} (field skill): %s" % FIELD_SKILLS[s["field"]])
            if s["legres"]:
                lines.append("{magenta}Legendary Resistance %d{/}" % s["legres"])
            for r in s.get("reactions", []):
                lines.append("{cyan}%s{/} (reaction): %s" % REACTION_TEXT[r])
        if lv >= 3:
            lines.append(self.section("Nature"))
            lines.append("  ".join("%s {white}%d{/}" % (a, v) for a, v in zip(ABILS, s["scores"])))
            lines.append("Hit die d%d   Base AC %d   Saves %s" % (s["hd"], s["ac"], ", ".join(s["saves"]) or "-"))
            lines.append(self.section("Techniques"))
            lines.append(", ".join("%s {gray}(%d){/}" % (TQ.get(t).name, lv_) for lv_, t in s["learnset"]))
            if s["schools"]:
                lines.append("{gray}Each is born to a school of magic, which adds its spells:{/} " + ", ".join(
                    "%s {gray}(%s){/}" % (SCHOOLS[x]["name"], SCHOOLS[x]["adj"]) for x in s["schools"]))
            if s["wild"]:
                lines.append("{gray}Rare in the wild:{/} " + ", ".join(TQ.get(t).name for t in s["wild"]))
            if s["evo"] or s["prevo"]:
                lines.append(self.section("Ascension"))
            if s["evo"]:
                e = s["evo"]
                lines.append("Ascends into %s %s." % (
                    " or ".join(SP.get(t)["name"] for t in [e["to"]] + list(e.get("alt", []))),
                    ("at level %d" % e["level"] + (" with a %s bond" % BOND_LEVELS[e["bond"]][1] if e.get("bond")
                                                    else "")) if e.get("level") else "with a %s" % IT.name(e["item"])))
            if s["prevo"]:
                lines.append("Ascended from %s." % SP.get(s["prevo"])["name"])
        if lv < 3:
            lines += ["", "{gray}%s %s{/}" % (self.LORE_HINT[lv + 1], self.LORE_STUDY)]
        return lines

    def show_species(self, sid):
        """A species' entry on a page of its own (from look mode)."""
        s = SP.get(sid)
        H, W = self.size()
        self.scr.erase()
        self.box(0, 0, H - 1, W, s["name"], self.A("cyan"))
        self.detail_text(self.species_lines(sid), 1, 2, W - 4, H - 3, art=portrait(s["art"]), color=s["color"])
        self.put_mk(H - 1, 1, "{yellow}any key{/} close", maxw=W - 2)
        self.scr.refresh()
        self.any_key()

    def history_screen(self):
        """Past trips, newest first, under an "Overall" entry with the totals."""
        p = self.game.player
        trips = HI.trips(p)
        tot = HI.totals(p)
        d = self.gl["dot"]

        def row(t):
            span = "F%d" % t["start"] + ("-%d" % t["deepest"] if t["deepest"] > t["start"] else "")
            who = t.get("fell_to", "").replace("a wild pair", "pair").replace("a wild ", "")
            end = "{green}home{/} {yellow}+%dg{/}" % t["gold"] if t["how"] == "home" else \
                "{red}wiped{/} {gray}%s{/}" % who[:18]
            return "#%-4d %-7s %s" % (t["n"], span, end)

        def detail(i):
            if i == 0:
                lines = ["{yellow}Every trip so far{/}", "",
                         "Trips {white}%d{/}   home safe {green}%d{/}   wiped out {red}%d{/}" % (
                             tot["trips"], tot["home"], tot["wipes"]),
                         "Deepest floor ever {white}%d{/}   guardians beaten {white}%d{/}" % (
                             p.deepest, len(p.bosses)),
                         "Gold brought home {yellow}%d{/}" % tot["gold"],
                         "Monsters bound {white}%d{/}   defeated {white}%d{/}" % (tot["bound"], tot["defeated"])]
                if tot["killers"]:
                    lines.append(self.section("What wiped you out"))
                    for k, n in sorted(tot["killers"].items(), key=lambda kv: -kv[1])[:6]:
                        lines.append("%s  {gray}%d time%s{/}" % (k[0].upper() + k[1:], n, "" if n == 1 else "s"))
                    worst = sorted(tot["wipe_floors"].items(), key=lambda kv: -kv[1])[:3]
                    lines.append("{gray}Most wipes on floor%s %s{/}" % (
                        "s" if len(worst) > 1 else "", ", ".join("%s (%d)" % kv for kv in worst)))
                if not trips:
                    lines += ["", "{gray}No trips yet. Head down the well!{/}"]
                return lines
            t = trips[i - 1]
            kind = "Daily Delve %s" % t["daily"] if t.get("daily") else "Trip"
            lines = ["{yellow}%s #%d{/}" % (kind, t["n"]), "",
                     "Started on floor {white}%d{/}, got as deep as floor {white}%d{/}." % (t["start"], t["deepest"])]
            if t["how"] == "home":
                lines.append("{green}Came home safe{/} from floor %d with {yellow}%d gold{/}." % (t["end"], t["gold"]))
            else:
                lines.append("{red}Wiped out{/} on floor %d by {white}%s{/}." % (t["end"], t.get("fell_to", "?")))
                if t["gold"]:
                    lines.append("{gray}Lost %d gold you were carrying.{/}" % t["gold"])
            lines.append("Bound {white}%d{/} %s defeated {white}%d{/}" % (t["bound"], d, t["defeated"]))
            if t.get("challenges"):
                from ..modes import summary
                lines.append("{magenta}Challenges: %s{/}" % summary(t["challenges"]))
            return lines
        rows = ["{yellow}Overall{/}"] + [row(t) for t in trips]
        got = MS.earned(p)
        mids = list(MS.MILESTONES)

        def mrow(mid):
            name = MS.MILESTONES[mid][0]
            if mid in got:
                return "{green}%s{/} %s" % (self.gl["alive"], name)
            pr = MS.progress(self.game, mid)
            return "{gray}%s %s%s{/}" % (self.gl["down"], name, "  %d/%d" % (min(*pr), pr[1]) if pr and pr[1] > 1 else "")

        def mdetail(i):
            mid = mids[i]
            name, desc, gold, _ = MS.MILESTONES[mid]
            lines = ["{yellow}%s{/}" % name, "", desc, "", "Reward: {yellow}%d gold{/}" % gold, ""]
            if mid in got:
                lines.append("{green}Earned{/} on trip #%d." % got[mid] if got[mid] else "{green}Earned.{/}")
            else:
                pr = MS.progress(self.game, mid)
                if pr and pr[1] > 1:
                    n = int(round(16 * min(pr[0], pr[1]) / pr[1]))
                    lines.append("{cyan}%s{/}{gray}%s{/} %d of %d" % (self.gl["full"] * n, self.gl["empty"] * (16 - n),
                                                                     min(*pr), pr[1]))
                else:
                    lines.append("{gray}Not yet.{/}")
            return lines
        tab = 0
        while True:
            if tab == 0:
                title, list_rows, fn = "History  %s  %d trips" % (d, tot["trips"]), rows, detail
            else:
                title, list_rows, fn = "Milestones  %s  %d of %d" % (d, len(got), len(mids)), \
                    [mrow(m) for m in mids], mdetail
            k = self.list_screen(title, list_rows, lambda i, y, x, w, h, fn=fn: self.detail_text(fn(i), y, x, w, h),
                                 tabs=["Trips", "Milestones"], tab=tab,
                                 hint="{yellow}Left/Right{/} trips or milestones %s {yellow}Esc{/} close" % d)
            if k is None:
                return
            if isinstance(k, str):
                tab = int(k[4:])

    def quest_screen(self):
        p = self.game.player
        if not p.quests:
            self.dialog("Contracts", "No active contracts. Visit Captain Ysolde at the Delvers' Guild.")
            return
        from ..town import _quest_desc, _qstatus
        self.pick("Contracts  %s  %d active" % (self.gl["dot"], len(p.quests)),
                  ["%s %s" % (q["title"], _qstatus(q)) for q in p.quests],
                  lambda i: ["{yellow}%s{/}  %s" % (p.quests[i]["title"], _qstatus(p.quests[i])), ""] +
                  _quest_desc(p.quests[i]).split("\n") +
                  ["", "{gray}Finished contracts are paid at the Delvers' Guild, in town.{/}"],
                  hint="{yellow}Esc{/} close")

    def summoner_screen(self):
        p = self.game.player
        s = p.stats
        from ..summoner import PATHS, BACKGROUNDS, TALENTS, CAPSTONES, capstone
        lines = ["Binder Rank {yellow}%d{/} %s   {gray}binding DC base %d{/}" % (p.rank(), p.rank_title(), 8 + p.rank()),
                 "Gold {yellow}%d{/} banked%s" % (p.gold, ", {yellow}%d{/} carried" % p.run_gold if p.run_gold else "")]
        from .. import modes as MD_
        lines.append("Rules {%s}%s{/}%s" % ("red" if MD_.nuzlocke(p) else "cyan", MD_.RULES[MD_.rules_id(p)]["name"],
                                            "   {gray}fallen %d, raised %d{/}" % (len(p.graveyard), p.stats.get("raised", 0))
                                            if MD_.nuzlocke(p) else ""))
        if p.path:
            pd, bd = PATHS[p.path], BACKGROUNDS.get(p.background)
            lines.append(self.section("Path and background"))
            lines.append("{cyan}%s{/}%s" % (pd["name"], ("  %s  %s" % (self.gl["dot"], bd["name"])) if bd else ""))
            lines.append("{gray}%s{/}" % pd["perks"])
            if bd:
                lines.append("{gray}%s{/}" % bd["perks"])
            lines.append("Power {yellow}%s{/}: %s" % (pd["power_name"], pd["power_desc"]))
            from .. import skills as SK
            lines.append(self.section("Skills"))
            for sk, (name, stat, desc) in SK.SKILLS.items():
                prof = SK.proficient(p, sk)
                helper = SK.helper(self.game, sk)
                lines.append("%s{yellow}%s %s{/} %s%s" % (
                    "{cyan}" if prof else "", SK.label(self.game, sk).rsplit(" ", 1)[0],
                    SK.label(self.game, sk).rsplit(" ", 1)[1], "{/}" if prof else "",
                    "  {gray}%s%s%s{/}" % ("expertise, " if prof > 1 else "trained, " if prof else "",
                                           "%s helps with %s" % (helper.name, stat) if helper else "", "")))
                lines.append("  {gray}%s{/}" % desc)
            from .. import reputation as REP
            from ..dungeon import BANDS
            rep = {f: n for f, n in p.flags.get("rep", {}).items() if f in BANDS}
            if rep:
                lines.append(self.section("Reputation"))
                for f, n in sorted(rep.items(), key=lambda kv: kv[1]):
                    name, color = REP.standing(n)
                    lines.append("%-26s {%s}%s{/} {gray}(%+d){/}" % (BANDS[f]["name"].capitalize(), color, name, n))
            lines.append(self.section("Talents"))
            for t in p.talents:
                lines.append("{cyan}%s{/}: %s" % (TALENTS[t]["name"], TALENTS[t]["desc"]))
            if not p.talents:
                lines.append("{gray}None yet: each new Binder Rank brings one.{/}")
            if p.pending_talents():
                lines.append("{yellow}%d to choose.{/}" % p.pending_talents())
            cap = capstone(p)
            if cap:
                lines.append("Capstone {yellow}%s{/}: %s" % (TALENTS[cap]["name"], TALENTS[cap]["desc"]))
            elif p.path in CAPSTONES:
                c = TALENTS[CAPSTONES[p.path]]
                lines.append("{gray}At Binder Rank 10: %s, %s{/}" % (c["name"], c["desc"]))
        lines.append(self.section("Progress"))
        lines.append("Deepest floor {white}%d{/}   waystones %s" % (p.deepest, ", ".join(map(str, p.waystones)) or "none"))
        lines.append("Guardians beaten {white}%d{/}   rivals beaten {white}%d{/}   champions beaten {yellow}%d{/}" % (
            len(p.bosses), s.get("rivals", 0), s.get("champions", 0)))
        for ch in p.flags.get("champions", [])[-6:]:
            lines.append("  {yellow}Seal of %s{/} {gray}(%s, floor %d){/}" % (ch["name"].replace("Champion ", ""),
                                                                        ch.get("title") or "binder", ch["floor"]))
        lines.append(self.section("Collection"))
        lines.append("Bestiary {white}%d{/} seen, {white}%d{/} bound of %d" % (
            p.seen_species(), p.bound_species(), len(SP.SPECIES)))
        lines.append("Bound {white}%d{/} (Gleaming %d)   defeated {white}%d{/}" % (
            s.get("bound", 0), s.get("gleam_bound", 0), s.get("defeated", 0)))
        lines.append("Menagerie {white}%d{/}   lost in the depths {white}%d{/}" % (len(p.vault), len(p.lost)))
        lines.append("Key items: %s" % (", ".join(IT.name(k) for k in p.keyitems) or "{gray}none{/}"))
        H, W = self.size()
        self.scr.erase()
        self.box(0, 0, H - 1, W, "Binder %s" % p.name, self.A("cyan"))
        self.detail_text(lines, 1, 2, W - 4, H - 3)
        self.put_mk(H - 1, 1, "{yellow}any key{/} close %s {yellow}h{/} history of your trips" % self.gl["dot"],
                    maxw=W - 2)
        self.scr.refresh()
        if self.any_key() == "h":
            self.history_screen()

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
            if k in ("up", "w", "8", "#wheelup"):
                top = max(0, top - 1)
            elif k in ("down", "s", "2", "#wheeldown"):
                top = min(max(0, len(lines) - (H - 2)), top + 1)
            elif k == "ppage":
                top = max(0, top - (H - 3))
            elif k == "npage":
                top = min(max(0, len(lines) - (H - 2)), top + H - 3)
            elif k != "resize":
                return

    def help_screen(self):
        self.dialog("How to play", HELP_TEXT)

    def victory(self, first, guardian="the guardian"):
        p = self.game.player
        self.dialog("VICTORY", (
            "{yellow}%s is still.{/}\n\n"
            "For the first time in an age, nothing stirs at the bottom of the Undervault. Word travels up the well "
            "faster than you do: when you climb into Lanternfall, every lantern in town is lit.\n\n"
            "You have conquered the Undervault, Binder %s.\n\n"
            "But the stairs keep going down. Into the Endless Below, where every monster is at its peak, and "
            "legends walk more often than they should...\n\n"
            "{gray}(You can keep descending, and keep filling your bestiary: %d/%d bound.){/}" % (
                guardian, p.name, p.bound_species(), len(SP.SPECIES))) if first else
            "{yellow}%s falls again.{/} Lanternfall cheers, a little more tiredly this time." % guardian)
