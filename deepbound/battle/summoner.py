"""Summoner actions: items, switching, running, path powers."""
from ..core import d20, roll, roll_dice
from ..conditions import INCAP
from .. import items as IT
from .. import abilities as AB


class SummonerMixin:
    # ------------------------------------------------------------------ summoner actions
    def summoner_action(self, act):
        kind = act[0]
        p = self.player
        fi = {"bind": 2, "power": 1, "item": 3}.get(kind)
        if self.double and fi is not None and len(act) > fi and act[fi] is not None:
            self._fi = act[fi]
        if kind == "bind":
            self.attempt_bind(act[1])
        elif kind == "switch":
            new = p.party[act[1]]
            self.msg("Come back, %s! Go, %s!" % (self.ally.name, new.label()))
            self.ally = self.ally_combatant(new)
            self.participants.add(new.uid)
            self.enter(self.ally)
        elif kind == "item":
            self.use_item(act[1], act[2] if len(act) > 2 else None)
        elif kind == "flee":
            self.attempt_flee()
        elif kind == "power":
            self.use_power()

    def use_power(self):
        """The summoner's path power: once per battle (more with Second Wind)."""
        pw = self.player.power()
        if not pw or self.power_left <= 0:
            self.msg("{gray}You have nothing left to give this fight.{/}")
            return
        self.power_left -= 1
        pid, name, _ = pw
        p = self.player
        f, a = self.foe, self.ally
        boost = p.perk("power_boost")       # path talents that sharpen the power
        dc = 10 + p.rank() + 2 * boost
        self.msg("{yellow}%s uses %s!{/}" % (p.name, name))
        if pid == "binding_glyph":
            if self.kind != "trainer":
                self.glyph = 2 + boost
            if not self.saving_throw(f, "WIS", dc, cond="restrained"):
                self.apply_cond(f, "restrained", 2, dc, "WIS")
            if self.kind != "trainer":
                self.msg("  {cyan}The glyph glows beneath %s. (+%d binding DC this battle){/}" % (f.name, self.glyph))
        elif pid == "rallying_call":
            for c in ([x for x in self.allies if x.alive] if boost else [a]):
                if c.alive:
                    for k in ("frightened", "charmed", "asleep", "dazed"):
                        if c.st.pop(k, None) is not None:
                            self.msg("  %s is no longer %s." % (c.name, k))
                    self.heal(c, max(1, c.mon.max_hp * (25 + 10 * boost) // 100), "takes heart and regains")
        elif pid == "arcane_bolt":
            n = max(1, p.rank() // 2) + 1 + boost
            self.deal_damage(None, f, roll(n, 8), "force")
            self.check_faints()
        elif pid == "flash_powder":
            if not self.saving_throw(f, "CON", dc, cond="blinded"):
                self.apply_cond(f, "blinded", 2, dc, "CON")

    def attempt_flee(self):
        if self.kind != "wild":
            self.msg("{red}There's no escape from this fight!{/}")
            return
        if AB.of(self.ally.mon).flees_freely:
            self.msg("%s darts away, and you follow!" % self.ally.name)
            self.result = "fled"
            return
        if self.player.has_perk("sure_flee"):
            self.msg("You know every back passage down here. You slip away!")
            self.result = "fled"
            return
        self.flee_tries += 1
        a = d20()[0] + self.ally.mon.mod("DEX") + 2 * self.flee_tries
        b = d20()[0] + self.foe.mon.mod("DEX")
        if any(self.foe.has(c) for c in INCAP | {"restrained"}):
            b = -99
        if a >= b:
            self.msg("You got away safely! (DEX contest %d vs %d)" % (a, b))
            self.result = "fled"
        else:
            self.msg("{red}Couldn't escape!{/} (DEX contest %d vs %d)" % (a, b))

    def use_item(self, iid, target_idx):
        p = self.player
        it = IT.get(iid)
        if not p.take_item(iid):
            return
        f = self.foe
        if it["kind"] in ("heal", "revive", "cure", "restore"):
            m = p.party[target_idx] if target_idx is not None else self.ally.mon
            c = next((x for x in self.allies if x.mon is m), None)
            self.msg("You use a %s on %s." % (it["name"], m.label()))
            self.game.apply_item(m, iid, combatant=c, log=self.msg)
            if c is not None and c.alive:
                c.handled = False       # revived where it fell (double battles)
        elif iid == "honey_bait":
            if self.kind == "trainer":
                self.msg("The rival binder's monster ignores your bait.")
                return
            step = 4 if f.mon.trait_flag("gluttonous") else 2
            self.bait = min(6 if step == 2 else 8, self.bait + step)
            self.msg("You toss Honeyed Bait. %s eagerly gobbles it up! (bait +%d)" % (f.name, self.bait))
        elif iid in ("binding_net", "sleep_dust"):
            dc = 13 + self.game.floor_no // 4
            self.msg("You throw %s at %s!" % (it["name"], f.name))
            if not self.saving_throw(f, it["save"], dc, cond=it["cond"]):
                self.apply_cond(f, it["cond"], it["dur"], dc, it["save"])
        elif iid == "alchemist_fire":
            self.msg("You hurl Alchemist's Fire!")
            dmg = roll_dice(it["dmg"], 1 + self.game.floor_no // 6)
            self.deal_damage(None, f, dmg, "fire")
            if f.alive:
                self.apply_cond(f, "burning", 3, 12, "CON")
            self.check_faints()
        elif it["kind"] == "scroll":
            dc = 14 + self.game.floor_no // 4
            self.msg("You read the %s aloud!" % it["name"])
            for t in ([x for x in self.foes if x.alive] if it.get("dmg") else [f]):
                ok = self.saving_throw(t, it["save"], dc, cond=it.get("cond"))
                if it.get("dmg"):
                    dmg = roll_dice(it["dmg"])
                    self.deal_damage(None, t, dmg // 2 if ok else dmg, it["dtype"])
                elif not ok:
                    self.apply_cond(t, it["cond"], it["dur"], dc, it["save"])
            self.check_faints()
        elif iid == "smoke_bomb":
            if self.kind != "wild":
                self.msg("The smoke clears. Your foe hasn't budged.")
            else:
                self.msg("You vanish in a cloud of smoke!")
                self.result = "fled"
