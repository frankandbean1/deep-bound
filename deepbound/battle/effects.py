"""Saving throws, conditions and damage."""
from ..core import roll, PHYSICAL, fmt_mod
from ..conditions import CONDITIONS, WAKE_ON_DAMAGE, FAILS_STR_DEX, cond_label, cond_color
from .. import abilities as AB
from .common import HARD_CONDS, dmg_word


class EffectsMixin:
    # ------------------------------------------------------------------ saves, conditions, damage
    def saving_throw(self, target, abil, dc, cond=None, tech=None, quiet=False, dmg=0):
        tm = target.mon
        name = target.name
        if abil in ("STR", "DEX") and any(target.has(c) for c in FAILS_STR_DEX):
            if not quiet:
                self.msg("  %s automatically fails the %s save!" % (name, abil))
            return False
        adv = AB.of(tm).save_adv(self, target, abil, cond)
        if abil == "DEX" and target.has("hasted"):
            adv += 1
        if abil == "DEX" and target.has("restrained"):
            adv -= 1
        if tech is not None and "construct_disadv" in tech.flags and tm.ctype in ("Construct", "Elemental"):
            adv -= 1
        adv = max(-1, min(1, adv))
        r, rolls = self.roll_d20(tm, adv)
        bonus = tm.save_bonus(abil) + target.boost.get("saves", 0)
        if target.has("blessed"):
            bonus += roll(1, 4)
        if target.has("baned"):
            bonus -= roll(1, 4)
        if cond == "frightened" and tm.trait_flag("cowardly"):
            bonus -= 2
        total = r + bonus
        ok = total >= dc
        if not ok and self.spend_inspiration(target):
            r, again = self.roll_d20(tm, adv)
            rolls = rolls + again
            if not quiet:
                self.msg("  {yellow}%s draws on its inspiration and tries again!{/}" % name)
            total = r + bonus
            ok = total >= dc
        if not ok and target.legres > 0:
            big = (cond in HARD_CONDS) or (dmg and dmg >= tm.hp * 0.3)
            if big:
                target.legres -= 1
                if not quiet:
                    self.msg("  %s {gray}[%s save %d vs DC %d]{/} fails... {magenta}but uses Legendary Resistance!{/} (%d left)" % (
                        name, abil, total, dc, target.legres))
                return True
        if not quiet:
            advtxt = " adv" if adv > 0 else (" dis" if adv < 0 else "")
            self.msg("  %s {gray}[%s save%s: %s %s = %d vs DC %d]{/} %s" % (
                name, abil, advtxt, "/".join(map(str, rolls)), fmt_mod(bonus), total, dc,
                "{green}Success!{/}" if ok else "{red}Failed!{/}"))
        return ok

    def apply_cond(self, target, cond, dur, dc, save, val=None, quiet=False):
        if not target.alive:
            return False
        if cond in target.mon.cond_immunes and CONDITIONS[cond]["bad"]:
            self.msg("  %s is immune to being %s!" % (target.name, cond_label(cond).lower()))
            return False
        fresh = cond not in target.st
        cur = target.st.get(cond, {})
        target.st[cond] = dict(t=max(dur, cur.get("t", 0)), dc=dc, save=save, val=val)
        if not quiet:
            if CONDITIONS[cond]["bad"]:
                self.msg("  %s is {%s}%s{/}!" % (target.name, cond_color(cond), cond_label(cond).lower()) if fresh
                         else "  %s remains %s." % (target.name, cond_label(cond).lower()))
            else:
                self.msg("  %s is {%s}%s{/}." % (target.name, cond_color(cond), cond_label(cond)))
        return True

    def heal(self, c, amt, verb="heals"):
        if c.has("withered"):
            self.msg("  %s is withered and can't heal!" % c.name)
            return 0
        m = c.mon
        before = m.hp
        m.hp = min(m.max_hp, m.hp + max(0, amt))
        got = m.hp - before
        if got:
            self.msg("  %s %s {green}%d HP{/}." % (c.name, verb, got))
        return got

    def deal_damage(self, src, tgt, amount, dtype, melee=False, quiet=False, quiet_crit=False, attack=False):
        if amount <= 0 or not tgt.alive:
            return 0
        if self.round >= self.FRENZY_ROUND and not self.linking:
            amount = int(round(amount * self.frenzy_mult()))
        if self.spread != 1.0 and not self.linking:
            amount = max(1, int(round(amount * self.spread)))
        if src is not None:
            tgt.last_hit_by = src
            self.struck.add((id(src), id(tgt)))
        m = tgt.mon
        hook = AB.of(m)
        if dtype in m.immunes:
            if not quiet:
                self.msg("  %s is {gray}immune{/} to %s!" % (tgt.name, dmg_word(dtype)))
            return 0
        resisted = (dtype in m.resists or (tgt.has("raging") and dtype in PHYSICAL) or tgt.has("petrified")
                    or (tgt.has("elemward") and tgt.st["elemward"].get("val") == dtype)
                    or hook.resists(self, tgt, dtype, attack))
        vuln = dtype in m.vulns
        note = ""
        if resisted and not vuln:
            amount //= 2
            note = " {gray}(resisted){/}"
        elif vuln and not resisted:
            amount *= 2
            note = " {yellow}(vulnerable!){/}"
        amount = hook.reduce_damage(self, tgt, amount, dtype)
        if src is not None:
            mult, why = AB.of(src.mon).damage_mult(self, src, tgt)
            amount *= mult
            note += why
        if self.dmg_taken != 1.0 and tgt.side == "ally" and amount > 0:
            amount = max(1, int(round(amount * self.dmg_taken)))
        absorbed = 0
        if tgt.temp_hp and amount:
            absorbed = min(tgt.temp_hp, amount)
            tgt.temp_hp -= absorbed
            amount -= absorbed
        m.hp -= amount
        tgt.last_dtype = dtype
        hook.after_damage(self, tgt, amount, dtype, quiet)
        if dtype in ("fire", "acid"):
            tgt.took_fire_acid = True
        if not quiet:
            ab = " {cyan}(%d absorbed){/}" % absorbed if absorbed else ""
            self.msg("  %s takes {red}%d{/} %s damage%s%s." % (tgt.name, amount, dmg_word(dtype), note, ab))
        if amount > 0:
            for s in WAKE_ON_DAMAGE:
                if tgt.has(s):
                    tgt.st.pop(s, None)
                    self.msg("  %s snaps out of it!" % tgt.name)
        if m.hp <= 0:
            m.hp = 0
            hook.survive(self, tgt, amount, dtype)
        if m.hp <= 0 and tgt.side == "ally" and not self.last_stand_used and self.player.has_perk("last_stand"):
            self.last_stand_used = True
            m.hp = 1
            self.msg("  {green}%s holds on through sheer loyalty! (Last Stand: 1 HP){/}" % tgt.name)
        if m.hp > 0:
            hook.wounded(self, tgt)
        opp = self.other(tgt)
        if (amount > 0 and not self.linking and opp.alive and opp.has("linked")
                and opp.st["linked"].get("val") == tgt.side):
            self.linking = True
            self.msg("  {magenta}The pins twist - %s shares the pain!{/}" % opp.name)
            self.deal_damage(tgt, opp, amount, "necrotic")
            self.linking = False
        if m.hp <= 0 and src is not None and src.alive:
            AB.of(src.mon).on_kill(self, src, tgt)
        self.conc_check(tgt, amount)
        return amount
