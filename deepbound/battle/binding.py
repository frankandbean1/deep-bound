"""Binding: vessels, seals and the binding DC."""
from ..core import d20, fmt_mod
from ..conditions import BIND_COND_BONUS
from .. import items as IT
from ..monster import stars
from .. import abilities as AB
from .common import _seals


class BindingMixin:
    # ------------------------------------------------------------------ binding
    def bind_dc(self, vessel_id):
        it = IT.get(vessel_id)
        f = self.foe
        parts = []
        dc = 8 + self.player.rank()
        parts.append(("base", 8))
        parts.append(("binder rank", self.player.rank()))
        vb = it.get("bonus", 0) + it.get("vs", {}).get(f.mon.ctype, 0) - (it.get("bonus", 0) if it.get("vs", {}).get(f.mon.ctype) else 0)
        if it.get("quick") and self.round <= 1:
            vb += it["quick"]
        if it.get("helpless") and any(f.has(c) for c in ("asleep", "paralyzed", "stunned", "petrified", "dazed")):
            vb += it["helpless"]
        if vb:
            parts.append((it["name"], vb))
        dc += vb
        wounds = int(10 * (1 - f.mon.hp / max(1, f.mon.max_hp)))
        if wounds:
            parts.append(("wounds", wounds))
        dc += wounds
        cb = max([BIND_COND_BONUS.get(c, 0) for c in f.st] + [0])
        if cb:
            parts.append(("conditions", cb))
        dc += cb
        pk = self.player.perk("bind_dc") + self.player.bind_dc_vs(f.mon.ctype)
        if f.mon.hp * 4 < f.mon.max_hp:
            pk += self.player.perk("bind_dc_low")
        if pk:
            parts.append(("your path and talents", pk))
            dc += pk
        if self.glyph:
            parts.append(("Binding Glyph", self.glyph))
            dc += self.glyph
        if self.bait:
            parts.append(("bait", self.bait))
            dc += self.bait
        lead = self.ally.mon
        aura = AB.of(lead).bind_dc
        if aura and self.ally.alive:
            parts.append(("%s's Binding Aura" % lead.name, aura))
            dc += aura
        cha = max(0, lead.mod("CHA"))
        if cha and self.ally.alive:
            parts.append(("%s's presence (CHA)" % lead.name, cha))
            dc += cha
        if self.diff_dc:
            parts.append(("difficulty", self.diff_dc))
            dc += self.diff_dc
        return dc, parts

    def bind_odds(self, vessel_id):
        """Exact chance that one throw binds, following attempt_bind's rules: the monster rolls
        until two failed or two passed seals; natural 1 binds, natural 20 escapes (unless your
        lead has Jinx), and each Legendary Resistance it has left cancels one failed seal."""
        if self.sovereign_blocks() or self.vessel_too_weak(vessel_id):
            return 0.0
        dc, _ = self.bind_dc(vessel_id)
        will = self.foe.mon.will
        hold = self.player.has_perk("seal_no_shatter")      # a natural 20 is an ordinary roll
        jinx = self.ally.alive and AB.of(self.ally.mon).jinx and not hold
        top = 21 if hold else 20
        # outcomes of a single d20 (natural 2-19, or 2-20 with Unbreakable Seal, compared to the DC)
        mid_pass = sum(1 for r in range(2, top) if r + will >= dc) / 20.0
        mid_fail = sum(1 for r in range(2, top) if r + will < dc) / 20.0
        p_one = 0.05     # a natural 20 escapes, so it adds nothing to the bind chance
        if jinx:   # a natural 20 is rerolled once
            p_one += 0.05 * 0.05
            mid_pass += 0.05 * mid_pass
            mid_fail += 0.05 * mid_fail
        memo = {}

        def p_bind(fails, succ, lr):
            if fails >= 2:
                return 1.0
            if succ >= 2:
                return 0.0
            key = (fails, succ, lr)
            if key not in memo:
                v = p_one
                v += mid_pass * p_bind(fails, succ + 1, lr)
                v += mid_fail * (p_bind(fails, succ, lr - 1) if lr > 0 else p_bind(fails + 1, succ, lr))
                memo[key] = v
            return memo[key]
        return p_bind(0, 0, max(0, self.foe.legres))

    def vessel_too_weak(self, vessel_id, mon=None):
        """True if the vessel can't hold a creature of this much Potential."""
        p = (mon or self.foe.mon).potential
        return p is not None and p > IT.vessel_holds(vessel_id)

    def sovereign_blocks(self):
        fm = self.foe.mon
        return AB.of(fm).blocks_bind(fm)

    def no_bind_reason(self):
        if self.kind == "trainer":
            return "You can't bind another binder's monster!"
        if self.oathbound:
            return "You swore off vessels for this run (Oathbound)."
        return None

    def attempt_bind(self, vessel_id):
        why = self.no_bind_reason()
        if why:
            self.msg("{red}%s{/}" % why)
            return
        p = self.player
        if self.sovereign_blocks():
            self.msg("You raise a vessel, but %s's sovereign will hurls it back into your hands!" % self.foe.name)
            self.msg("{gray}(Sovereign: it can't be bound above half HP. The vessel isn't used up.){/}")
            return
        if self.vessel_too_weak(vessel_id):
            self.msg("The %s trembles in your hand. It is far too weak to hold a creature as mighty as %s!"
                     % (IT.name(vessel_id), self.foe.name))
            self.msg("{gray}(It holds up to %s Potential; %s has %s. The vessel isn't used up.){/}" % (
                stars(IT.vessel_holds(vessel_id)), self.foe.name, stars(self.foe.mon.potential)))
            return
        if not p.take_item(vessel_id):
            return
        self.last_vessel = vessel_id
        it = IT.get(vessel_id)
        f = self.foe
        dc, parts = self.bind_dc(vessel_id)
        self.msg("You hurl a {cyan}%s{/} and chalk the binding circle! {yellow}Binding DC %d{/}" % (it["name"], dc))
        self.msg("{gray}(" + ", ".join("%s %s" % (n, fmt_mod(v)) for n, v in parts) + "){/}")
        self.pause()
        fails = succ = 0
        will = f.mon.will
        jinx = self.ally.alive and AB.of(self.ally.mon).jinx
        hold = self.player.has_perk("seal_no_shatter")
        while fails < 2 and succ < 2:
            r = d20()[0]
            if r == 20 and hold:
                self.msg("  Seal: %s rolls a natural 20... {cyan}but your seal holds!{/}" % f.name)
            elif r == 20 and jinx:
                self.msg("  Seal: %s rolls a natural 20... {magenta}%s's jinx spoils it!{/}" % (f.name, self.ally.name))
                r = d20()[0]
            tot = r + will
            if r == 1:
                self.msg("  Seal: %s rolls a {green}natural 1{/}! The seal slams shut!" % f.name)
                fails = 2
                break
            if r == 20 and not hold:
                self.msg("  Seal: %s rolls a {red}natural 20{/} and shatters the vessel!" % f.name)
                succ = 2
                break
            if tot >= dc:
                succ += 1
                self.msg("  Seal: %s resists... (%d %s = %d vs DC %d)  %s" % (
                    f.name, r, fmt_mod(will), tot, dc, _seals(fails, succ)))
            else:
                if f.legres > 0:
                    f.legres -= 1
                    self.msg("  Seal: (%d %s = %d) ...but %s {magenta}refuses with Legendary Resistance!{/} (%d left)" % (
                        r, fmt_mod(will), tot, f.name, f.legres))
                else:
                    fails += 1
                    self.msg("  Seal: %s weakens! (%d %s = %d vs DC %d)  %s" % (
                        f.name, r, fmt_mod(will), tot, dc, _seals(fails, succ)))
            self.pause()
        if fails >= 2:
            self.msg("{green}Bound!{/} %s is sealed into the vessel!" % f.name)
            if it.get("heart"):
                f.mon.heart = True
                f.mon.bond = max(f.mon.bond, 15)
                self.msg("The Heart Vessel glows warmly. %s will grow faster with you, and already trusts you a little." % f.name)
            self.bound = f.mon
            self.bound_all.append(f.mon)
            if self.double:
                f.gone = f.handled = True
                if self.is_guardian(f.mon):
                    self.scatter()
                if not self.field_cleared():
                    self.msg("{gray}(The vessel is safe in your pack. The fight goes on!){/}")
                    self.focus_alive_foe()
            else:
                self.result = "bound"
            self.pause()
        else:
            self.msg("{red}%s breaks free!{/}" % f.name)
            if self.ally.alive and AB.of(self.ally.mon).salvages:
                p.add_item(vessel_id)
                self.msg("%s gums the pieces back together. {cyan}You recover the %s.{/}" % (self.ally.name, it["name"]))
