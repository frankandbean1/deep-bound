"""Reactions: once a round, a monster may react to an attack that would hit it.

Shield: a monster that knows the Shield spell, and has a use of it left, casts it as the blow lands: +5 AC
against that attack (a hit by less than 5 becomes a miss). Parry: a trained fighter (species reactions =
["parry"], from its Monster Manual Parry) turns a melee blow aside: +3 AC against it. Deflect (psionic
defense, uncanny dodge, protective magic...): +3 AC against any attack. A critical hit can't be turned aside.
"""
from .. import techniques as TQ

SHIELD_AC = 5
PARRY_AC = 3


class ReactionsMixin:
    def react(self, target, tech, total, ac):
        """target is about to be hit by an attack roll of total against ac. Returns the AC bonus a reaction
        gave (0 if none), having spent the reaction (and a use of Shield)."""
        if target.reacted or not target.alive:
            return 0
        m = target.mon
        if any(target.has(c) for c in ("stunned", "paralyzed", "asleep", "petrified")):
            return 0
        need = total - ac + 1                   # how much AC it would take to make this a miss
        if "shield" in m.techs and m.has_uses("shield") and need <= SHIELD_AC:
            target.reacted = True
            self.consume(m, TQ.get("shield"))
            self.msg("  {cyan}%s throws up a Shield!{/} (+%d AC)" % (target.name, SHIELD_AC))
            return SHIELD_AC
        rx = m.sp.get("reactions", [])
        if (("parry" in rx and tech.melee) or "deflect" in rx) and need <= PARRY_AC:
            target.reacted = True
            self.msg("  {cyan}%s %s!{/} (+%d AC)" % (target.name, "parries" if "parry" in rx and tech.melee
                                                      else "turns the blow aside", PARRY_AC))
            return PARRY_AC
        return 0

    def reactions_reset(self):
        for c in self.allies + self.foes:
            c.reacted = False
