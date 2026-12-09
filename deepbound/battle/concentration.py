"""Concentration: some lasting spells (flag "concentration") hold only while their caster keeps its focus.

A caster keeps one such spell going at a time. When it takes damage it makes a CON save (DC 10, or half the
damage if that's more); failing, fainting or leaving the field ends the spell, and the conditions it laid
lift at once.
"""


class ConcentrationMixin:
    def conc_start(self, user, tech, before):
        """After user cast tech: who now carries its condition (that didn't before) is held by its focus."""
        if "concentration" not in tech.flags or not tech.cond:
            return
        held = [c for c in self.allies + self.foes if c.alive and c.has(tech.cond) and id(c) not in before]
        self.conc_end(user, quiet=True, keep=held, cond=tech.cond)
        if held:
            self.conc[user.mon.uid] = dict(tech=tech.id, cond=tech.cond, held=held, caster=user)

    def conc_snapshot(self, tech):
        """Who carries tech's condition before it is cast."""
        if "concentration" not in tech.flags or not tech.cond:
            return set()
        return {id(c) for c in self.allies + self.foes if c.has(tech.cond)}

    def conc_end(self, user, quiet=False, keep=(), cond=None, why="loses concentration"):
        """End whatever user is concentrating on (keep: holders of a fresh casting of the same condition)."""
        cur = self.conc.pop(user.mon.uid, None) if user is not None else None
        if not cur:
            return
        lifted = []
        for c in cur["held"]:
            if any(c is k for k in keep) and cur["cond"] == cond:
                continue
            if c.st.pop(cur["cond"], None) is not None:
                lifted.append(c.name)
        if lifted and not quiet:
            from .. import techniques as TQ
            self.msg("  {yellow}%s %s: %s ends{/} (%s)." % (user.name, why, TQ.get(cur["tech"]).name,
                                                         ", ".join(lifted)))

    def conc_check(self, tgt, amount):
        """tgt took damage: if it is concentrating, it must hold its focus."""
        if amount <= 0 or tgt.mon.uid not in self.conc:
            return
        if not tgt.alive:
            self.conc_end(tgt, why="falls")
            return
        if not self.saving_throw(tgt, "CON", max(10, amount // 2)):
            self.conc_end(tgt)

    def conc_tidy(self):
        """Casters that left the field (switched out, fled, fainted) drop their spells."""
        for uid, cur in list(self.conc.items()):
            c = cur["caster"]
            if not c.alive or c.mon.uid != uid:
                self.conc.pop(uid, None)
                for h in cur["held"]:
                    h.st.pop(cur["cond"], None)
