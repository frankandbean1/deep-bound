"""A monster's turn: start and end of turn effects."""
from ..core import roll, chance
from ..conditions import CONDITIONS, INCAP, INCAP_ORDER, START_OF_TURN_EXPIRE, cond_label, cond_color
from .. import techniques as TQ
from .. import abilities as AB


class TurnsMixin:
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
