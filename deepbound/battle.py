"""Turn-based battle engine: d20 attacks vs AC, saving throws, damage types, conditions, binding."""
from .core import (RNG, d20, roll, roll_dice, avg_dice, chance, PHYSICAL, DTYPE_COLOR, RARITY_GOLD,
                   fmt_mod, MAX_LEVEL)
from .conditions import (CONDITIONS, INCAP, INCAP_ORDER, WAKE_ON_DAMAGE, FAILS_STR_DEX, ADV_AGAINST, MELEE_CRIT_AGAINST,
                         DISADV_ON_ATTACK, START_OF_TURN_EXPIRE, BIND_COND_BONUS, cond_label, cond_color)
from . import techniques as TQ
from . import items as IT
from . import abilities as AB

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
        self.cloak_hit = False      # Displacer Cloak: broken until its next turn
        self.periapt_used = False
        self.rallied = False        # bond perks, once per battle
        self.steadfast_used = False
        self.boost = {}             # the summoner's bonuses to its own monsters: hit, ac, saves, init
        self.gone = False           # left the field without fainting (bound or fled, in a double battle)
        self.facing = None          # the opponent it last targeted (double battles)
        self.last_hit_by = None

    @property
    def name(self):
        return self.mon.label()

    @property
    def alive(self):
        return self.mon.hp > 0 and not self.gone

    def has(self, s):
        return s in self.st

    def ac(self):
        m = self.mon
        a = m.ac - self.ac_pen + self.hoard + self.boost.get("ac", 0)
        if self.has("shielded"):
            a += 5
        if self.has("warded"):
            a += 2
        if self.has("guarding"):
            a += 2
        if self.has("hasted"):
            a += 2
        if self.has("slowed"):
            a -= 2
        if self.has("barkskin"):
            a = max(a, 16)
        if m.hp * 2 < m.max_hp:
            a += AB.of(m).bloodied_ac or (2 if m.trait_flag("cowardly") else 0)
        return a

    def bad_conditions(self):
        return [s for s in self.st if CONDITIONS.get(s, {}).get("bad")]


# techniques that act on the user rather than a foe, and save techniques that sweep every foe
SELF_SPECIAL = {"hibernate", "purify", "second_wind", "lay_hands", "timeshift", "mitosis"}
AREA_SPREAD = 0.75          # an area technique that catches two foes deals 75% to each


PARTNER_ONLY = {"help", "guard"}       # flags of the double-battle actions aimed at your partner
SUPPORT = ("help", "guard")            # every monster can use these while its partner stands


def targets_foe(t):
    if t.kind in ("heal", "temphp", "buff"):
        return False
    return not (t.kind == "special" and (SELF_SPECIAL | PARTNER_ONLY) & set(t.flags))


def targets_ally(t):
    """Techniques you can aim at your partner in a double battle (heals, Help, Guard...)."""
    return t.kind in ("heal", "temphp") or bool(({"lay_hands", "purify"} | PARTNER_ONLY) & set(t.flags))


def partner_only(t):
    return bool(PARTNER_ONLY & set(t.flags))


def is_area(t):
    return t.kind == "save" and "area" in t.flags


class Battle:
    """kind: 'wild', 'boss' or 'trainer'. double=True puts two monsters on each side."""

    def __init__(self, game, foes, kind="wild", trainer=None, ambush=False, double=False):
        self.game = game
        self.player = game.player
        self.ui = game.ui
        self.kind = kind
        self.trainer = trainer      # dict(name, title, reward)
        self.foe_list = list(foes)
        self.double = bool(double) and len(self.foe_list) >= 2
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
        self.bound_all = []         # every monster bound this battle (a double battle can bind two)
        self.spread = 1.0
        from . import modes as MD
        diff = MD.difficulty(self.player)
        self.dmg_taken = diff["dmg_taken"]      # difficulty: scales damage to your monsters
        self.diff_dc = diff["bind_dc"]
        self.oathbound = MD.no_bind(game)
        self.summoner_used = False  # double battles: one summoner action per round
        self._ai = self._fi = 0     # which of your monsters is acting, and which foe the summoner targets
        self.taken = {}             # double battles: how many attacks are aimed at each combatant this round
        self.struck = set()         # (id(attacker), id(target)) for every hit this round, for Pack Tactics
        self.guards = {}            # id(combatant) -> the partner standing guard over it
        self.scattered = False      # a guardian's minions flee once it falls
        self.last_stand_used = False
        fl = game.floor if game.mode == "dungeon" else None
        self.blood_moon = bool(fl is not None and fl.has("blood_moon"))
        if self.blood_moon:
            self.FRENZY_ROUND = 6
        lead = self.player.first_healthy()
        p = self.player
        self.boost = dict(hit=p.perk("mon_hit"), ac=p.perk("mon_ac"), saves=p.perk("mon_saves"),
                          init=p.perk("mon_init"))
        pw = p.power()
        self.power_left = (1 + p.perk("power_uses")) if pw else 0
        self.glyph = 0              # Binding Glyph bonus to binding DC
        leads = [lead]
        if self.double:
            second = next((m for m in p.party if m.hp > 0 and m is not lead), None)
            if second is not None:
                leads.append(second)
        self.allies = [self.ally_combatant(m) for m in leads]
        self.foes = [Combatant(m, "foe") for m in self.foe_list[:2 if self.double else 1]]
        for m in leads:
            self.participants.add(m.uid)

    # the acting monster on your side, and the foe your summoner actions aim at
    @property
    def ally(self):
        return self.allies[min(self._ai, len(self.allies) - 1)]

    @ally.setter
    def ally(self, c):
        self.allies[min(self._ai, len(self.allies) - 1)] = c

    @property
    def foe(self):
        return self.foes[min(self._fi, len(self.foes) - 1)]

    @foe.setter
    def foe(self, c):
        self.foes[min(self._fi, len(self.foes) - 1)] = c

    def enemies(self, c):
        return self.foes if c.side == "ally" else self.allies

    def combatant_of(self, m):
        for c in self.allies + self.foes:
            if c.mon is m:
                return c
        return None

    def side_of(self, c):
        return self.allies if c.side == "ally" else self.foes

    def partners(self, c):
        """The monsters standing beside c (in a double battle, at most one)."""
        return [x for x in self.side_of(c) if x is not c and x.alive]

    def partner(self, c):
        ps = self.partners(c)
        return ps[0] if ps else None

    def is_partner(self, c, x):
        return x is not None and x is not c and x.alive and any(x is y for y in self.side_of(c))

    def target_ref(self, c):
        """A plain reference to a combatant, for an action: a foe index, or ("ally", index)."""
        for i, x in enumerate(self.foes):
            if x is c:
                return i
        for i, x in enumerate(self.allies):
            if x is c:
                return ("ally", i)
        return None

    def from_ref(self, ref):
        if ref is None:
            return None
        if isinstance(ref, (tuple, list)):
            return self.allies[ref[1]] if ref[1] < len(self.allies) else None
        return self.foes[ref]

    def tech_options(self, c):
        """Techniques c can pick this turn: its own with uses left, Help and Guard beside a partner, Struggle."""
        m = c.mon
        return [t for t in m.battle_techs() if m.has_uses(t)] + (list(SUPPORT) if self.double and self.partners(c) else []) + \
            ["struggle"]

    def on_field(self, m):
        return any(c.mon is m and c.alive for c in self.allies)

    def focus_alive_foe(self):
        """Point summoner actions at a foe that is still standing."""
        if not self.foe.alive:
            for i, c in enumerate(self.foes):
                if c.alive:
                    self._fi = i
                    return

    def reserve(self):
        """A rival's monsters that haven't been sent out yet, or a guardian's minions waiting to step in."""
        if self.kind not in ("trainer", "boss") or self.scattered:
            return []
        out = [c.mon for c in self.foes]
        return [m for m in self.foe_list if m.hp > 0 and not any(m is x for x in out)]

    def is_guardian(self, m):
        return self.kind == "boss" and m is self.foe_list[0]

    def scatter(self):
        """The guardian is down: its minions flee, and none come to replace them."""
        self.scattered = True
        for x in self.foes:
            if x.alive:
                x.gone = x.handled = True
                self.msg("With its master fallen, %s flees into the dark!" % x.name)

    def ally_combatant(self, m):
        c = Combatant(m, "ally")
        c.boost = {k: v for k, v in self.boost.items() if v}
        return c

    # ------------------------------------------------------------------ messages
    def msg(self, text):
        self.log.append(text)
        self.ui.battle_msg(self, text)

    def pause(self):
        self.ui.battle_pause(self)

    def other(self, c):
        """The opponent c is facing: the one it last targeted, or the first still standing."""
        es = self.enemies(c)
        f = c.facing
        if f is not None and f.alive and any(f is e for e in es):
            return f
        for e in es:
            if e.alive:
                return e
        return es[0]

    # ------------------------------------------------------------------ main loop
    def run(self):
        if self.double:
            self.run_intro_double()
        else:
            self.run_intro()
        while self.result is None:
            self.round += 1
            self.play_round()
            if self.result is None and self.round >= 40:
                if self.kind == "wild":
                    self.msg("%s %s interest and slink%s away." % (
                        " and ".join(f.name for f in self.foes if f.alive) or self.foe.name,
                        *(("lose", "") if sum(f.alive for f in self.foes) > 1 else ("loses", "s"))))
                    self.result = "foe_fled"
                else:
                    self.msg("Both sides are exhausted. %s calls it a draw." % (
                        self.trainer["name"] if self.trainer else "The guardian"))
                    self.result = "fled"
        return self.result

    def run_intro_double(self):
        fs = [c.mon for c in self.foes]
        names = " and ".join("%s (Lv %d)" % (m.label(), m.level) for m in fs)
        if self.kind == "trainer":
            self.msg("{yellow}%s{/} wants to battle!" % self.trainer["name"])
            self.msg("%s sends out %s! {cyan}It's a double battle!{/}" % (self.trainer["name"], names))
        elif self.kind == "boss":
            g = fs[0]
            self.msg("{red}A guardian of the depths blocks the way!{/}")
            self.msg("%s (Lv %d) attacks, and %s (Lv %d) fights at its side!" % (g.label(), g.level, fs[1].label(),
                                                                                fs[1].level))
            if self.reserve():
                self.msg("{gray}(More of its minions lurk nearby. Bring the guardian down and they scatter.){/}")
        else:
            self.msg("A pack of wild monsters! %s {cyan}come at you together!{/}" % names)
            for m in fs:
                if m.gleaming:
                    self.msg("{yellow}* %s is Gleaming! Its hide glitters with strange light. *{/}" % m.label())
        for m in fs:
            self.game.see(m)
        self.msg("Go, %s!" % " and ".join(c.name for c in self.allies))
        if len(self.allies) < 2:
            self.msg("{gray}(You have only one monster able to fight.){/}")
        for c in self.allies + self.foes:
            self.enter(c, first=True)
        self.pause()

    def run_intro(self):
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
        if self.ambush and AB.of(self.foe.mon).ambusher:
            if AB.of(self.ally.mon).spots_ambush:
                self.msg("%s's keen senses spot the ambush!" % self.ally.name)
            else:
                self.foe.ambush = True
                self.msg("{red}It was lying in wait! %s gets the jump on you!{/}" % self.foe.name)
        self.pause()

    def enter(self, c, first=False):
        c.init = d20()[0] + c.mon.init_bonus + c.boost.get("init", 0)
        c.entered_round = self.round
        if self.martyr.pop(c.side, False) and c.alive:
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
        AB.of(c.mon).on_enter(self, c)

    FRENZY_ROUND = 10

    def frenzy_mult(self):
        """Long fights escalate: from round 10 every hit deals 15% more per round, for both sides."""
        return 1.0 + 0.15 * max(0, self.round - self.FRENZY_ROUND + 1)

    def play_round(self):
        """One round, for single and double battles alike.

        Each of your monsters picks a technique and a target, or gives its turn to you so you can act as
        summoner (once per round). The foes choose, your summoner actions resolve, then every monster
        takes its turn in speed order. A monster that gave its turn to you still has its start and end of
        turn (burning, regeneration, conditions wearing off), and a monster sent in mid-round waits for
        the next one."""
        if self.round == self.FRENZY_ROUND:
            self.msg("{red}The fight drags on and both sides grow desperate!{/} "
                     "{gray}(All damage +15% per round from now on.){/}")
        self.summoner_used = False
        self.taken = {}
        self.struck = set()
        choices, summons = {}, []
        for i in range(len(self.allies)):
            a = self.allies[i]
            if not a.alive:
                continue
            self._ai = i
            self.focus_alive_foe()
            act = self.game.controller.choose_action(self)
            if act[0] != "tech" and self.summoner_used:
                act = ("tech", self.ai_choose(a, self.foe))
            if act[0] == "tech":
                choices[i] = (act[1], self.from_ref(act[2]) if len(act) > 2 else None)
            else:
                self.summoner_used = True
                summons.append((i, act))
                choices[i] = (None, None)
        foe_plans = [(f,) + self.ai_pick(f) for f in self.foes if f.alive]
        for i, act in summons:
            self._ai = i
            self.summoner_action(act)
            if self.result:
                return
        if self.kind == "wild":
            for f in self.foes:
                if f.alive and f.mon.has("skittish") and self.round >= 1 and chance(0.4) and \
                        not any(f.has(c) for c in INCAP | {"restrained"}):
                    self.msg("%s bolts for the shadows!" % f.name)
                    self.pause()
                    f.gone = f.handled = True
            if self.field_cleared():
                return
        # your side acts with whoever holds each place now (a switch-in takes its place's turn)
        plans = [(self.allies[i], tid, tgt) for i, (tid, tgt) in sorted(choices.items())] + foe_plans
        plans.sort(key=lambda p: self.speed_key(p[0], p[1]), reverse=True)
        for c, tid, tgt in plans:
            if self.result or not c.alive:
                continue
            es = [e for e in self.enemies(c) if e.alive]
            if not es:
                continue
            if tid is None:
                tgt = self.other(c)
            elif tgt is not None and tgt.side == c.side:
                if not (tgt.alive and any(tgt is x for x in self.side_of(c))):
                    tgt = c                  # the partner it meant to help is gone: heals land on itself
            elif tgt is None or not tgt.alive or not any(tgt is e for e in es):
                t = TQ.get(tid)
                tgt = self.best_target(c, t) if targets_foe(t) else self.other(c)
            if c.side == "ally":
                self._ai = next((i for i, x in enumerate(self.allies) if x is c), self._ai)
            self.take_turn(c, tgt, tid)
            self.check_faints()
            self.pause()
            if self.result:
                return

    def field_cleared(self):
        """Double battles: end the fight once no foe is left standing (fainted, bound or fled)."""
        if any(f.alive for f in self.foes) or self.reserve():
            return False
        if self.defeated:
            self.result = "win"
        elif self.bound_all:
            self.result = "bound"
        else:
            self.result = "foe_fled"
        return True

    def best_target(self, c, t):
        es = [e for e in self.enemies(c) if e.alive]
        if len(es) <= 1:
            return es[0] if es else self.other(c)
        return max(es, key=lambda e: (self.score_tech(c, e, t), -e.mon.hp))

    FOCUS_WOUNDED = 0.5     # up to +50% for a target at low HP
    FOCUS_GANG = 0.25       # +25% for joining an attack a partner already aimed at that target

    def focus(self, target):
        """Double battles: how much more an attack on `target` is worth, so monsters finish off the wounded
        and gang up instead of spreading their damage."""
        m = target.mon
        return (1 + self.FOCUS_WOUNDED * (1 - m.hp / max(1, m.max_hp))) * \
            (1 + self.FOCUS_GANG * min(1, self.taken.get(id(target), 0)))

    def ai_pick(self, me):
        """(technique id, target) for a monster in a double battle."""
        es = [e for e in self.enemies(me) if e.alive]
        pa = self.partner(me)
        if not es or (len(es) == 1 and pa is None):
            tgt = es[0] if es else self.other(me)
            return self.ai_choose(me, tgt), tgt
        best, best_s = None, -1e9
        options = self.tech_options(me)
        for tid in options:
            t = TQ.get(tid)
            if me.has("goaded") and not t.damaging:
                continue
            if partner_only(t):
                cands = [(self.score_support(me, pa, t), pa)]
            elif targets_ally(t) and pa is not None:
                cands = [(self.score_tech(me, es[0], t, ally=x), x) for x in (me, pa)]
            elif is_area(t):
                cands = [(sum(self.score_tech(me, e, t) for e in es) * AREA_SPREAD, es[0])]
            elif targets_foe(t):
                cands = [(self.score_tech(me, e, t) * (self.focus(e) if t.damaging else 1), e) for e in es]
            else:
                cands = [(self.score_tech(me, es[0], t), es[0])]
            for sc, e in cands:
                sc *= 0.8 + 0.4 * RNG.random()
                if tid == "struggle":
                    sc = min(sc, 0.5)
                if sc > best_s:
                    best, best_s = (tid, e), sc
        best = best or (options[0], es[0])
        if TQ.get(best[0]).damaging:
            self.taken[id(best[1])] = self.taken.get(id(best[1]), 0) + 1
        return best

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
        if self.sovereign_blocks():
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

    # ------------------------------------------------------------------ turns
    def take_turn(self, actor, target, tid):
        actor.turns += 1
        if target is not None and target.side != actor.side:
            actor.facing = target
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
            c = [c for c in INCAP_ORDER if actor.has(c)][0]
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
        if o.alive:
            AB.of(o.mon).opponent_turn_start(self, o, c)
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
        hook = AB.of(m)
        heal = hook.regen(self, c)
        c.took_fire_acid = False
        if heal and m.hp < m.max_hp:
            self.heal(c, heal, "regenerates")
        hook.turn_start(self, c)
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
        c = self.combatant_of(m) if self.double else None
        return 8 + m.prof + m.tmod(tech) + (2 if c is not None and c.has("helped") else 0)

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
        self.resolve_tech(user, target, tech)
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
        b = m.prof + m.tmod(tech) + m.hit_bonus + user.hoard + user.boost.get("hit", 0)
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
            hit = hit or sure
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
            if sure and (r == 1 or total < ac):
                head += " {cyan}(it blinks in from nowhere){/}"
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
        base = roll_dice(dice, tier, crit) + m.tmod(tech) + m.trait_sum("dmg")
        if tech.stat == "STR":
            base += AB.of(m).strength_damage(self, user, dice, crit)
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
        parts += AB.of(m).extra_damage(self, user, target, tier, crit, dtype)
        for rd in m.riders():
            parts.append((roll(2 if crit else 1, 4), rd))
        return parts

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
        return amount

    # ------------------------------------------------------------------ fainting / rewards
    def check_faints(self):
        guard = 0
        while not self.result and guard < 20:
            guard += 1
            for c in self.foes + self.allies:
                if not c.alive and not c.handled:
                    c.handled = True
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
        if f.has("skittish"):
            gold += 40 * (1 + self.game.floor_no // 2)
        if self.kind == "wild" or self.kind == "boss":
            self.gold_won += gold
            self.msg("You find {yellow}%d gold{/} among the remains." % gold)
        if self.is_guardian(f):
            self.scatter()
        nxt = self.reserve()
        if nxt:
            nf = nxt[0]
            self.pause()
            nc = Combatant(nf, "foe")
            self.foes[next(i for i, x in enumerate(self.foes) if x is c)] = nc
            if self.kind == "boss":
                self.msg("%s calls %s (Lv %d) to its side!" % (self.foe_list[0].label(), nf.label(), nf.level))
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

    # ------------------------------------------------------------------ AI
    def ai_choose(self, me, foe):
        """Pick a technique id for 'me' against 'foe'."""
        m = me.mon
        best, best_s = None, -1e9
        options = [t for t in m.battle_techs() if m.has_uses(t)] + ["struggle"]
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

    HELP_WORTH = 0.3        # Help is worth this share of the partner's best attack

    def score_support(self, me, pa, t):
        """How much Help or Guard is worth to the AI, on the same scale as score_tech."""
        if pa is None or any(pa.has(c) for c in INCAP):
            return -5
        if "help" in t.flags:
            if pa.has("helped"):
                return -5
            best = 0.0
            for x in pa.mon.techs:
                tq = TQ.get(x)
                if tq.damaging and pa.mon.has_uses(x):
                    for e in self.enemies(pa):
                        if e.alive:
                            best = max(best, self.score_tech(pa, e, tq))
            return self.HELP_WORTH * best
        m, pm = me.mon, pa.mon
        if (self.guards.get(id(pa)) is me and me.has("guarding")) or pm.hp >= pm.max_hp * 0.3 \
                or m.hp < m.max_hp * 0.6:
            return -5
        return 4 + pm.max_hp * 0.25

    def score_tech(self, me, foe, t, ally=None):
        """How much technique t is worth to `me` against `foe`, roughly in expected damage. `ally` is who a
        heal would land on (yourself unless it's your partner)."""
        m, fm = me.mon, foe.mon
        rc = ally or me             # the recipient of a heal
        rm = rc.mon
        val = 0.0
        if t.kind in ("attack", "auto") or (t.kind == "save" and t.dice) or "eye_ray" in t.flags or "prismatic" in t.flags:
            dice = t.dice or "2d8"
            avg = avg_dice(dice, m.tier) * t.hits
            dtype = t.dtype
            if "chromatic" in t.flags:
                dtype = self.best_dtype(foe, ["acid", "cold", "fire", "lightning", "poison", "thunder"])
            if t.kind == "attack":
                avg += m.tmod(t) * t.hits
                if t.extra:
                    avg += avg_dice(t.extra[0], m.tier) * t.hits
                need = foe.ac() - self.attack_bonus(me, t)
                p = max(0.05, min(0.95, (21 - need) / 20.0))
                if "autohit_if_blur" in t.flags and me.has("blurred"):
                    p = 1.0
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
            missing = rm.max_hp - rm.hp
            if rm.hp < rm.max_hp * 0.45:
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
            bad = len(rc.bad_conditions())
            missing = rm.max_hp - rm.hp
            heal = 4 * m.level if "lay_hands" in t.flags else avg_dice("1d4", m.tier)
            val = bad * (m.level + 4) + (min(missing, heal) if rm.hp < rm.max_hp * 0.5 else 0) - \
                (5 if not bad and rm.hp >= rm.max_hp * 0.5 else 0)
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
