"""Turn-based battle engine: d20 attacks vs AC, saving throws, damage types, conditions, binding."""
from .core import (RNG, d20, roll, roll_dice, avg_dice, mod, chance, PHYSICAL, DTYPE_COLOR, RARITY_GOLD,
                   fmt_mod, MAX_LEVEL)
from .conditions import (CONDITIONS, INCAP, WAKE_ON_DAMAGE, FAILS_STR_DEX, ADV_AGAINST, MELEE_CRIT_AGAINST,
                         DISADV_ON_ATTACK, START_OF_TURN_EXPIRE, BIND_COND_BONUS, cond_label, cond_color)
from . import techniques as TQ
from . import items as IT

HARD_CONDS = INCAP | {"restrained", "charmed", "frightened", "blinded", "confused"}


def dmg_word(dtype):
    return "{%s}%s{/}" % (DTYPE_COLOR.get(dtype, "white"), dtype)


class Combatant:
    def __init__(self, mon, side):
        self.mon = mon
        self.side = side            # 'ally' or 'foe'
        self.st = {}                # status name -> dict(t, dc, save, val)
        self.temp_hp = 0
        self.init = 0
        self.ac_pen = 0
        self.legres = mon.legres
        self.last_tech = None
        self.took_fire_acid = False
        self.last_dtype = None
        self.turns = 0
        self.blink_broken = False
        self.relentless_used = False
        self.overclocked = False
        self.charged = False
        self.ambush = False
        self.stench_immune = False
        self.entered_round = 0
        self.handled = False
        self.mirror_used = False
        self.adapt = None
        self.hoard = 0

    @property
    def name(self):
        return self.mon.label()

    @property
    def alive(self):
        return self.mon.hp > 0

    def has(self, s):
        return s in self.st

    def ac(self):
        m = self.mon
        a = m.ac - self.ac_pen + self.hoard
        if self.has("shielded"):
            a += 5
        if self.has("warded"):
            a += 2
        if self.has("hasted"):
            a += 2
        if self.has("slowed"):
            a -= 2
        if self.has("barkskin"):
            a = max(a, 16)
        if m.hp * 2 < m.max_hp and (m.ability == "nimble_escape" or m.trait_flag("cowardly")):
            a += 2
        return a

    def bad_conditions(self):
        return [s for s in self.st if CONDITIONS.get(s, {}).get("bad")]


class Battle:
    """kind: 'wild', 'boss' or 'trainer'."""

    def __init__(self, game, foes, kind="wild", trainer=None, ambush=False):
        self.game = game
        self.player = game.player
        self.ui = game.ui
        self.kind = kind
        self.trainer = trainer      # dict(name, title, reward)
        self.foe_list = list(foes)
        self.foe_idx = 0
        self.round = 0
        self.result = None
        self.log = []
        self.bait = 0
        self.flee_tries = 0
        self.participants = set()
        self.defeated = []          # monsters fainted on foe side
        self.bound = None
        self.gold_won = 0
        self.ambush = ambush
        self.martyr = {}
        self.linking = False
        self.last_vessel = None
        lead = self.player.first_healthy()
        self.ally = Combatant(lead, "ally")
        self.foe = Combatant(self.foe_list[0], "foe")
        self.participants.add(lead.uid)

    # ------------------------------------------------------------------ messages
    def msg(self, text):
        self.log.append(text)
        self.ui.battle_msg(self, text)

    def pause(self):
        self.ui.battle_pause(self)

    def other(self, c):
        return self.foe if c is self.ally else self.ally

    # ------------------------------------------------------------------ main loop
    def run(self):
        f = self.foe.mon
        if self.kind == "trainer":
            self.msg("{yellow}%s{/} wants to battle!" % self.trainer["name"])
            self.msg("%s sends out %s (Lv %d)!" % (self.trainer["name"], f.label(), f.level))
        elif self.kind == "boss":
            self.msg("{red}A guardian of the depths blocks the way!{/}")
            self.msg("%s (Lv %d) attacks!" % (f.label(), f.level))
        else:
            self.msg("A wild %s (Lv %d, {%s}%s{/}) appears!" % (
                f.label(), f.level, _rc(f.rarity), f.rarity))
            if f.gleaming:
                self.msg("{yellow}* It's Gleaming! Its hide glitters with strange light. *{/}")
        self.game.see(f)
        self.msg("Go, %s!" % self.ally.name)
        self.enter(self.ally, first=True)
        self.enter(self.foe, first=True)
        if self.ambush and self.foe.mon.ability == "false_appearance":
            if self.ally.mon.ability == "keen_senses":
                self.msg("%s's keen senses spot the ambush!" % self.ally.name)
            else:
                self.foe.ambush = True
                self.msg("{red}It was lying in wait! %s gets the jump on you!{/}" % self.foe.name)
        self.pause()
        while self.result is None:
            self.round += 1
            self.play_round()
            if self.result is None and self.round >= 40:
                if self.kind == "wild":
                    self.msg("%s loses interest and slinks away." % self.foe.name)
                    self.result = "foe_fled"
                else:
                    self.msg("Both sides are exhausted. %s calls it a draw." % (
                        self.trainer["name"] if self.trainer else "The guardian"))
                    self.result = "fled"
        return self.result

    def enter(self, c, first=False):
        c.init = d20()[0] + c.mon.init_bonus
        c.entered_round = self.round
        if c.mon.ability == "dragons_hoard":
            c.hoard = min(3, self.player.run_gold // 300) if c.side == "ally" else 2
            if c.hoard:
                self.msg("%s's eyes glitter at the hoard. (+%d AC and to hit)" % (c.name, c.hoard))
        side = c.side
        if self.martyr.pop(side, False) and c.alive:
            self.msg("{yellow}The fallen ally's sacrifice lingers...{/}")
            for k in [k for k in c.st if CONDITIONS[k]["bad"]]:
                c.st.pop(k, None)
            gift = c.mon.max_hp // 2
            missing = c.mon.max_hp - c.mon.hp
            if missing:
                self.heal(c, gift, "is restored by the martyr's gift for")
            extra = gift - missing
            if extra > 0:
                c.temp_hp = max(c.temp_hp, extra)
                self.msg("  The martyr's gift wraps %s in {cyan}%d temporary HP{/}." % (c.name, extra))
        if c.mon.ability == "menacing":
            o = self.other(c)
            if o.alive:
                dc = 8 + c.mon.prof + c.mon.mod("CHA")
                self.msg("%s looms menacingly!" % c.name)
                if not self.saving_throw(o, "WIS", dc, cond="frightened"):
                    self.apply_cond(o, "frightened", 1, dc, "WIS")

    FRENZY_ROUND = 10

    def frenzy_mult(self):
        """Long fights escalate: from round 10 every hit deals 15% more per round, for both sides."""
        return 1.0 + 0.15 * max(0, self.round - self.FRENZY_ROUND + 1)

    def play_round(self):
        if self.round == self.FRENZY_ROUND:
            self.msg("{red}The fight drags on and both sides grow desperate!{/} "
                     "{gray}(All damage +10% per round from now on.){/}")
        act = self.game.controller.choose_action(self)
        foe_tech = self.ai_choose(self.foe, self.ally)
        ally_tech = None
        if act[0] == "tech":
            ally_tech = act[1]
        else:
            self.summoner_action(act)
            if self.result:
                return
        if self.kind == "wild" and self.foe.mon.has("skittish") and self.round >= 1 and chance(0.4):
            if not any(self.foe.has(c) for c in INCAP | {"restrained"}):
                self.msg("%s bolts for the shadows!" % self.foe.name)
                self.pause()
                self.result = "foe_fled"
                return
        order = [(self.ally, ally_tech), (self.foe, foe_tech)]
        order.sort(key=lambda p: self.speed_key(p[0], p[1]), reverse=True)
        for c, tid in order:
            if self.result or not c.alive:
                continue
            self.take_turn(c, self.other(c), tid)
            self.check_faints()
            self.pause()
            if self.result:
                return
        # a monster switched in by a faint doesn't act this round

    def speed_key(self, c, tid):
        prio = TQ.get(tid).prio if tid else -5
        hasted = 1 if c.has("hasted") else 0
        slowed = -1 if c.has("slowed") else 0
        amb = 1 if (c.ambush and self.round == 1) else 0
        return (amb, prio, hasted + slowed, c.init, c.mon.score("DEX"), RNG.random())

    # ------------------------------------------------------------------ summoner actions
    def summoner_action(self, act):
        kind = act[0]
        p = self.player
        if kind == "bind":
            self.attempt_bind(act[1])
        elif kind == "switch":
            new = p.party[act[1]]
            self.msg("Come back, %s! Go, %s!" % (self.ally.name, new.label()))
            self.ally = Combatant(new, "ally")
            self.participants.add(new.uid)
            self.enter(self.ally)
        elif kind == "item":
            self.use_item(act[1], act[2] if len(act) > 2 else None)
        elif kind == "flee":
            self.attempt_flee()

    def attempt_flee(self):
        if self.kind != "wild":
            self.msg("{red}There's no escape from this fight!{/}")
            return
        if self.ally.mon.ability == "nimble_escape":
            self.msg("%s darts away, and you follow!" % self.ally.name)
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
            c = self.ally if m is self.ally.mon else None
            self.msg("You use a %s on %s." % (it["name"], m.label()))
            self.game.apply_item(m, iid, combatant=c, log=self.msg)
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
        elif iid == "smoke_bomb":
            if self.kind != "wild":
                self.msg("The smoke clears. Your foe hasn't budged.")
            else:
                self.msg("You vanish in a cloud of smoke!")
                self.result = "fled"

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
        if self.bait:
            parts.append(("bait", self.bait))
            dc += self.bait
        lead = self.ally.mon
        if lead.ability == "binding_aura" and self.ally.alive:
            parts.append(("%s's Binding Aura" % lead.name, 2))
            dc += 2
        cha = max(0, lead.mod("CHA"))
        if cha and self.ally.alive:
            parts.append(("%s's presence (CHA)" % lead.name, cha))
            dc += cha
        return dc, parts

    def bind_odds(self, vessel_id):
        """Exact chance that one throw binds, following attempt_bind's rules: the monster rolls
        until two failed or two passed seals; natural 1 binds, natural 20 escapes (unless your
        lead has Jinx), and each Legendary Resistance it has left cancels one failed seal."""
        if self.sovereign_blocks():
            return 0.0
        dc, _ = self.bind_dc(vessel_id)
        will = self.foe.mon.will
        jinx = self.ally.alive and self.ally.mon.ability == "jinx"
        # outcomes of a single d20 (natural 2-19 compared to the DC)
        mid_pass = sum(1 for r in range(2, 20) if r + will >= dc) / 20.0
        mid_fail = sum(1 for r in range(2, 20) if r + will < dc) / 20.0
        p_one, p_twenty = 0.05, 0.05
        if jinx:   # a natural 20 is rerolled once
            p_one += 0.05 * 0.05
            mid_pass += 0.05 * mid_pass
            mid_fail += 0.05 * mid_fail
            p_twenty = 0.05 * 0.05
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

    def sovereign_blocks(self):
        fm = self.foe.mon
        return fm.ability == "sovereign" and fm.hp * 2 > fm.max_hp

    def attempt_bind(self, vessel_id):
        if self.kind == "trainer":
            self.msg("{red}You can't bind another binder's monster!{/}")
            return
        p = self.player
        if self.sovereign_blocks():
            self.msg("You raise a vessel, but %s's sovereign will hurls it back into your hands!" % self.foe.name)
            self.msg("{gray}(Sovereign: it can't be bound above half HP. The vessel isn't used up.){/}")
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
        jinx = self.ally.alive and self.ally.mon.ability == "jinx"
        while fails < 2 and succ < 2:
            r = d20()[0]
            if r == 20 and jinx:
                self.msg("  Seal: %s rolls a natural 20... {magenta}%s's jinx spoils it!{/}" % (f.name, self.ally.name))
                r = d20()[0]
            tot = r + will
            if r == 1:
                self.msg("  Seal: %s rolls a {green}natural 1{/}! The seal slams shut!" % f.name)
                fails = 2
                break
            if r == 20:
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
                self.msg("The Heart Vessel glows warmly. %s will grow faster with you." % f.name)
            self.bound = f.mon
            self.result = "bound"
            self.pause()
        else:
            self.msg("{red}%s breaks free!{/}" % f.name)
            if self.ally.alive and self.ally.mon.ability == "salvager":
                p.add_item(vessel_id)
                self.msg("%s gums the pieces back together. {cyan}You recover the %s.{/}" % (self.ally.name, it["name"]))

    # ------------------------------------------------------------------ turns
    def take_turn(self, actor, target, tid):
        actor.turns += 1
        for s in START_OF_TURN_EXPIRE:
            actor.st.pop(s, None)
        actor.blink_broken = False
        if not self.start_of_turn(actor):
            return
        m = actor.mon
        for t in m.techs:
            tq = TQ.get(t)
            if tq.recharge and m.uses.get(t, 0) <= 0:
                r = roll(1, 6)
                if r >= tq.recharge:
                    m.uses[t] = 1
                    if actor.side == "foe":
                        self.msg("{gray}%s's %s recharges (rolled %d).{/}" % (actor.name, tq.name, r))
        if not actor.alive:
            return
        if tid is None:
            pass
        elif any(actor.has(c) for c in INCAP):
            c = [c for c in INCAP if actor.has(c)][0]
            self.msg("%s is {%s}%s{/} and can't act!" % (actor.name, cond_color(c), cond_label(c).lower()))
        elif actor.has("confused") and chance(0.5):
            self.msg("%s is confused and stumbles about!" % actor.name)
        elif actor.has("charmed") and TQ.get(tid).damaging and chance(0.5):
            self.msg("%s is charmed and can't bring itself to attack!" % actor.name)
        elif m.trait_flag("slothful") and chance(0.1):
            self.msg("%s is loafing around..." % actor.name)
        else:
            self.use_tech(actor, target, TQ.get(tid))
        if actor.alive:
            self.end_of_turn(actor)

    def start_of_turn(self, c):
        m = c.mon
        o = self.other(c)
        if o.alive and o.mon.ability == "stench" and not c.stench_immune and "poisoned" not in m.cond_immunes:
            dc = 8 + o.mon.prof + o.mon.mod("CON")
            if self.saving_throw(c, "CON", dc, quiet=True):
                c.stench_immune = True
            else:
                self.msg("%s gags on %s's stench!" % (c.name, o.name))
                self.apply_cond(c, "poisoned", 1, None, None)
        if o.alive and o.mon.ability == "gibbering" and "confused" not in m.cond_immunes and not c.has("confused"):
            dc = 8 + o.mon.prof + o.mon.mod("CON")
            if not self.saving_throw(c, "WIS", dc, quiet=True, cond="confused"):
                self.msg("%s's gibbering fills %s's mind!" % (o.name, c.name))
                self.apply_cond(c, "confused", 1, None, None)
        if o.alive and o.mon.ability == "chilling_aura" and "slowed" not in m.cond_immunes and not c.has("slowed"):
            dc = 8 + o.mon.prof + o.mon.mod("CON")
            if not self.saving_throw(c, "CON", dc, quiet=True):
                self.msg("%s's chilling aura numbs %s." % (o.name, c.name))
                self.apply_cond(c, "slowed", 1, None, None)
        if o.alive and o.mon.ability == "radiant_aura" and m.ctype in ("Undead", "Fiend"):
            self.msg("%s's holy radiance sears %s!" % (o.name, c.name))
            self.deal_damage(o, c, roll(o.mon.tier, 6), "radiant")
        if c.alive and c.has("burning"):
            d = roll(c.mon.tier, 6)
            self.msg("%s burns!" % c.name)
            self.deal_damage(None, c, d, "fire")
        if c.alive and c.has("poisoned"):
            d = roll(c.mon.tier, 4)
            self.deal_damage(None, c, d, "poison", quiet=True)
            self.msg("%s takes %d {green}poison{/} damage." % (c.name, d))
        if not c.alive:
            self.check_faints()
            return False
        heal = 0
        if m.ability == "regeneration":
            if c.took_fire_acid:
                self.msg("{gray}%s's wounds smoulder and don't regenerate.{/}" % c.name)
            else:
                heal = roll(m.tier, 6)
        elif m.ability in ("verdant_mend",):
            heal = roll(m.tier, 4)
        elif m.ability == "photosynth" and any(x.field == "light" and x.hp > 0 for x in self.player.party):
            heal = roll(m.tier, 4)
        c.took_fire_acid = False
        if heal and m.hp < m.max_hp:
            self.heal(c, heal, "regenerates")
        if m.ability == "wellspring":
            spent = [t for t in m.techs if TQ.get(t).uses and m.uses.get(t, 0) < m.max_uses(t)]
            if spent and roll(1, 6) >= 5:
                t = RNG.choice(spent)
                m.uses[t] = m.uses.get(t, 0) + 1
                self.msg("{gray}%s's wellspring restores a use of %s.{/}" % (c.name, TQ.get(t).name))
        return True

    def end_of_turn(self, c):
        for name in list(c.st.keys()):
            s = c.st.get(name)
            if s is None:
                continue
            if s.get("dc") and s.get("save") and CONDITIONS[name]["bad"]:
                if self.saving_throw(c, s["save"], s["dc"], quiet=True, cond=name):
                    c.st.pop(name, None)
                    self.msg("%s is no longer %s." % (c.name, cond_label(name).lower()))
                    continue
            if name in START_OF_TURN_EXPIRE:
                continue
            s["t"] -= 1
            if s["t"] <= 0:
                c.st.pop(name, None)
                if CONDITIONS[name]["bad"]:
                    self.msg("{gray}%s is no longer %s.{/}" % (c.name, cond_label(name).lower()))
                else:
                    self.msg("{gray}%s's %s fades.{/}" % (c.name, cond_label(name)))

    # ------------------------------------------------------------------ techniques
    def dc_for(self, m, tech):
        return 8 + m.prof + m.mod(tech.stat)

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
            self.msg("%s uses {cyan}%s{/}!" % (user.name, tech.name))
        user.last_tech = tech.id
        if (target is not user and target.alive and target.mon.ability == "spell_mirror" and not target.mirror_used
                and tech.damaging and not tech.melee):
            target.mirror_used = True
            self.msg("  {magenta}%s's mirrored hide flings the %s back!{/}" % (target.name, tech.name))
            target = user
        k = tech.kind
        if k == "attack":
            self.do_attack(user, target, tech)
        elif k == "auto":
            self.do_auto(user, target, tech)
        elif k == "save":
            self.do_save_tech(user, target, tech)
        elif k == "heal":
            amt = roll_dice(tech.dice, m.tier) + m.mod(tech.stat)
            self.heal(user, amt, "is healed")
        elif k == "temphp":
            amt = roll_dice(tech.dice, m.tier) + m.mod(tech.stat)
            user.temp_hp = max(user.temp_hp, amt)
            self.msg("%s gains {cyan}%d temporary HP{/}." % (user.name, amt))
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
        sees_all = um.ability in ("echolocation", "all_seeing")
        ignores_blur = sees_all or um.ability in ("devils_sight", "luminous")
        if target.has("dodging") and not sees_all:
            dis = True
        if target.has("blurred") and not ignores_blur:
            dis = True
        if target.mon.ability == "blink" and not target.blink_broken and not ignores_blur:
            dis = True
        if target.mon.ability == "shadowmeld" and self.round - target.entered_round <= 1:
            dis = True
        if "adv_vs_armor" in tech.flags and target.ac() >= 16:
            adv = True
        if um.ability == "blood_frenzy" and target.mon.hp * 2 < target.mon.max_hp and target is not user:
            adv = True
        if user.ambush and self.round == 1:
            adv = True
        return (1 if adv else 0) - (1 if dis else 0)

    def attack_bonus(self, user, tech):
        m = user.mon
        b = m.prof + m.mod(tech.stat) + m.hit_bonus + user.hoard
        if m.ability == "pack_tactics":
            allies = sum(1 for x in self._side_party(user) if x is not m and x.hp > 0)
            b += min(3, allies)
        return b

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
            opp = self.foe if m is self.ally.mon else (self.ally if m is self.foe.mon else None)
            if opp is not None and opp.alive and opp.mon.ability == "jinx":
                r = d20()[0]
                rolls.append(r)
        return r, rolls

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
            if tm.ability == "flyby" and tech.melee:
                bonus -= 1
            total = r + bonus
            crit_min = m.crit_min
            if m.ability == "web_walker" and target.has("restrained"):
                crit_min = min(crit_min, 18)
            if m.ability == "metal_eater" and target.ac() >= 16:
                crit_min = min(crit_min, 18)
            crit = r >= crit_min
            ac = target.ac()
            hit = r != 1 and (crit or total >= ac)
            target.st.pop("marked", None)
            user.st.pop("distracted", None)
            advtxt = " (adv)" if adv > 0 else (" (dis)" if adv < 0 else "")
            rolltxt = "{gray}[d20%s %s %s%s = %d vs AC %d]{/}" % (
                advtxt, "/".join(str(x) for x in rolls), fmt_mod(self.attack_bonus(user, tech)), extra_txt, total, ac)
            if not hit:
                self.msg("  %s Miss!%s" % (rolltxt, " {gray}(natural 1){/}" if r == 1 else ""))
                continue
            if tech.melee and any(target.has(c) for c in MELEE_CRIT_AGAINST):
                crit = True
            parts = self.damage_parts(user, target, tech, dice, dtype, crit)
            head = "{yellow}CRITICAL HIT!{/}" if crit else "Hit!"
            self.msg("  %s %s" % (rolltxt, head))
            dealt = 0
            for amt, dt in parts:
                dealt += self.deal_damage(user, target, amt, dt, melee=tech.melee, attack=True)
                if not target.alive:
                    break
            if "devour" in tech.flags and not target.alive and user.alive:
                self.heal(user, m.max_hp // 2, "devours its prey and heals")
            target.blink_broken = True
            if dealt and ("drain" in tech.flags or (tech.melee and m.has("vampiric"))):
                h = dealt // 2 if "drain" in tech.flags else dealt // 4
                if h:
                    self.heal(user, h, "drains life and heals")
            if "corrode" in tech.flags or (m.ability == "metal_eater" and target.ac_pen < 4 and tm.ctype == "Construct"):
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
        base = roll_dice(dice, tier, crit) + m.mod(tech.stat) + m.trait_sum("dmg")
        if tech.stat == "STR":
            if m.ability == "brute":
                n = roll_dice("1d%d" % _die(dice), 1, crit)
                base += n
            if user.has("raging"):
                base += 2 * tier
            if user.has("enlarged"):
                base += roll(tier, 4)
            if user.has("weakened"):
                base -= roll(tier, 4)
        parts = [(max(1, base), dtype)]
        if tech.extra:
            parts.append((roll_dice(tech.extra[0], tier, crit), tech.extra[1]))
        if "undead_bane" in tech.flags and target.mon.ctype in ("Undead", "Fiend"):
            parts.append((roll(tier * (2 if crit else 1), 8), "radiant"))
        if target.has("hunted") and target.st["hunted"].get("val") == user.side:
            parts.append((roll(tier * (2 if crit else 1), 6), dtype))
        if m.ability == "opportunist" and target.bad_conditions():
            parts.append((roll(tier * (2 if crit else 1), 6), dtype))
        if m.ability == "charge" and not user.charged:
            user.charged = True
            parts.append((roll(tier * (2 if crit else 1), 8), dtype))
            self.msg("  %s charges in!" % user.name)
        for t in m.traits:
            from .traits import TRAITS
            rd = TRAITS[t].get("rider")
            if rd:
                parts.append((roll(2 if crit else 1, 4), rd))
        return parts

    def retaliate(self, attacker, defender):
        dm = defender.mon
        if not defender.alive and dm.ability != "acidic_body":
            pass
        tier = dm.tier
        aura = {"thorny_body": "piercing", "heated_body": "fire", "static_body": "lightning", "acidic_body": "acid"}
        if dm.ability in aura and defender.alive:
            dt = aura[dm.ability]
            d = roll(tier, 4)
            self.msg("  %s is hurt by %s's %s!" % (attacker.name, defender.name, _abil_nm(dm.ability)))
            self.deal_damage(defender, attacker, d, dt, quiet_crit=True)
            if dm.ability == "acidic_body" and attacker.ac_pen < 4:
                attacker.ac_pen += 1
        if dm.trait_flag("thorny") and defender.alive:
            self.deal_damage(defender, attacker, roll(tier, 4), "piercing")
        saves = {"poison_skin": ("CON", "poisoned", 2), "adhesive": ("STR", "restrained", 1),
                 "blinding_dust": ("CON", "blinded", 1)}
        if dm.ability in saves and attacker.alive:
            sv, cond, dur = saves[dm.ability]
            dc = 8 + dm.prof + dm.mod("CON")
            if not attacker.has(cond) and not self.saving_throw(attacker, sv, dc, quiet=True, cond=cond):
                self.msg("  %s's %s affects %s!" % (defender.name, _abil_nm(dm.ability), attacker.name))
                self.apply_cond(attacker, cond, dur, dc, sv)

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
            bad = [k for k in user.st if CONDITIONS[k]["bad"]]
            for k in bad:
                user.st.pop(k, None)
            if bad:
                self.msg("  %s is cleansed of %s." % (user.name, ", ".join(cond_label(k).lower() for k in bad)))
            self.heal(user, 4 * m.level, "lays on hands and heals")
        elif "purify" in fl:
            bad = [k for k in user.st if CONDITIONS[k]["bad"]]
            for k in bad:
                user.st.pop(k, None)
            self.msg("  %s is purified%s." % (user.name, (" of " + ", ".join(cond_label(k).lower() for k in bad)) if bad else ""))
            self.heal(user, roll(m.tier, 4), "heals")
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

    # ------------------------------------------------------------------ saves, conditions, damage
    def saving_throw(self, target, abil, dc, cond=None, tech=None, quiet=False, dmg=0):
        tm = target.mon
        name = target.name
        if abil in ("STR", "DEX") and any(target.has(c) for c in FAILS_STR_DEX):
            if not quiet:
                self.msg("  %s automatically fails the %s save!" % (name, abil))
            return False
        adv = 0
        if tm.ability == "magic_resistance":
            adv += 1
        if abil == "DEX" and target.has("hasted"):
            adv += 1
        if abil == "DEX" and target.has("restrained"):
            adv -= 1
        if tm.ability == "sure_footed" and abil in ("STR", "DEX"):
            adv += 1
        if tm.ability == "telepathic" and abil in ("INT", "WIS", "CHA"):
            adv += 1
        if cond == "charmed" and tm.ability in ("fey_ancestry", "stalwart"):
            adv += 1
        if cond == "frightened" and tm.ability == "stalwart":
            adv += 1
        if tech is not None and "construct_disadv" in tech.flags and tm.ctype in ("Construct", "Elemental"):
            adv -= 1
        adv = max(-1, min(1, adv))
        r, rolls = self.roll_d20(tm, adv)
        bonus = tm.save_bonus(abil)
        if target.has("blessed"):
            bonus += roll(1, 4)
        if target.has("baned"):
            bonus -= roll(1, 4)
        if cond == "frightened" and tm.trait_flag("cowardly"):
            bonus -= 2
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
        m = tgt.mon
        if dtype in m.immunes:
            if not quiet:
                self.msg("  %s is {gray}immune{/} to %s!" % (tgt.name, dmg_word(dtype)))
            return 0
        resisted = (dtype in m.resists or (tgt.has("raging") and dtype in PHYSICAL) or tgt.has("petrified")
                    or (tgt.has("elemward") and tgt.st["elemward"].get("val") == dtype)
                    or (m.ability == "adaptive" and tgt.adapt == dtype)
                    or (attack and m.ability == "swarm" and m.hp * 2 > m.max_hp))
        vuln = dtype in m.vulns
        note = ""
        if resisted and not vuln:
            amount //= 2
            note = " {gray}(resisted){/}"
        elif vuln and not resisted:
            amount *= 2
            note = " {yellow}(vulnerable!){/}"
        if m.ability == "stone_skin" and dtype in PHYSICAL:
            amount = max(0, amount - 2 * m.tier)
        if src is not None and src.mon.ability == "siege_monster" and m.ctype == "Construct":
            amount *= 2
            note += " {yellow}(siege){/}"
        absorbed = 0
        if tgt.temp_hp and amount:
            absorbed = min(tgt.temp_hp, amount)
            tgt.temp_hp -= absorbed
            amount -= absorbed
        m.hp -= amount
        tgt.last_dtype = dtype
        if amount > 0 and m.ability == "adaptive" and tgt.adapt != dtype and m.hp > 0:
            tgt.adapt = dtype
            if not quiet:
                self.msg("  {gray}%s's hide shifts to resist %s.{/}" % (tgt.name, dtype))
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
            if m.ability == "undead_fortitude" and dtype != "radiant":
                dc = 5 + amount
                if d20()[0] + m.save_bonus("CON") >= dc:
                    m.hp = 1
                    self.msg("  {green}%s refuses to fall! (Undead Fortitude){/}" % tgt.name)
            elif m.ability == "reassemble" and not tgt.relentless_used:
                tgt.relentless_used = True
                m.hp = 1
                self.msg("  {green}%s clatters back together! (1 HP){/}" % tgt.name)
            elif m.ability == "rebirth" and not tgt.relentless_used:
                tgt.relentless_used = True
                m.hp = max(1, m.max_hp // 2)
                for k in [k for k in tgt.st if CONDITIONS[k]["bad"]]:
                    tgt.st.pop(k, None)
                self.msg("  {yellow}%s bursts into flame and is reborn from the ashes! (%d HP){/}" % (tgt.name, m.hp))
        if m.hp > 0 and m.ability == "overclock" and not tgt.overclocked and m.hp * 2 < m.max_hp:
            tgt.overclocked = True
            tgt.st["hasted"] = dict(t=3)
            self.msg("  %s's gears whine: {yellow}Overclock!{/} It's hasted!" % tgt.name)
        opp = self.other(tgt)
        if (amount > 0 and not self.linking and opp.alive and opp.has("linked")
                and opp.st["linked"].get("val") == tgt.side):
            self.linking = True
            self.msg("  {magenta}The pins twist - %s shares the pain!{/}" % opp.name)
            self.deal_damage(tgt, opp, amount, "necrotic")
            self.linking = False
        if m.hp <= 0 and src is not None and src.alive:
            sm = src.mon
            if sm.ability == "consume_life":
                self.heal(src, roll(2 * sm.tier, 8), "consumes the fading life and heals")
            if sm.ability == "rampage":
                src.temp_hp = max(src.temp_hp, sm.level)
                self.msg("  %s rampages! (+%d temp HP)" % (src.name, sm.level))
        return amount

    # ------------------------------------------------------------------ fainting / rewards
    def check_faints(self):
        guard = 0
        while not self.result and guard < 20:
            guard += 1
            for c in (self.foe, self.ally):
                if not c.alive and not c.handled:
                    c.handled = True
                    self.msg("{red}%s faints!{/}" % c.name)
                    o = self.other(c)
                    if c.mon.ability == "martyr":
                        self.martyr[c.side] = True
                    if c.mon.ability == "death_burst" and o.alive:
                        self.msg("%s explodes in a burst of flame!" % c.name)
                        dmg = roll(2 * c.mon.tier, 6)
                        ok = self.saving_throw(o, "DEX", 8 + c.mon.prof + c.mon.mod("CON"))
                        self.deal_damage(None, o, dmg // 2 if ok else dmg, "fire")
                    if c is self.foe:
                        self.foe_fainted()
                    else:
                        if o.alive:
                            o.mon.kills += 1
                        self.ally_fainted()
                    break
            else:
                return

    def foe_fainted(self):
        f = self.foe.mon
        self.defeated.append(f)
        if self.ally.alive:
            self.ally.mon.kills += 1
        self.game.on_defeat(f, self)
        self.award_xp(f)
        if self.ally.alive and self.ally.mon.ability == "sticky_fingers" and chance(0.35):
            from .dungeon import roll_loot
            iid = roll_loot(max(1, self.game.floor_no))
            self.player.add_item(iid)
            self.msg("%s pockets something shiny: {cyan}%s{/}!" % (self.ally.name, IT.name(iid)))
        gold = RARITY_GOLD[f.rarity] * (2 + self.game.floor_no) // 2 + roll(1, 6)
        if f.has("skittish"):
            gold += 40 * (1 + self.game.floor_no // 2)
        if self.kind == "wild" or self.kind == "boss":
            self.gold_won += gold
            self.msg("You find {yellow}%d gold{/} among the remains." % gold)
        if self.kind == "trainer" and self.foe_idx + 1 < len(self.foe_list):
            self.foe_idx += 1
            nf = self.foe_list[self.foe_idx]
            self.pause()
            self.foe = Combatant(nf, "foe")
            self.msg("%s sends out %s (Lv %d)!" % (self.trainer["name"], nf.label(), nf.level))
            self.game.see(nf)
            self.enter(self.foe)
            return
        if self.kind == "trainer":
            g = self.trainer.get("reward", 100)
            self.gold_won += g
            self.msg("{yellow}You defeated %s!{/} They hand over {yellow}%d gold{/}." % (self.trainer["name"], g))
            if self.trainer.get("quote_lose"):
                self.msg('%s: "%s"' % (self.trainer["name"], self.trainer["quote_lose"]))
        self.result = "win"

    def ally_fainted(self):
        p = self.player
        if not any(m.hp > 0 for m in p.party):
            self.msg("{red}Your whole party has fallen...{/}")
            self.pause()
            self.result = "lose"
            return
        self.pause()
        idx = self.game.controller.choose_switch(self, forced=True)
        new = p.party[idx]
        self.ally = Combatant(new, "ally")
        self.participants.add(new.uid)
        self.msg("Go, %s!" % new.label())
        self.enter(self.ally)

    def award_xp(self, foe):
        base = foe.sp["xp"] * foe.level / 3.5
        if self.kind == "trainer":
            base *= 1.4
        if self.kind == "boss":
            base *= 2.0
        if foe.gleaming:
            base *= 1.5
        lines = []
        for m in self.player.party:
            if m.hp <= 0 or m.level >= MAX_LEVEL:
                continue
            share = 1.0 if m.uid in self.participants else 0.5
            diff = max(0.4, min(2.0, 1 + 0.15 * (foe.level - m.level)))
            amt = max(1, int(base * share * diff * m.xp_mult))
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

    # ------------------------------------------------------------------ AI
    def ai_choose(self, me, foe):
        """Pick a technique id for 'me' against 'foe'."""
        m = me.mon
        best, best_s = None, -1e9
        options = [t for t in m.techs if m.has_uses(t)] + ["struggle"]
        for tid in options:
            t = TQ.get(tid)
            if me.has("goaded") and not t.damaging:
                continue
            s = self.score_tech(me, foe, t) * (0.8 + 0.4 * RNG.random())
            if tid == "struggle":
                s = min(s, 0.5)
            if s > best_s:
                best, best_s = tid, s
        return best or options[0]

    def score_tech(self, me, foe, t):
        m, fm = me.mon, foe.mon
        val = 0.0
        if t.kind in ("attack", "auto") or (t.kind == "save" and t.dice) or "eye_ray" in t.flags or "prismatic" in t.flags:
            dice = t.dice or "2d8"
            avg = avg_dice(dice, m.tier) * t.hits
            dtype = t.dtype
            if "chromatic" in t.flags:
                dtype = self.best_dtype(foe, ["acid", "cold", "fire", "lightning", "poison", "thunder"])
            if t.kind == "attack":
                avg += (m.mod(t.stat)) * t.hits
                if t.extra:
                    avg += avg_dice(t.extra[0], m.tier) * t.hits
                need = foe.ac() - self.attack_bonus(me, t)
                p = max(0.05, min(0.95, (21 - need) / 20.0))
                adv = self.attack_adv(me, foe, t)
                if adv > 0:
                    p = 1 - (1 - p) ** 2
                elif adv < 0:
                    p = p * p
                avg *= p
            elif t.kind == "save":
                dc = self.dc_for(m, t)
                ps = max(0.05, min(0.95, (21 - (dc - fm.save_bonus(t.save))) / 20.0))
                avg *= (1 - ps) + (ps * 0.5 if t.half else 0)
            if dtype in fm.immunes:
                avg = 0
            elif dtype in fm.resists:
                avg *= 0.5
            elif dtype in fm.vulns:
                avg *= 2
            val += min(avg, fm.hp + 5)
            if avg >= fm.hp:
                val += 15
        if t.cond and t.kind in ("save", "attack") and t.cond not in fm.cond_immunes and not foe.has(t.cond):
            w = {"asleep": 0.5, "paralyzed": 0.55, "stunned": 0.45, "dazed": 0.45, "restrained": 0.25,
                 "charmed": 0.3, "frightened": 0.2, "blinded": 0.25, "poisoned": 0.2, "prone": 0.1,
                 "outlined": 0.2, "confused": 0.3, "burning": 0.15, "slowed": 0.1, "goaded": 0.1,
                 "baned": 0.12, "petrified": 0.6, "withered": 0.05, "distracted": 0.05, "marked": 0.05,
                 "weakened": 0.1}.get(t.cond, 0.1)
            pv = t.chance if t.kind == "attack" else 0.55
            val += fm.max_hp * w * pv * (0.6 if t.dice else 1.0)
        if t.kind == "curse" and not foe.has(t.cond):
            val += m.level * 1.5 + 4
        if t.kind == "buff":
            if me.has(t.cond):
                val = -5
            elif t.cond in ("shielded", "dodging"):
                val = 2 + (6 if m.hp < m.max_hp * 0.5 else 0)
            else:
                val = m.level * 1.5 + 5 if self.round <= 3 else m.level * 0.5
        if t.kind in ("heal", "temphp") or "second_wind" in t.flags or "hibernate" in t.flags:
            missing = m.max_hp - m.hp
            if m.hp < m.max_hp * 0.45:
                val = min(missing, avg_dice(t.dice or "1d8", m.tier) + m.level) * 1.3 + 5
                if "hibernate" in t.flags:
                    val = missing * 0.6
            else:
                val = -5
        if "sleep_pool" in t.flags:
            if fm.hp <= avg_dice("5d8", m.tier) and not foe.has("asleep") and "asleep" not in fm.cond_immunes:
                val = fm.max_hp * 0.5
            else:
                val = 0
        if "pwstun" in t.flags:
            val = fm.max_hp * 0.5 if fm.hp < fm.max_hp * 0.4 and not foe.has("stunned") else -1
        if "mimic" in t.flags:
            val = 8 if foe.last_tech and foe.last_tech not in ("mimic", "struggle") else -5
        if "explode" in t.flags:
            if m.hp > m.max_hp * 0.3:
                val *= 0.2
        if "unholy_only" in t.flags and fm.ctype not in ("Undead", "Fiend"):
            val *= 0.6
        if "dream_eat" in t.flags and (foe.has("asleep") or foe.has("dazed")):
            val *= 4
        if "lay_hands" in t.flags or "purify" in t.flags:
            bad = len(me.bad_conditions())
            missing = m.max_hp - m.hp
            heal = 4 * m.level if "lay_hands" in t.flags else avg_dice("1d4", m.tier)
            val = bad * (m.level + 4) + (min(missing, heal) if m.hp < m.max_hp * 0.5 else 0) - (5 if not bad and m.hp >= m.max_hp * 0.5 else 0)
        if "dispel" in t.flags:
            good = [k for k in foe.st if not CONDITIONS[k]["bad"]]
            val = len(good) * (m.level + 4) + foe.temp_hp - (5 if not good and not foe.temp_hp else 0)
        if "mitosis" in t.flags:
            val = m.hp * 0.4 if me.temp_hp == 0 and m.hp > m.max_hp * 0.3 else -5
        if "siphon" in t.flags:
            left = sum(fm.uses.get(x, 0) for x in fm.techs if TQ.get(x).uses or TQ.get(x).recharge)
            val = 4 + m.level * 0.5 if left else -5
        if "soul_swap" in t.flags:
            gap = fm.hp / max(1, fm.max_hp) - m.hp / max(1, m.max_hp)
            val = gap * (fm.max_hp + m.max_hp) * 0.5 if gap > 0.3 else -5
        if "timeshift" in t.flags:
            val = -5 if me.has("hasted") else m.level * 1.5 + 6
        if t.uses and me.side == "ally":
            val *= 0.95
        return val


def _rc(rarity):
    from .core import RARITY_COLOR
    return RARITY_COLOR[rarity]


def _seals(fails, succ):
    return "{green}%s{/}{gray}%s{/}{red}%s{/}" % ("#" * fails, "." * (4 - fails - succ), "x" * succ)


def _abil_nm(a):
    from .traits import ability_name
    return ability_name(a)


def _die(dice):
    from .core import parse_dice
    return parse_dice(dice)[1] or 4
