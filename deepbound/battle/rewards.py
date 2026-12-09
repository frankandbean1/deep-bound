"""Fainting, XP, gold and rewards."""
from ..core import chance, roll, RARITY_GOLD, RARITY_COLOR, MAX_LEVEL
from .. import items as IT
from .. import forge as FG
from .. import techniques as TQ
from .. import abilities as AB
from .combatant import Combatant


class RewardsMixin:
    # ------------------------------------------------------------------ fainting / rewards
    def check_faints(self):
        guard = 0
        while not self.result and guard < 20:
            guard += 1
            for c in self.foes + self.allies:
                if not c.alive and not c.handled:
                    c.handled = True
                    from .. import modes as MD
                    if c.side == "ally" and MD.nuzlocke(self.player):
                        self.msg("{red}%s falls, and is dying!{/}" % c.name)
                    else:
                        self.msg("{red}%s faints!{/}" % c.name)
                    o = self.other(c)
                    AB.of(c.mon).on_faint(self, c, o)
                    if c.side == "foe":
                        self.foe_fainted(c)
                    else:
                        if o.alive:
                            o.mon.kills += 1
                        self.ally_fainted(c)
                    break
            else:
                return

    # chance each piece a beaten foe wore (weapon, shield, armour, trinket) is left for you, by rarity:
    # plain kit now and then, magic more often, and the great treasures almost always
    DROP_CHANCE = {None: 0.25, "Common": 0.25, "Uncommon": 0.35, "Rare": 0.5, "Very Rare": 0.9,
                   "Legendary": 0.95, "Artifact": 1.0}

    def foe_fainted(self, c=None):
        c = c or self.foe
        f = c.mon
        self.defeated.append(f)
        k = self.other(c)
        if self.double and c.last_hit_by is not None and c.last_hit_by.alive and \
                any(c.last_hit_by is a for a in self.allies):
            k = c.last_hit_by
        if k.alive:
            k.mon.kills += 1
        self.game.on_defeat(f, self)
        self.award_xp(f)
        if k.alive:
            AB.of(k.mon).on_foe_defeated(self, k)
        gold = RARITY_GOLD[f.rarity] * (2 + self.game.floor_no) // 2 + roll(1, 6)
        if f.sp.get("purse", 1.0) != 1.0:          # creatures that carry coin
            gold = int(gold * f.sp["purse"])
        if f.has("skittish"):
            gold += 40 * (1 + self.game.floor_no // 2)
        if self.kind == "wild" or self.kind == "boss":
            self.gold_won += gold
            self.msg("You find {yellow}%d gold{/} among the remains." % gold)
            for slot, iid in list(f.worn()):
                if not chance(self.DROP_CHANCE.get(IT.get(iid).get("rarity"), 0.25)):
                    continue
                setattr(f, slot, "")
                iid = FG.claim(iid, f.given or f.sp["name"])     # named for whoever carried it
                self.player.add_item(iid)
                self.msg("From %s you take {%s}%s{/}." % (
                    f.name, RARITY_COLOR.get(IT.get(iid).get("rarity", "Common"), "cyan"), IT.name(iid)))
            from .. import crafting as CR
            for iid, n in CR.drops(f, guardian=self.kind == "boss" and f is self.foe_list[0],
                                   mult=2.0 if self.game.field_active("essence_hunter") else 1.0):
                self.player.add_item(iid, n)
                self.msg("You gather {magenta}%s%s{/}." % (IT.name(iid), " x%d" % n if n > 1 else ""))
        if f.sid == "gelatinous_cube" and self.kind == "wild" and chance(0.5):     # things stuck inside it
            loot = FG.forge(rarity=FG.roll_rarity(self.game.floor_no, magic=True), depth=self.game.floor_no)
            self.player.add_item(loot)
            self.msg("Something was stuck inside the cube: {cyan}%s{/}." % IT.name(loot))
        if self.is_chief(f):
            self.scatter()
        nxt = self.reserve()
        if nxt:
            nf = nxt[0]
            self.pause()
            nc = Combatant(nf, "foe")
            self.foes[next(i for i, x in enumerate(self.foes) if x is c)] = nc
            if self.kind == "boss":
                self.msg("%s calls %s (Lv %d) to its side!" % (self.foe_list[0].label(), nf.label(), nf.level))
            elif self.band:
                self.msg("%s (Lv %d) steps up to fight beside its leader!" % (nf.full_label(), nf.level))
            else:
                self.msg("%s sends out %s (Lv %d)!" % (self.trainer["name"], nf.label(), nf.level))
            self.game.see(nf)
            self.enter(nc)
            return
        if any(x.alive for x in self.foes):
            return                      # a double battle goes on against the other foe
        if not any(m.hp > 0 for m in self.player.party):
            return                      # both sides fell at once (a self-destruct): your faint decides it
        if self.kind == "trainer":
            g = self.trainer.get("reward", 100)
            self.gold_won += g
            self.msg("{yellow}You defeated %s!{/} They hand over {yellow}%d gold{/}." % (self.trainer["name"], g))
            if self.trainer.get("quote_lose"):
                self.msg('%s: "%s"' % (self.trainer["name"], self.trainer["quote_lose"]))
        self.result = "win"

    def ally_fainted(self, c=None):
        p = self.player
        if not any(m.hp > 0 for m in p.party):
            self.msg("{red}Your whole party has fallen...{/}")
            self.pause()
            self.result = "lose"
            return
        if c is not None:
            self._ai = next(i for i, x in enumerate(self.allies) if x is c)
        if self.double and not any(m.hp > 0 and not self.on_field(m) for m in p.party):
            return                      # nobody left on the bench: fight on with one
        self.pause()
        idx = self.game.controller.choose_switch(self, forced=True)
        new = p.party[idx]
        self.ally = self.ally_combatant(new)
        self.participants.add(new.uid)
        self.msg("Go, %s!" % new.label())
        self.enter(self.ally)

    def award_xp(self, foe):
        base = foe.sp["xp"] * foe.level / 3.5
        if self.kind == "trainer":
            base *= 1.4
        if self.is_guardian(foe):
            base *= 2.0
        if foe.gleaming:
            base *= 1.5
        lines = []
        for m in self.player.party:
            if m.hp <= 0 or m.level >= MAX_LEVEL:
                continue
            share = 1.0 if m.uid in self.participants or self.player.has_perk("bench_xp") else 0.5
            diff = max(0.4, min(2.0, 1 + 0.15 * (foe.level - m.level)))
            amt = max(1, int(base * share * diff * m.xp_mult * (1 + self.player.perk("xp_pct") / 100.0)))
            ev = m.gain_xp(amt)
            lines.append((m, amt, ev))
        for m, amt, ev in lines:
            self.msg("%s gains {cyan}%d XP{/}." % (m.label(), amt))
            for e in ev:
                if e[0] == "level":
                    self.msg("{yellow}%s grew to level %d!{/}" % (m.label(), e[1]))
                elif e[0] == "learned":
                    self.msg("%s learned {cyan}%s{/}!" % (m.label(), TQ.get(e[1]).name))
        self.game.after_xp(lines)
