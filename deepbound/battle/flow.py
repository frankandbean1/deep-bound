"""Messages and the main loop: rounds, who acts when, the intros."""
from ..core import RNG, d20, chance
from ..conditions import CONDITIONS, INCAP
from .. import techniques as TQ
from .. import abilities as AB
from .common import _rc
from .targeting import AREA_SPREAD, targets_foe, targets_ally, partner_only, is_area


class FlowMixin:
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
        if self.first_strike == "foe":
            for c in self.foes:
                c.ambush = True
            self.msg("{red}They fall on you before you're ready: their side strikes first!{/}")
        elif self.first_strike:
            for c in self.allies:
                c.ambush = True
            self.msg("{green}You catch them unawares: your side strikes first!{/}")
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
            if g.surname:
                self.msg("{yellow}%s{/} {gray}(%s){/}" % (g.full_name, g.kind_name))
            self.msg("%s (Lv %d) attacks, and %s (Lv %d) fights at its side!" % (g.label(), g.level, fs[1].label(),
                                                                                fs[1].level))
            if self.reserve():
                self.msg("{gray}(More of its minions lurk nearby. Bring the guardian down and they scatter.){/}")
        elif self.band:
            lead = self.foe_list[0]
            self.msg("{red}A war band%s!{/} %s (Lv %d) leads %d more into battle." % (
                ": %s" % self.band_name if self.band_name else "", lead.full_label(), lead.level,
                len(self.foe_list) - 1))
            self.msg("%s (Lv %d) fights at its side!" % (fs[1].full_label(), fs[1].level))
            if self.reserve():
                self.msg("{gray}(%d more wait to step in. Bring the leader down and the band breaks.){/}" %
                         len(self.reserve()))
            for m in fs:
                if m.gleaming:
                    self.msg("{yellow}* %s is Gleaming! Its hide glitters with strange light. *{/}" % m.label())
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
            if f.surname:
                self.msg("{yellow}%s{/} {gray}(%s){/}" % (f.full_name, f.kind_name))
            self.msg("%s (Lv %d) attacks!" % (f.full_label(), f.level))
        elif f.name != f.sp["name"]:
            self.msg("%s (Lv %d, {%s}%s{/}) appears!" % (f.full_label(), f.level, _rc(f.rarity), f.rarity))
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
        self.reactions_reset()
        self.taken = {}
        self.struck = set()
        choices, summons = {}, []
        order = [i for i in range(len(self.allies)) if self.allies[i].alive]
        k = 0
        while k < len(order):
            i = order[k]
            a = self.allies[i]
            self._ai = i
            self.undo_name = self.allies[order[k - 1]].name if k > 0 else ""    # (who "back" would re-choose)
            self.focus_alive_foe()
            act = self.game.controller.choose_action(self)
            if act[0] == "back":                # (double battles: re-choose the previous monster's move)
                if k > 0:
                    k -= 1
                    prev = order[k]
                    if choices.pop(prev, None) == (None, None):
                        summons = [s for s in summons if s[0] != prev]
                        self.summoner_used = False
                continue
            if act[0] != "tech" and self.summoner_used:
                act = ("tech", self.ai_choose(a, self.foe))
            if act[0] == "tech":
                choices[i] = (act[1], self.from_ref(act[2]) if len(act) > 2 else None)
            else:
                self.summoner_used = True
                summons.append((i, act))
                choices[i] = (None, None)
            k += 1
        self.undo_name = ""
        foe_plans = [(f,) + self.ai_pick(f) for f in self.foes if f.alive]
        for i, act in summons:
            self._ai = i
            self.summoner_action(act)
            if self.result:
                return
        if self.kind == "boss":                 # the lair acts first: initiative count 20
            self.lair_action()
            self.pause()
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
        self.conc_tidy()
        self.death_saves_round()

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
