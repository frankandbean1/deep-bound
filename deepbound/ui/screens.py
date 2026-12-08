"""Full screens: inventory, party, gear, loadouts, Menagerie, monster sheets, bestiary, contracts and the summoner sheet."""
import curses

from .. import history as HI, items as IT, species as SP, techniques as TQ
from ..art import portrait
from ..conditions import cond_label
from ..core import ABILS, DTYPE_COLOR, MAX_FLOOR, MAX_LEVEL, PARTY_MAX, RARITY_COLOR, fmt_mod, xp_to_next
from ..monster import BOND_LEVELS, GRADE_COLOR
from ..traits import FIELD_SKILLS, PERSONALITIES, TRAITS, ability_desc, ability_name
from .text import HELP_TEXT


KIND_NAME = {"heal": "Healing", "revive": "Revival", "restore": "Restoration", "vessel": "Binding vessel",
             "gear": "Gear (a monster holds it)", "catalyst": "Ascension catalyst", "growth": "Growth", "tome": "Tome",
             "key": "Key item"}
USE_NAME = {"field": "Used on the map", "battle": "Used in battle", "both": "Used on the map or in battle"}


class ScreensMixin:
    # ================================================================ list + details screens
    def list_screen(self, title, rows, detail, start=0, hint="", keys=()):
        """A full screen: a list on the left (rows, with markup) and details of the selected one on the
        right, drawn by detail(i, y, x, w, h). Returns the index picked (Enter or a click), None (Esc), or
        one of `keys` as it is."""
        sel, top = max(0, min(start, len(rows) - 1)), 0
        d = self.gl["dot"]
        hint = hint or "{yellow}Enter{/} choose %s {yellow}Esc{/} back" % d
        while True:
            self.scr.erase()
            H, W = self.size()
            lw = min(46, max(30, W * 2 // 5))
            self.box(0, 0, H - 1, lw, title, self.A("yellow"))
            self.box(0, lw, H - 1, W - lw, None, self.A("gray"))
            rows_h = H - 3
            if sel < top:
                top = sel
            if sel >= top + rows_h:
                top = sel - rows_h + 1
            for r in range(rows_h):
                i = top + r
                if i >= len(rows):
                    break
                y = 1 + r
                self.zone(y, 1, 1, lw - 2, "#pick%d" % i)
                if i == sel:                    # (bold with a marker: inverted colours turn bars to noise)
                    self.put(y, 2, self.gl["arrow"], self.A("yellow") | curses.A_BOLD)
                    self.put_mk(y, 4, rows[i], maxw=lw - 6, extra=curses.A_BOLD)
                else:
                    self.put_mk(y, 4, rows[i], maxw=lw - 6)
            if top > 0:
                self.put(0, lw - 4, "^", self.A("yellow"))
            if top + rows_h < len(rows):
                self.put(H - 2, lw - 4, "v", self.A("yellow"))
            if rows:
                detail(sel, 1, lw + 2, W - lw - 4, H - 3)
            self.put_mk(H - 1, 1, hint, maxw=W - 2)
            self.scr.refresh()
            k = self.key()
            if k in keys:
                return k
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

    def mon_detail_lines(self, m):
        """Everything worth knowing about one of your monsters at a glance."""
        p = self.game.player
        nick = " {gray}(%s){/}" % m.sp["name"] if m.nick else ""
        out = ["%s%s  Lv %d" % (m.label(), nick, m.level),
               "{%s}%s{/} %s   Grade {%s}%s{/}" % (RARITY_COLOR[m.rarity], m.rarity, m.ctype,
                                                  GRADE_COLOR[m.grade()], m.grade()),
               ""]
        out.append("HP  %s %s" % (self.bar(m.hp, m.max_hp, 14), "{red}fainted{/}" if m.hp <= 0 else
                                   "%d/%d" % (m.hp, m.max_hp)))
        if m.level < MAX_LEVEL:
            need = xp_to_next(m.level)
            n = int(round(14 * m.xp / max(1, need)))
            out.append("XP  {cyan}%s{/}{gray}%s{/} %d/%d" % (self.gl["full"] * n, self.gl["empty"] * (14 - n),
                                                            m.xp, need))
        else:
            out.append("XP  {gray}max level{/}")
        out.append("AC {white}%d{/}   Initiative %s" % (m.ac, fmt_mod(m.init_bonus)))
        out.append(self.section("Techniques"))
        for t in m.techs:
            out.append("{cyan}%s{/} {gray}%s{/} %s" % (TQ.get(t).name, self.gl["dot"], self.tech_line(m, t)))
        out.append(self.section("Ability and traits"))
        out.append("{cyan}%s{/}: %s" % (ability_name(m.ability), ability_desc(m.ability)))
        for t in m.traits:
            tt = TRAITS[t]
            c = "green" if tt["good"] == 1 else ("yellow" if tt["good"] == 0 else "red")
            out.append("{%s}%s{/}: %s" % (c, tt["name"], tt["desc"]))
        if m.field:
            out.append("{green}%s{/} (field skill): %s" % FIELD_SKILLS[m.field])
        out.append(self.section("Gear and bond"))
        out.append("Holding {cyan}%s{/}" % IT.name(m.gear) if m.gear else "{gray}Holding no gear{/}")
        out.append("Bond: {magenta}%s{/}  %s" % (m.bond_name, self.bond_bar(m)))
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
        hp = "{red}fainted{/}" if m.hp <= 0 else self.bar(m.hp, m.max_hp, 8)
        return "%s {%s}%-13s{/} Lv%-2d %s" % (mark, m.color, m.name[:13], m.level, hp)

    # ================================================================ screens
    def inventory_screen(self):
        g = self.game
        p = g.player
        sel = 0
        while True:
            inv = sorted(p.inv.items(), key=lambda kv: (IT.get(kv[0])["kind"], IT.name(kv[0])))
            opts = ["%-22s {gray}x{/}%d" % (IT.name(i), c) for i, c in inv]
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
        """Pick one of mons on a full screen, with the selected monster's card beside the list."""
        if not mons:
            return None
        lead = self.game.player.first_healthy() if self.game else None

        def detail(i, y, x, w, h):
            m = mons[i]
            self.detail_text(self.mon_detail_lines(m), y, x, w, h, art=portrait(m.sp["art"], m.gleaming),
                             color=m.color)
        hint = "{yellow}Enter{/} choose" + ("   {yellow}Esc{/} back" if cancel else "")
        while True:
            k = self.list_screen(title, [self.mon_row(m, m is lead) for m in mons], detail, hint=hint)
            if k is not None or cancel:
                return k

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
        d = self.gl["dot"]
        while True:
            self.scr.erase()
            H, W = self.size()
            p = self.game.player
            known = not foe or p.dex(m.sid)["bound"]
            title = "%s%s  Lv %d" % (m.label(), "" if not m.nick else " {gray}(%s){/}" % m.sp["name"], m.level)
            self.box(0, 0, H - 1, W, title, self.A("cyan"))
            tx = 2
            for i, n in enumerate(pages):
                label = " %s " % n
                self.zone(1, tx, 1, len(label), "#tab%d" % i)
                self.put(1, tx, label, (self.A("yellow") | curses.A_REVERSE) if i == page else self.A("gray"))
                tx += len(label) + 1
            lines = []
            if page == 0:
                lines += ["{%s}%s{/} %s%s" % (RARITY_COLOR[m.rarity], m.rarity, m.ctype,
                                             "   {yellow}* Gleaming *{/}" if m.gleaming else "")]
                if not foe:
                    lines.append("Grade {%s}%s{/}" % (GRADE_COLOR[m.grade()], m.grade()))
                lines.append("")
                lines.append("HP  %s %d/%d" % (self.bar(m.hp, m.max_hp, 16), max(0, m.hp), m.max_hp))
                if not foe:
                    if m.level >= MAX_LEVEL:
                        lines.append("XP  {gray}max level{/}")
                    else:
                        need = xp_to_next(m.level)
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
                    lines.append("{gray}Unknown: bind one to learn its resistances and weaknesses.{/}")
                lines.append(self.section("Ability and traits"))
                hid = " {magenta}(hidden){/}" if m.ability == m.sp["hidden"] else ""
                lines.append("{cyan}%s{/}%s: %s" % (ability_name(m.ability), hid, ability_desc(m.ability)))
                for t in m.traits:
                    tt = TRAITS[t]
                    c = "green" if tt["good"] == 1 else ("yellow" if tt["good"] == 0 else "red")
                    lines.append("{%s}%s{/}: %s" % (c, tt["name"], tt["desc"]))
                if m.field:
                    lines.append("{green}%s{/} (field skill): %s" % FIELD_SKILLS[m.field])
                if m.gear:
                    lines.append("Holding {cyan}%s{/}: %s" % (IT.name(m.gear),
                                                             IT.get(m.gear)["desc"].removeprefix("Gear: ")))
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
                    for i in range(1, lv + 1):
                        lines.append("  {gray}%s: %s{/}" % (BOND_LEVELS[i][1], BOND_LEVELS[i][2]))
                    lines.append("Personality {cyan}%s{/}: %s" % (pers["name"], pers["desc"]))
                    lines.append("{gray}Bond technique at Loyal: %s%s{/}" % (bt.name, " (unlocked)" if m.bond_tech else ""))
                    evo = m.sp["evo"]
                    if evo:
                        to = SP.get(evo["to"])["name"] if p.dex(evo["to"])["seen"] else "???"
                        how = ("at level %d" % evo["level"]) if evo.get("level") else ("with a %s" % IT.name(evo["item"]))
                        if evo.get("bond"):
                            how += " once its bond is %s" % BOND_LEVELS[evo["bond"]][1]
                        lines.append("Ascends into {yellow}%s{/} %s." % (to, how))
                        if m.evo_waits_on_bond():
                            lines.append("  {magenta}It is ready in body, but not yet in heart.{/}")
            elif page == 1:
                for t in m.battle_techs() if not foe else m.techs:
                    tq = TQ.get(t)
                    lines.append(self.section(tq.name))
                    lines.append(self.tech_line(m, t))
                    lines.append("{gray}%s{/}" % tq.desc)
                if not foe:
                    up = [(lv, t) for lv, t in m.sp["learnset"] if lv > m.level]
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
                ("at level %d" % e["level"] + (" with a %s bond" % BOND_LEVELS[e["bond"]][1] if e.get("bond") else ""))
                if e.get("level") else "with a %s" % IT.name(e["item"])))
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
        self.pick("History  %s  %d trips" % (d, tot["trips"]), rows, detail,
                  hint="{yellow}Up/Down{/} trips %s {yellow}Esc{/} close" % d)

    def quest_screen(self):
        p = self.game.player
        if not p.quests:
            self.dialog("Contracts", "No active contracts. Visit Captain Ysolde at the Delvers' Guild.")
            return
        from ..town import _quest_desc, _qstatus
        self.choose("Active contracts", ["%s %s" % (q["title"], _qstatus(q)) for q in p.quests],
                    desc=lambda i: _quest_desc(p.quests[i]))

    def summoner_screen(self):
        p = self.game.player
        s = p.stats
        from ..summoner import PATHS, BACKGROUNDS, TALENTS, CAPSTONES, capstone
        origin = []
        if p.path:
            pd, bd = PATHS[p.path], BACKGROUNDS.get(p.background)
            origin = ["{cyan}%s{/}%s" % (pd["name"], (" - " + bd["name"]) if bd else ""),
                      "{gray}%s{/}" % pd["perks"],
                      "{gray}%s{/}" % bd["perks"] if bd else "",
                      "Power: {yellow}%s{/} - %s" % (pd["power_name"], pd["power_desc"]),
                      "Talents: " + (", ".join(TALENTS[t]["name"] for t in p.talents) or "none yet") +
                      ("  {yellow}(%d to choose){/}" % p.pending_talents() if p.pending_talents() else ""),
                      ("Capstone: {yellow}%s{/} - %s" % (TALENTS[capstone(p)]["name"], TALENTS[capstone(p)]["desc"])
                       if capstone(p) else "{gray}At Binder Rank 10: %s - %s{/}" % (
                           TALENTS[CAPSTONES[p.path]]["name"], TALENTS[CAPSTONES[p.path]]["desc"])
                       if p.path in CAPSTONES else ""),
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

    def victory(self, first, guardian="The Maw of the Deep"):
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
