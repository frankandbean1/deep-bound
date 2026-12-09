"""Techniques: attacks, saves, heals, buffs and every special flag."""
from ..core import RNG, d20, roll, roll_dice, chance, fmt_mod
from ..conditions import (CONDITIONS, INCAP, ADV_AGAINST, MELEE_CRIT_AGAINST, DISADV_ON_ATTACK, START_OF_TURN_EXPIRE, cond_label)
from .. import techniques as TQ
from .. import abilities as AB
from .common import dmg_word
from .targeting import AREA_SPREAD, targets_foe, targets_ally, is_area

MENTAL = ("INT", "WIS", "CHA")


class TechniquesMixin:
    # ------------------------------------------------------------------ techniques
    def dc_for(self, m, tech):
        c = self.combatant_of(m) if self.double else None
        focus = m.focus if m.tech_stat(tech) in MENTAL else 0
        return 8 + m.prof + m.tmod(tech) + focus + (2 if c is not None and c.has("helped") else 0) + \
            (1 if m.tech_xp.get(tech.id, 0) >= 60 else 0)                       # (mastered)

    def use_tech(self, user, target, tech):
        m = user.mon
        if "mimic" in tech.flags:
            self.consume(m, tech)
            copy = target.last_tech
            if not copy or copy in ("mimic", "struggle"):
                self.msg("%s tries to mimic %s, but there's nothing to copy!" % (user.name, target.name))
                return
            self.msg("%s mimics %s's {cyan}%s{/}!" % (user.name, target.name, TQ.get(copy).name))
            tech = TQ.get(copy)
        else:
            self.consume(m, tech)
            if self.double and targets_foe(tech) and not is_area(tech) and target.side != user.side:
                self.msg("%s uses {cyan}%s{/} on %s!" % (user.name, tech.name, target.name))
            elif self.double and targets_ally(tech) and self.is_partner(user, target):
                self.msg("%s uses {cyan}%s{/} on %s!" % (user.name, tech.name, target.name))
            else:
                self.msg("%s uses {cyan}%s{/}!" % (user.name, tech.name))
        user.last_tech = tech.id
        if user.side == "ally" and m in self.player.party:
            from .. import crafting as CR
            grew = CR.used(m, tech.id)
            if grew:
                self.msg("  {yellow}%s's %s is now %s!{/} {gray}(%s){/}" % (
                    user.name, tech.name, grew, CR.rank_effect(tech.id, CR.tech_rank(m, tech.id))))
        tech = m.armed(tech)            # a weapon technique swings the weapon it holds
        if target.side != user.side and targets_foe(tech) and not is_area(tech):
            g = self.guards.get(id(target))
            if g is not None and g.has("guarding") and self.is_partner(target, g) and \
                    not any(g.has(c) for c in INCAP):
                self.msg("  %s steps in front of %s!" % (g.name, target.name))
                target = g
        if target is not user and target.side != user.side and target.alive and \
                AB.of(target.mon).reflects(self, target, user, tech):
            target = user
        helped = user.has("helped") and tech.kind in ("attack", "save")
        before = self.conc_snapshot(tech)
        self.resolve_tech(user, target, tech)
        self.conc_start(user, tech, before)
        if helped:
            user.st.pop("helped", None)

    def recipient(self, user, target):
        """Who a heal lands on: the user's partner if it was aimed there, otherwise the user."""
        return target if self.is_partner(user, target) else user

    def resolve_tech(self, user, target, tech):
        m = user.mon
        k = tech.kind
        if k == "attack":
            self.do_attack(user, target, tech)
        elif k == "auto":
            self.do_auto(user, target, tech)
        elif k == "save":
            sweep = [e for e in self.enemies(user) if e.alive] if (self.double and is_area(tech)
                                                                     and target.side != user.side) else []
            if len(sweep) > 1:
                self.msg("  {gray}It sweeps over both foes!{/}")
                self.spread = AREA_SPREAD
                for e in sweep:
                    if e.alive:
                        self.do_save_tech(user, e, tech)
                self.spread = 1.0
            else:
                self.do_save_tech(user, target, tech)
        elif k == "heal":
            amt = roll_dice(tech.dice, m.tier) + m.tmod(tech)
            self.heal(self.recipient(user, target), amt, "is healed")
        elif k == "temphp":
            amt = roll_dice(tech.dice, m.tier) + m.tmod(tech)
            who = self.recipient(user, target)
            who.temp_hp = max(who.temp_hp, amt)
            self.msg("%s gains {cyan}%d temporary HP{/}." % (who.name, amt))
        elif k == "buff":
            val = None
            if tech.cond == "elemward":
                val = user.last_dtype or "fire"
                self.msg("%s wards itself against %s." % (user.name, dmg_word(val)))
            dur = 99 if tech.cond in START_OF_TURN_EXPIRE else tech.dur
            self.apply_cond(user, tech.cond, dur, None, None, val=val, quiet=tech.cond == "elemward")
        elif k == "curse":
            self.apply_cond(target, tech.cond, tech.dur, None, None, val=user.side)
        elif k == "special":
            self.do_special(user, target, tech)
        if "explode" in tech.flags and user.alive:
            self.msg("%s is consumed by the blast!" % user.name)
            user.mon.hp = 0

    def consume(self, m, tech):
        if tech.uses or tech.recharge:
            m.uses[tech.id] = max(0, m.uses.get(tech.id, 0) - 1)

    def attack_adv(self, user, target, tech):
        adv = dis = False
        um = user.mon
        if "reckless" in tech.flags:
            adv = True
        if any(target.has(c) for c in ADV_AGAINST):
            adv = True
        if target.has("prone"):
            if tech.melee:
                adv = True
            else:
                dis = True
        if target.has("reckless"):
            adv = True
        if any(user.has(c) for c in DISADV_ON_ATTACK):
            dis = True
        uh, th = AB.of(um), AB.of(target.mon)
        sees_all = uh.sees_all
        ignores_blur = sees_all or uh.ignores_blur
        if target.has("dodging") and not sees_all:
            dis = True
        if target.has("blurred") and not ignores_blur:
            dis = True
        if th.defend_adv(self, target, user, tech, ignores_blur) < 0:
            dis = True
        if "adv_vs_armor" in tech.flags and target.ac() >= 16:
            adv = True
        if uh.attack_adv(self, user, target, tech) > 0:
            adv = True
        if user.ambush and self.round == 1:
            adv = True
        if user.has("helped"):
            adv = True
        return (1 if adv else 0) - (1 if dis else 0)

    def attack_bonus(self, user, tech):
        m = user.mon
        b = m.prof + m.tmod(tech) + m.hit_bonus + user.hoard + user.boost.get("hit", 0) + tech.bonus + \
            (1 if m.tech_xp.get(tech.id, 0) >= 60 else 0)                       # (mastered)
        if m.tech_stat(tech) in MENTAL:
            b += m.focus
        return b + AB.of(m).attack_bonus(self, user, tech)

    def _side_party(self, c):
        if c.side == "ally":
            return self.player.party
        return [x for x in self.foe_list if x is not c.mon] if self.kind == "trainer" else []

    def roll_d20(self, m, adv):
        r, rolls = d20(adv)
        if r == 1 and m.has("lucky"):
            r2 = d20()[0]
            rolls.append(r2)
            r = r2
        if r == 20:
            c = self.combatant_of(m)
            opp = self.other(c) if c is not None else None
            if opp is not None and opp.alive and AB.of(opp.mon).jinx:
                r = d20()[0]
                rolls.append(r)
        return r, rolls

    def spend_inspiration(self, c):
        """Heroic Inspiration: one of yours that holds it spends it now on a reroll. True if it did."""
        m = c.mon
        if c.side != "ally" or not getattr(m, "inspired", False) or m not in self.player.party:
            return False
        m.inspired = False
        return True

    def do_attack(self, user, target, tech):
        m = user.mon
        tm = target.mon
        dtype = tech.dtype
        dice = tech.dice
        if "chromatic" in tech.flags:
            dtype = self.best_dtype(target, ["acid", "cold", "fire", "lightning", "poison", "thunder"])
        if "dream_eat" in tech.flags and (target.has("asleep") or target.has("dazed")):
            dice = "4d8"
            self.msg("  %s feeds on %s's dreams!" % (user.name, target.name))
        for i in range(tech.hits):
            if not target.alive or not user.alive:
                break
            adv = self.attack_adv(user, target, tech)
            r, rolls = self.roll_d20(m, adv)
            bonus = self.attack_bonus(user, tech)
            extra_txt = ""
            if user.has("blessed"):
                b = roll(1, 4)
                bonus += b
                extra_txt += " +%d bless" % b
            if user.has("baned"):
                b = roll(1, 4)
                bonus -= b
                extra_txt += " -%d bane" % b
            bonus -= AB.of(tm).defend_penalty(self, target, tech)
            total = r + bonus
            crit_min = AB.of(m).crit_min(self, user, target, m.crit_min)
            if user.side == "ally":
                crit_min -= self.player.perk("crit_range")
            crit = r >= crit_min
            ac = target.ac()
            hit = r != 1 and (crit or total >= ac)
            sure = "autohit_if_blur" in tech.flags and user.has("blurred")
            if not hit and not sure and self.spend_inspiration(user):
                r, again = self.roll_d20(m, adv)
                rolls = rolls + again
                self.msg("  {yellow}%s draws on its inspiration and tries again!{/}" % user.name)
                total = r + bonus
                crit = r >= crit_min
                hit = r != 1 and (crit or total >= ac)
            if hit and not crit:
                ac += self.react(target, tech, total, ac)
                hit = total >= ac
            hit = hit or sure
            target.st.pop("marked", None)
            user.st.pop("distracted", None)
            advtxt = " (adv)" if adv > 0 else (" (dis)" if adv < 0 else "")
            rolltxt = "{gray}[d20%s %s %s%s = %d vs AC %d]{/}" % (
                advtxt, "/".join(str(x) for x in rolls), fmt_mod(self.attack_bonus(user, tech)), extra_txt, total, ac)
            if not hit:
                self.msg("  %s Miss!%s" % (rolltxt, " {gray}(natural 1){/}" if r == 1 else ""))
                if tech.mastery == "graze" and r != 1 and m.tmod(tech) > 0:
                    self.msg("  {gray}(Graze){/} The blow still catches %s." % target.name)
                    self.deal_damage(user, target, m.tmod(tech), dtype, melee=tech.melee, attack=True)
                continue
            if tech.melee and any(target.has(c) for c in MELEE_CRIT_AGAINST):
                crit = True
            parts = self.damage_parts(user, target, tech, dice, dtype, crit)
            head = "{yellow}CRITICAL HIT!{/}" if crit else "Hit!"
            if sure and (r == 1 or total < ac):
                head += " {cyan}(it blinks in from nowhere){/}"
            self.msg("  %s %s" % (rolltxt, head))
            dealt = 0
            for amt, dt in parts:
                dealt += self.deal_damage(user, target, amt, dt, melee=tech.melee, attack=True)
                if not target.alive:
                    break
            if tech.mastery and dealt:
                self.weapon_mastery(user, target, tech, dice, dtype, crit)
            if "devour" in tech.flags and not target.alive and user.alive:
                self.heal(user, m.max_hp // 2, "devours its prey and heals")
            target.blink_broken = True
            if dealt and ("drain" in tech.flags or (tech.melee and m.has("vampiric"))):
                h = dealt // 2 if "drain" in tech.flags else dealt // 4
                if h:
                    self.heal(user, h, "drains life and heals")
            if "corrode" in tech.flags or (AB.of(m).corrodes_constructs and target.ac_pen < 4 and tm.ctype == "Construct"):
                if target.ac_pen < 4:
                    target.ac_pen += 1
                    self.msg("  %s's armor corrodes! (AC -%d)" % (target.name, target.ac_pen))
            if "pilfer" in tech.flags and user.side == "ally":
                g = roll(2, 6) * (1 + self.game.floor_no // 3)
                self.gold_won += g
                self.msg("  %s swipes {yellow}%d gold{/}!" % (user.name, g))
            if "reckless" in tech.flags:
                user.st["reckless"] = dict(t=99)
            if target.alive and tech.cond and chance(tech.chance):
                if tech.save:
                    dc = self.dc_for(m, tech)
                    if not self.saving_throw(target, tech.save, dc, cond=tech.cond, tech=tech):
                        self.apply_cond(target, tech.cond, tech.dur, dc, tech.save)
                else:
                    dc = 8 + m.prof + m.mod("STR") if tech.cond == "restrained" else (10 + m.prof if tech.cond in ("burning", "poisoned") else None)
                    sv = "STR" if tech.cond == "restrained" else ("CON" if dc else None)
                    self.apply_cond(target, tech.cond, tech.dur, dc, sv)
            if tech.melee and user.alive:
                self.retaliate(user, target)
        if "reckless" in tech.flags and user.alive:
            user.st["reckless"] = dict(t=99)

    def damage_parts(self, user, target, tech, dice, dtype, crit):
        m = user.mon
        tier = m.tier
        base = roll_dice(dice, tier, crit) + m.tmod(tech) + m.trait_sum("dmg") + tech.bonus + \
            (1 if not tech.uses and m.tech_xp.get(tech.id, 0) >= 20 else 0)     # (a practised at-will move)
        if tech.stat == "STR":
            base += AB.of(m).strength_damage(self, user, dice, crit)
            if user.has("raging"):
                base += 2 * tier
            if user.has("enlarged"):
                base += roll(tier, 4)
            if user.has("weakened"):
                base -= roll(tier, 4)
        parts = [(max(1, base), dtype)]
        if tech.mastery == "nick":                # a quick extra cut with a light blade
            parts.append((roll_dice(dice, 1, crit), dtype))
        if tech.extra:
            parts.append((roll_dice(tech.extra[0], tier, crit), tech.extra[1]))
        if "undead_bane" in tech.flags and target.mon.ctype in ("Undead", "Fiend"):
            parts.append((roll(tier * (2 if crit else 1), 8), "radiant"))
        if target.has("hunted") and target.st["hunted"].get("val") == user.side:
            parts.append((roll(tier * (2 if crit else 1), 6), dtype))
        parts += AB.of(m).extra_damage(self, user, target, tier, crit, dtype)
        for rd in m.riders():
            parts.append((roll(2 if crit else 1, 4), rd))
        return parts

    def weapon_mastery(self, user, target, tech, dice, dtype, crit):
        """What a weapon's mastery does when it hits (nick and graze are handled with the damage)."""
        ms = tech.mastery
        if ms == "cleave" and self.double:
            other = next((e for e in self.enemies(user) if e.alive and e is not target), None)
            if other is not None:
                self.msg("  {gray}(Cleave){/} The swing carries on into %s!" % other.name)
                self.deal_damage(user, other, roll_dice(dice, 1, crit), dtype, melee=tech.melee, attack=True)
            return
        if not target.alive:
            return
        if ms == "topple":
            dc = 8 + user.mon.prof + user.mon.tmod(tech)
            if not self.saving_throw(target, "CON", dc, cond="prone", tech=tech):
                self.apply_cond(target, "prone", 1, None, None)
        elif ms == "sap":
            self.apply_cond(target, "distracted", 1, None, None, quiet=True)
            self.msg("  {gray}(Sap){/} %s reels: disadvantage on its next attack." % target.name)
        elif ms == "vex":
            self.apply_cond(target, "marked", 2, None, None, quiet=True)
            self.msg("  {gray}(Vex){/} %s leaves an opening: the next attack on it has advantage." % target.name)
        elif ms == "slow":
            self.apply_cond(target, "slowed", 1, None, None)
        elif ms == "push":
            guard = [c for c in ("shielded", "dodging", "blurred", "warded") if target.has(c)]
            for c in guard:
                target.st.pop(c, None)
            if guard:
                self.msg("  {gray}(Push){/} The blow knocks %s out of its guard!" % target.name)

    def retaliate(self, attacker, defender):
        dm = defender.mon
        hook = AB.of(dm)
        hook.contact_damage(self, defender, attacker)
        if dm.trait_flag("thorny") and defender.alive:
            self.deal_damage(defender, attacker, roll(dm.tier, 4), "piercing")
        hook.contact_effect(self, defender, attacker)

    def do_auto(self, user, target, tech):
        m = user.mon
        total = 0
        for i in range(tech.hits):
            if not target.alive:
                break
            total += self.deal_damage(user, target, roll_dice(tech.dice, m.tier), tech.dtype, quiet=True)
        self.msg("  %d darts strike unerringly for %d %s damage." % (tech.hits, total, dmg_word(tech.dtype)))

    def do_save_tech(self, user, target, tech):
        m = user.mon
        dc = self.dc_for(m, tech)
        dice = tech.dice
        if "death_knell" in tech.flags and target.mon.hp < target.mon.max_hp:
            dice = "1d12"
        if "avarice" in tech.flags and user.hoard:
            dice = "%dd6" % (3 + user.hoard)
            self.msg("  It belches %d gold-heavy gouts!" % (3 + user.hoard))
        dmg = roll_dice(dice, m.tier) if dice else 0
        ok = self.saving_throw(target, tech.save, dc, cond=tech.cond, tech=tech, dmg=dmg)
        if dmg:
            if ok:
                dmg = dmg // 2 if tech.half else 0
            if dmg:
                self.deal_damage(user, target, dmg, tech.dtype)
            elif ok:
                self.msg("  No damage!")
        unholy = target.mon.ctype in ("Undead", "Fiend")
        if not ok and target.alive and tech.cond and ("unholy_only" not in tech.flags or unholy):
            cond = tech.cond
            if "petrify" in tech.flags and target.has("restrained"):
                cond = "petrified"
                self.msg("  %s's flesh turns to stone!" % target.name)
            self.apply_cond(target, cond, tech.dur, dc, tech.save)
            if "and_poison" in tech.flags:
                self.apply_cond(target, "poisoned", 2, dc, "CON")

    def do_special(self, user, target, tech):
        m = user.mon
        tm = target.mon
        fl = tech.flags
        if "sleep_pool" in fl:
            pool = roll_dice(tech.dice, m.tier)
            self.msg("  Sleep rolls %d HP worth of slumber vs %s's %d HP." % (pool, target.name, tm.hp))
            if tm.hp <= pool:
                self.apply_cond(target, "asleep", 2, None, None)
            else:
                self.msg("  %s resists the drowsiness." % target.name)
        elif "pwstun" in fl:
            if tm.hp < tm.max_hp * 0.4:
                self.apply_cond(target, "stunned", 2, None, None)
            else:
                self.msg("  %s is too healthy to be stunned by a word." % target.name)
        elif "hibernate" in fl:
            self.heal(user, m.max_hp // 2, "curls up and heals")
            user.st["asleep"] = dict(t=2, dc=None, save=None)
            self.msg("  %s falls into a deep sleep." % user.name)
        elif "second_wind" in fl:
            self.heal(user, roll(m.tier, 10) + m.level, "catches its breath and heals")
        elif "eye_ray" in fl:
            ray = RNG.choice(["fire", "cold", "sleep", "fear", "paralysis", "psychic"])
            dc = self.dc_for(m, tech)
            self.msg("  A {magenta}%s ray{/} lances out!" % ray)
            if ray in ("fire", "cold", "psychic"):
                sv = {"fire": "DEX", "cold": "CON", "psychic": "INT"}[ray]
                dmg = roll_dice("2d8", m.tier)
                ok = self.saving_throw(target, sv, dc, dmg=dmg)
                dmg = dmg // 2 if ok else dmg
                self.deal_damage(user, target, dmg, ray)
                if ray == "cold" and not ok and target.alive:
                    self.apply_cond(target, "slowed", 2, None, None)
            else:
                cond, sv, dur = {"sleep": ("asleep", "WIS", 2), "fear": ("frightened", "WIS", 2),
                                 "paralysis": ("paralyzed", "CON", 1)}[ray]
                if not self.saving_throw(target, sv, dc, cond=cond):
                    self.apply_cond(target, cond, dur, dc, sv)
        elif "lay_hands" in fl:
            who = self.recipient(user, target)
            bad = [k for k in who.st if CONDITIONS[k]["bad"]]
            for k in bad:
                who.st.pop(k, None)
            if bad:
                self.msg("  %s is cleansed of %s." % (who.name, ", ".join(cond_label(k).lower() for k in bad)))
            self.heal(who, 4 * m.level, "lays on hands and heals" if who is user else "is healed")
        elif "purify" in fl:
            who = self.recipient(user, target)
            bad = [k for k in who.st if CONDITIONS[k]["bad"]]
            for k in bad:
                who.st.pop(k, None)
            self.msg("  %s is purified%s." % (who.name, (" of " + ", ".join(cond_label(k).lower() for k in bad)) if bad else ""))
            self.heal(who, roll(m.tier, 4), "heals")
        elif "help" in fl or "guard" in fl:
            pa = target if self.is_partner(user, target) else self.partner(user)
            if pa is None:
                self.msg("  ...but there's no one beside it to %s." % ("help" if "help" in fl else "guard"))
            elif "help" in fl:
                self.apply_cond(pa, "helped", 1, None, None, quiet=True)
                self.msg("  %s opens the way for %s! {gray}(advantage on its next attack, or +2 DC on its next "
                         "save technique){/}" % (user.name, pa.name))
            else:
                self.guards[id(pa)] = user
                self.apply_cond(user, "guarding", 99, None, None, quiet=True)
                self.msg("  %s stands guard over %s! {gray}(takes the attacks aimed at it until its next turn, "
                         "+2 AC){/}" % (user.name, pa.name))
        elif "dispel" in fl:
            good = [k for k in target.st if not CONDITIONS[k]["bad"]]
            for k in good:
                target.st.pop(k, None)
            had_thp = target.temp_hp
            target.temp_hp = 0
            if good or had_thp:
                self.msg("  %s's magic unravels! (%s)" % (target.name, ", ".join(
                    [cond_label(k) for k in good] + (["%d temp HP" % had_thp] if had_thp else []))))
            else:
                self.msg("  %s has no magic to dispel." % target.name)
        elif "mitosis" in fl:
            amt = max(1, m.hp // 2)
            user.temp_hp = max(user.temp_hp, amt)
            self.msg("  %s splits off a spare body! ({cyan}%d temporary HP{/})" % (user.name, amt))
        elif "siphon" in fl:
            theirs = [t for t in tm.techs if (TQ.get(t).uses or TQ.get(t).recharge) and tm.uses.get(t, 0) > 0]
            mine = [t for t in m.techs if TQ.get(t).uses and m.uses.get(t, 0) < m.max_uses(t)]
            if not theirs:
                self.msg("  %s has no magic left to siphon." % target.name)
                return
            t = RNG.choice(theirs)
            tm.uses[t] -= 1
            self.msg("  %s drains a use of %s's {cyan}%s{/}!" % (user.name, target.name, TQ.get(t).name))
            if mine:
                t2 = RNG.choice(mine)
                m.uses[t2] = m.uses.get(t2, 0) + 1
                self.msg("  %s regains a use of {cyan}%s{/}." % (user.name, TQ.get(t2).name))
        elif "soul_swap" in fl:
            mine = m.hp / max(1, m.max_hp)
            theirs = tm.hp / max(1, tm.max_hp)
            new_t = max(1, int(round(tm.max_hp * mine)))
            loss = max(0, tm.hp - new_t)
            dc = self.dc_for(m, tech)
            if self.saving_throw(target, "CHA", dc, dmg=loss):
                self.msg("  %s's soul holds fast." % target.name)
                return
            m.hp = max(1, int(round(m.max_hp * theirs)))
            tm.hp = new_t
            self.msg("  {magenta}Their souls trade places!{/} %s: %d/%d HP, %s: %d/%d HP." % (
                user.name, m.hp, m.max_hp, target.name, tm.hp, tm.max_hp))
        elif "timeshift" in fl:
            self.apply_cond(user, "hasted", 3, None, None)
            self.apply_cond(user, "blurred", 3, None, None)
        elif "prismatic" in fl:
            dt = RNG.choice(["fire", "acid", "lightning", "poison", "cold", "psychic", "radiant"])
            dc = self.dc_for(m, tech)
            dmg = roll_dice(tech.dice, m.tier)
            ok = self.saving_throw(target, "DEX", dc, dmg=dmg)
            self.msg("  A ray of %s light!" % dmg_word(dt))
            self.deal_damage(user, target, dmg // 2 if ok else dmg, dt)
            if not ok and target.alive and chance(0.35):
                c = RNG.choice(["blinded", "restrained", "stunned"])
                self.apply_cond(target, c, 2, dc, "CON")

    def best_dtype(self, target, options):
        tm = target.mon

        def score(dt):
            if dt in tm.immunes:
                return 0
            s = 1.0
            if dt in tm.resists:
                s *= 0.5
            if dt in tm.vulns:
                s *= 2
            return s + RNG.random() * 0.01
        return max(options, key=score)
