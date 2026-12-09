"""Battles: fights, guardians, binding, defeats and what they bring."""
from ..core import RNG, MAX_FLOOR, RARITY_COLOR
from .. import species as SP
from .. import items as IT
from .. import techniques as TQ
from .. import dungeon as DG
from .. import quests as QS
from .. import history as HI
from .. import milestones as MS
from .. import hiring as HR
from .. import forge as FG
from ..battle import Battle


class BattlesMixin:
    # ================================================================ battles
    def encounter(self, e):
        if not self.player.first_healthy():
            self.wipe()
            return
        if e.kind == "boss":
            minions = DG.guardian_minions(e.mon, self.floor_no)
            if minions and e.mon.hp > 0:
                self.fight(Battle(self, [e.mon] + minions, kind="boss", double=True), e)
                return
            kind = "boss"
        else:
            kind = "wild"
        ambush = e.data.get("lurker") or e.data.get("still")
        if e.data.get("lurker"):
            self.ui.log("{red}The chest opens its mouth!{/}")
        band = [m for m in e.data.get("band", []) if m.hp > 0]
        if kind == "wild" and band and e.mon.hp > 0:
            first = self.parley(e, band)
            if first == "done":
                return
            b = Battle(self, [e.mon] + band, kind=kind, double=True, band=True, ambush=bool(ambush), first_strike=first)
            b.band_name = e.data.get("band_name", "")
            self.fight(b, e)
            return
        mate = e.data.get("pack")
        if kind == "wild" and mate is not None and mate.hp > 0 and e.mon.hp > 0:
            self.fight(Battle(self, [e.mon, mate], kind=kind, double=True), e)
            return
        if kind == "wild" and e.mon.hp <= 0:
            # its leader is down (a fight with a pair or a band that ended some other way): whoever is still
            # standing fights on, or, with nobody left, the spot is empty
            left = [m for m in ([mate] if mate is not None else []) + e.data.get("band", []) if m.hp > 0]
            if not left:
                if e in self.floor.entities:
                    self.floor.entities.remove(e)
                return
            e.data["mon"] = left[0]
            e.glyph, e.color = left[0].glyph, left[0].color
            e.data.pop("pack", None)
            e.data["band"] = [m for m in e.data.get("band", []) if m is not left[0]]
            return self.encounter(e)
        self.fight(Battle(self, [e.mon], kind=kind, ambush=bool(ambush)), e)

    # ================================================================ Nuzlocke: the dying and the dead
    def tend_the_dying(self, cause=""):
        """After a battle (Nuzlocke rules): a healer in the party, or the binder's Medicine check, saves the
        dying; the rest roll death saves until they are stable or dead. Then the dead are buried."""
        from .. import modes as MD, skills as SK
        from ..battle.death import death_save
        p = self.player
        if not MD.nuzlocke(p) or MD.is_daily(self):     # (Pell's loaned monsters never die)
            return
        for m in [x for x in p.party if x.dying]:
            if self.field_active("healer"):
                m.stable = True
                self.ui.log("{cyan}Your healer reaches %s in time: it's stable.{/}" % m.label())
                continue
            ok, note = SK.check(self, "medicine", 10 + 2 * m.death_fail)
            if ok:
                m.stable = True
                self.ui.log("{cyan}You bind %s's wounds: it's stable.{/} %s" % (m.label(), note))
                continue
            self.ui.log("{red}You can't stop the bleeding on %s.{/} %s" % (m.label(), note))
            while m.dying:
                death_save(m, self.ui.log)
        for m in [x for x in p.party if x.dead]:
            self.bury(m, cause)

    def bury(self, m, cause=""):
        """A monster has died (Nuzlocke rules): it leaves the party for the graveyard, with its story."""
        p = self.player
        for lst in (p.party, p.vault):
            if m in lst:
                lst.remove(m)
        self.unequip_all(m) if hasattr(self, "unequip_all") else None
        p.graveyard.append(dict(mon=m.to_dict(), floor=self.floor_no, cause=cause, trip=p.runs))
        p.stats["died"] = p.stats.get("died", 0) + 1
        self.ui.dialog("A death in the dark", "{red}%s has died%s.{/}\n\nLevel %d %s, bound on floor %d. %s" % (
            m.full_label(), " on floor %d" % self.floor_no if self.floor_no else "", m.level, m.kind_name,
            m.caught_floor, "Its name goes in your book of the fallen." if not cause else
            "It fell to %s. Its name goes in your book of the fallen." % cause))

    def parley(self, e, band):
        """Meeting a war band: fight, or try the binder's skills first. Returns "done" (no fight), True (you
        strike first), "foe" (they do) or False (a plain fight)."""
        from .. import skills as SK, reputation as REP
        fac = REP.faction_of(e)
        rep = REP.get(self.player, fac)
        if rep >= REP.FRIENDLY and not e.data.get("hunting"):
            return "done" if REP.friendly_help(self, e) else False
        if e.data.get("parleyed"):
            return False
        e.data["parleyed"] = True               # (one try at words per band)
        grudge = 5 if rep <= REP.HOSTILE else 0     # (they have sworn to see you dead)
        lead = e.mon
        name = e.data.get("band_name") or "the war band"
        size = 1 + len(band)
        opts = ["Fight", "Talk them down (%s)" % SK.label(self, "persuasion"),
                "Threaten them (%s)" % SK.label(self, "intimidation"),
                "Creep up and strike first (%s)" % SK.label(self, "stealth")]
        k = self.ui.choose("%s (%s, Lv %d, and %d more) bar the way." % (name, lead.kind_name, lead.level, size - 1),
                           opts)
        if not k:
            return False
        if k == 1:
            ok, note = SK.check(self, "persuasion", SK.dc_for(self, 11, size + grudge))
            if ok:
                REP.change(self, fac, +1, "you let each other be")
                self.floor.entities.remove(e)
                self.ui.log("{green}You talk %s out of a fight. They let you pass and melt into the dark.{/} %s"
                            % (name, note))
                return "done"
            self.ui.log("{red}%s won't hear it.{/} %s" % (lead.name, note))
            return False
        if k == 2:
            ok, note = SK.check(self, "intimidation", SK.dc_for(self, 13, size + grudge // 2))
            if ok:
                REP.change(self, fac, -1, "you humiliated them")
                gold = 15 * size * (1 + self.floor_no // 3)
                self.floor.entities.remove(e)
                self.player.run_gold += gold
                self.ui.log("{green}%s break and run, dropping {yellow}%d gold{/}{green} as they go.{/} %s"
                            % (name, gold, note))
                return "done"
            self.ui.log("{red}%s laughs, and its band rushes you!{/} %s" % (lead.name, note))
            return "foe"
        ok, note = SK.check(self, "stealth", SK.dc_for(self, 10, size))
        self.ui.log(("{green}You creep up unseen.{/} %s" if ok else "{red}A stone turns under your foot.{/} %s") % note)
        return True if ok else False

    def trainer_battle(self, e):
        if not self.player.first_healthy():
            self.wipe()
            return "lose"
        d = e.data
        for m in d["team"]:
            m.restore()
        b = Battle(self, d["team"], kind="trainer", trainer=dict(
            name=d["name"], reward=d["reward"], quote_lose=d.get("quote_lose")), double=d.get("double", False))
        return self.fight(b, e)

    def fight(self, b, e=None):
        self.fights = getattr(self, "fights", 0) + 1
        p = self.player
        if not p.first_healthy():
            self.wipe()
            return "lose"
        if e is not None and e.data.get("called") and b.foe.legres:
            b.foe.legres -= 1
        kills0 = {m.uid: m.kills for m in p.party}
        standing0 = {m.uid for m in p.party if m.hp > 0}
        self.battle_spot = (e.x, e.y) if e is not None else None      # (where the fight is, for the map)
        self.ui.battle_start(b)
        res = b.run()
        self.ui.battle_end(b)
        f = self.floor
        if b.gold_won:
            self.gain_gold(b.gold_won, log=False)
        if res == "win":
            if e is not None and e in f.entities:
                f.entities.remove(e)
            if e is not None and e.kind == "boss" and b.foe_list[0] not in b.bound_all:
                f.boss_alive = False
                self.boss_down(b.foe_list[0], bound=False)    # (a bound guardian is handled by on_bind)
            if b.kind == "trainer":
                p.stats["rivals"] = p.stats.get("rivals", 0) + 1
                if e is not None and e.data.get("corvin"):
                    p.add_item(RNG.choice(["runed_vessel", "superior_draught", "focus_elixir", "phoenix_ash"]))
        elif res == "bound":
            if e is not None and e in f.entities:
                f.entities.remove(e)
        if b.band and res in ("win", "bound"):
            from .. import reputation as REP
            REP.change(self, REP.faction_of(b.foe_list[0]), -2, "you broke one of their bands")
        if res in ("win", "bound", "foe_fled"):
            for m in b.bound_all:
                self.on_bind(m, e)
            HR.band_offer(self, b)
        elif b.bound_all:
            self.ui.log("{red}In the chaos, the vessel%s you sealed crack%s open and %s slip%s away.{/}" % (
                ("s", "", "they", "") if len(b.bound_all) > 1 else ("", "s", "it", "s")))
        elif res == "fled":
            if e is not None:
                e.data["cooldown"] = 6
        if res == "foe_fled" and e is not None and e in f.entities:
            f.entities.remove(e)                    # (it slinks off: it isn't waiting there to be bumped again)
        if res == "lose":
            self.run["fell_to"] = HI.describe_foes(b)
            self.wipe()
            return res
        self.tend_the_dying(HI.describe_foes(b))
        MS.check(self, "battle", battle=b, result=res,
                 fainted=any(m.uid in standing0 and m.hp <= 0 for m in p.party + p.vault))
        for m in p.party:
            if m.uid in b.participants:
                n = 2 if res in ("win", "bound") and m.hp > 0 else 1
                extra = self.personality_bond(m, b, res, kills0.get(m.uid, m.kills))
                self.bond_gain(m, n + extra)
                if extra:
                    self.inspire(m)
        self.growth_all()
        self.check_talents()
        return res

    BOND_PER_FLOOR = 1

    def personality_bond(self, m, b, res, kills_before):
        """Extra bond a monster's personality earns it from a battle it fought in."""
        won = res in ("win", "bound")
        pers = m.personality
        if pers == "brave" and m.kills > kills_before:
            return 1
        if pers == "proud" and res == "win" and b.kind in ("trainer", "boss"):
            return 2
        if pers == "steadfast" and won and 0 < m.hp * 4 < m.max_hp:
            return 1
        return 0

    INSPIRED_BY = dict(brave="it landed a knockout", proud="it beat a mighty foe",
                       steadfast="it came through badly hurt", gentle="you tended its wounds",
                       playful="it explored deeper than ever", curious="it met a new kind of creature")

    def inspire(self, m):
        """Heroic Inspiration: a monster that acts true to its personality may reroll one missed attack or
        failed saving throw, once, whenever it likes (the game spends it at the first one). It holds one
        at a time."""
        if m.inspired or m.dead:
            return
        m.inspired = True
        self.ui.log("{yellow}%s is inspired{/} {gray}(%s){/}: it can reroll one missed attack or failed save." % (
            m.label(), self.INSPIRED_BY.get(m.personality, "it was itself")))

    def bond_gain(self, m, n):
        """Add bond points; announce a new bond level."""
        from ..monster import BOND_LEVELS
        before = m.bond_level
        if m.geas:
            n *= 0.5                    # a Geas holds it, but it doesn't make it like you
        m.bond += n * (1 + self.player.perk("bond_pct") / 100.0)
        if m.bond_level > before:
            need, name, perk = BOND_LEVELS[m.bond_level]
            extra = ""
            if before < m.LOYAL <= m.bond_level and m.bond_tech:
                t = TQ.get(m.bond_tech)
                m.uses[t.id] = m.max_uses(t.id)
                extra += "\n\n{cyan}%s unlocks its bond technique: %s!{/} %s {gray}(A fifth technique, " \
                         "using its best ability.){/}" % (m.name, t.name, t.desc)
            to = m.sp["evo"] and m.sp["evo"].get("to")
            if to and m.sp["evo"].get("bond", 99) <= m.bond_level and before < m.sp["evo"]["bond"]:
                extra += "\n\n{yellow}%s trusts you enough to ascend%s.{/}" % (
                    m.name, "" if m.level >= m.sp["evo"]["level"] else " when it reaches level %d" % m.sp["evo"]["level"])
            self.ui.dialog("Bond", "{magenta}Your bond with %s deepens: %s!{/}\n\n%s%s" % (m.name, name, perk, extra))

    def equip(self, m, iid):
        """Give m a piece of gear (a trinket, weapon, shield or armour) from the pack; whatever it had in
        that slot goes back in the pack. Returns False (and says why) if it can't wear it."""
        p = self.player
        slot = IT.slot_of(iid)
        if not m.can_wear(iid):
            self.ui.log("%s can't use the %s." % (m.label(), IT.name(iid)))
            return False
        if slot == "offhand" and m.two_handed:
            self.ui.log("%s needs both hands for its %s. Take that off first." % (m.label(), IT.name(m.weapon)))
            return False
        if not p.take_item(iid):
            return False
        old = getattr(m, slot)
        if old:
            p.add_item(old)
        setattr(m, slot, iid)
        note = " (the %s goes back in your pack)" % IT.name(old) if old else ""
        if slot == "weapon" and m.two_handed and m.offhand:
            p.add_item(m.offhand)
            note += " (it needs both hands, so the %s goes in your pack)" % IT.name(m.offhand)
            m.offhand = ""
        verb = {"armor": "now wears", "offhand": "now carries"}.get(slot, "now holds")
        self.ui.log("%s %s the {cyan}%s{/}%s." % (m.label(), verb, IT.name(iid), note))
        if IT.needs_attunement(iid):
            self.attune(m, iid)
        m.hp = min(m.hp, m.max_hp)
        return True

    def attune(self, m, iid, ask=True):
        """Attune m to iid, a Very Rare or better piece it wears. A monster attunes to one piece at a time:
        if it is attuned to another it still wears, ask first. True if it is now attuned to iid."""
        if m.attuned == iid:
            return True
        old = m.attuned if m.attuned in [i for _, i in m.worn()] else ""
        if old and ask and not self.ui.confirm(
                "%s is attuned to its %s. Attune to the %s instead? (The %s would work as a plain %s.)" % (
                    m.name, IT.name(old), IT.name(iid), IT.name(old), IT.plain_name(old).lower())):
            self.ui.log("{gray}The %s works as a plain %s until %s attunes to it.{/}" % (
                IT.name(iid), IT.plain_name(iid).lower(), m.name))
            return False
        m.attuned = iid
        m.hp = min(m.hp, m.max_hp)
        self.ui.log("{magenta}%s attunes to the %s.{/}%s" % (
            m.label(), IT.name(iid), (" {gray}(Its %s now works as a plain %s.){/}" % (
                IT.name(old), IT.plain_name(old).lower())) if old else ""))
        return True

    def unequip(self, m, slot="gear"):
        iid = getattr(m, slot)
        if not iid:
            return False
        self.player.add_item(iid)
        self.ui.log("You take the %s from %s." % (IT.name(iid), m.label()))
        setattr(m, slot, "")
        if m.attuned == iid:
            m.attuned = ""
            m.attune_best()                     # (another piece it wears can take the bond)
        m.hp = min(m.hp, m.max_hp)
        return True

    def unequip_all(self, m):
        for slot, _ in m.worn():
            self.unequip(m, slot)

    def boss_down(self, boss, bound):
        p = self.player
        depth = self.floor_no
        if depth not in p.bosses:
            p.bosses.append(depth)
        QS.on_boss(self, depth)
        if self.run is not None:
            self.run["guardian_beaten"] = True
        self.floor.boss_alive = False
        prize = RNG.choice(IT.LOOT_GEAR)
        p.add_item(prize)
        attuned = ""
        if depth != MAX_FLOOR and depth not in p.waystones:     # (no need to walk over and touch it)
            p.waystones.append(depth)
            p.waystones.sort()
            attuned = ("\n\nThe waystone by the stairs wakes. {cyan}Attuned to floor %d:{/} from now on you can "
                       "start runs from floor %d." % (depth, depth + 1))
        deep = ""
        relic = FG.forge(rarity=FG.guardian_rarity(depth), owner=(boss.given or boss.sp["name"]) if boss is not None else "",
                         depth=depth)
        p.add_item(relic)
        attuned = ("\n\nIn its hoard: {%s}%s{/} (%s). %s" % (
            RARITY_COLOR.get(IT.get(relic)["rarity"], "cyan"), IT.name(relic), IT.get(relic)["rarity"],
            IT.get(relic)["desc"].removeprefix("Gear: "))) + attuned
        if DG.is_deep_guardian_floor(depth):         # a deep guardian: a bigger hoard, and the lineup moves on
            gold = 250 * ((depth - MAX_FLOOR) // DG.DEEP_EVERY + 1)
            p.run_gold += gold
            p.add_item("astral_vessel")
            p.flags["deep_rotate"] = True
            deep = ("\n\n{magenta}A deep guardian's hoard:{/} {yellow}%d gold{/} and an {cyan}Astral Vessel{/}. "
                    "When you next come home, the deep guardians change places." % gold)
        self.ui.dialog("Guardian Defeated", "{yellow}The guardian of floor %d has fallen!{/}\n"
                       "The seal on the stairs breaks.\n\nAmong its hoard you find a {cyan}%s{/}: %s%s%s" % (
                           depth, IT.name(prize), IT.get(prize)["desc"], deep, attuned))
        if deep:
            MS.check(self, "deep_challenge")
        if depth != MAX_FLOOR:
            from .. import crafting as CR
            CR.offer_boon(self, "The guardian is down")
        if depth == MAX_FLOOR:
            first = not p.flags.get("victory")
            p.flags["victory"] = True
            p.victories += 1
            self.ui.victory(first, SP.get(boss.sid)["name"])

    def on_bind(self, m, e=None):
        p = self.player
        was_elite = m.elite
        m.elite = False
        if len(m.techs) > 4:
            from ..monster import choose_techs
            m.techs = choose_techs(m)
            m.restore_uses()
        m.hp = min(m.hp, m.max_hp)
        for s in list(m.uses):
            m.uses[s] = min(m.uses[s], m.max_uses(s))
        if m.heart:
            m.hp = m.max_hp
        m.caught_floor = self.floor_no
        HR.on_bind(self, m)
        entry = p.dex(m.sid)
        first = not entry["bound"]
        entry["bound"] = True
        entry["seen"] = True
        if m.gleaming:
            entry["gbound"] = True
            p.stats["gleam_bound"] = p.stats.get("gleam_bound", 0) + 1
        p.stats["bound"] = p.stats.get("bound", 0) + 1
        if self.run:
            self.run["bound"] = self.run.get("bound", 0) + 1
        old_rank = p.rank()
        nick = "" if m.nick else self.ui.ask_text("Give %s a name? (Enter to skip)" % m.sp["name"], "")
        if nick:
            m.nick = nick[:16]
        where = p.add_monster(m)
        if where == "vault" and not self.offer_swap(m):
            self.ui.log("%s is sent to Ollo's Menagerie (your party is full)." % m.label())
        elif where != "vault":
            self.ui.log("%s joins your party!" % m.label())
        if first:
            self.ui.log("{cyan}New bestiary entry: %s!{/}" % m.sp["name"])
            for x in p.party:
                if x is not m and x.hp > 0 and x.personality == "curious":
                    self.bond_gain(x, 1)
                    self.inspire(x)
        if p.rank() > old_rank:
            self.ui.dialog("Binder Rank Up!", "Your Binder Rank rose to {yellow}%d (%s){/}!\n"
                           "Your binding DC is now higher." % (p.rank(), p.rank_title()))
        QS.on_bind(self, m)
        MS.check(self, "bind", mon=m)
        if was_elite and e is not None and e.kind == "boss":
            self.boss_down(m, bound=True)

    def offer_swap(self, m):
        """The party is full and m has just been bound (it went to the vault): offer to bring it into the
        party, sending a party member back to Ollo's Menagerie. True if they swapped."""
        p = self.player
        if m not in p.vault or not self.ui.confirm("Your party is full. Swap %s in for one of your party?"
                                                     % m.label()):
            return False
        mons = [m] + p.party                    # (the new one first: pick it to keep it in storage after all)
        i = self.ui.choose_monster("Send whom to Ollo's Menagerie? (%s is new)" % m.name, mons, compare=m)
        if i is None or mons[i] is m:
            return False
        out = mons[i]
        i = p.party.index(out)
        p.vault.remove(m)
        p.party[i] = m
        p.vault.append(out)
        self.ui.log("%s joins your party, and %s goes back to Ollo's Menagerie." % (m.label(), out.label()))
        return True

    def on_defeat(self, mon, battle):
        self.player.dex(mon.sid)["defeated"] = self.player.dex(mon.sid).get("defeated", 0) + 1
        self.player.stats["defeated"] = self.player.stats.get("defeated", 0) + 1
        if self.run:
            self.run["defeated"] = self.run.get("defeated", 0) + 1
        QS.on_defeat(self, mon)

    def after_xp(self, lines):
        pass
