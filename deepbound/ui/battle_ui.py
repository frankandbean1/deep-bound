"""The battle screen and battle menus."""
from .. import tips as TP
from .. import items as IT, species as SP, techniques as TQ
from ..art import portrait
from ..battlelog import render as render_log
from ..battle import SUPPORT, is_area, partner_only, targets_ally, targets_foe
from ..conditions import CONDITIONS, cond_color, cond_label
from ..core import ABILS, ABIL_NAMES, MAX_LEVEL, RARITY_COLOR, fmt_mod, strip_markup, xp_to_next
from ..traits import ability_name
from .base import RARITY_TAG


class BattleMixin:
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
        self.any_key()
        if b.result == "bound" and TP.due(b.player, "bound"):
            self.show_tip("bound")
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
        while True:
            self.draw_battle(b)
            H, W = self.size()
            hint = " c %s log  f fast " % ("full" if self.settings["compact"] else "compact")
            self.put(H - 1, W - 8 - len(hint), hint, self.A("gray"))
            self.put(H - 1, W - 8, " [v] ", self.A("yellow"))
            self.scr.refresh()
            k = self.any_key()
            if k == "c":
                self.toggle("compact")
            elif k == "f":
                self.toggle("fast")
                return
            else:
                return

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
            team = "".join("{green}o{/}" if m.hp > 0 else "{red}x{/}" for m in b.foe_list)
            self.put_mk(6, W - 22, " team: %s " % team, maxw=20)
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
        top = "Rival: %s" % b.trainer["name"] if b.kind == "trainer" else (
            "Guardian" if b.kind == "boss" else "Wild pack")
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
        for m in render_log(self.blog[-(logh * 3):], self.settings["compact"]):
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
        else:
            self.put_mk(y, x, "%s  Lv %d  {%s}%s{/} %s%s" % (m.label(), m.level, RARITY_COLOR[m.rarity], m.rarity,
                                                             m.ctype, star), maxw=w)
        hp ="HP %s %d/%d" % (self.bar(m.hp, m.max_hp, 12 if compact else 20), m.hp, m.max_hp)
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
