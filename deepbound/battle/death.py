"""Nuzlocke rules: dying monsters roll death saves at the end of every round (see modes.RULES)."""
from ..core import d20
from .. import modes as MD


def death_save(m, say):
    """One death save for a dying monster: 10+ succeeds, a natural 1 fails twice, a natural 20 wakes it with
    1 HP. Three successes: stable. Three failures: dead. say(text) reports it."""
    r = d20()[0]
    if r == 20:
        m.hp = 1
        m.reset_death()
        say("  {green}%s's eyes snap open: a natural 20! It's back up with 1 HP.{/}" % m.name)
        return
    if r >= 10:
        m.death_succ += 1
    else:
        m.death_fail += 2 if r == 1 else 1
    marks = "{green}%s{/}{red}%s{/}" % ("*" * m.death_succ, "x" * min(3, m.death_fail))
    say("  %s's death save: %d %s  %s" % (m.name, r, "{green}holds{/}" if r >= 10 else "{red}slips{/}", marks))
    if m.death_fail >= 3:
        m.dead = True
        say("{red}%s has died.{/}" % m.name)
    elif m.death_succ >= 3:
        m.stable = True
        say("{cyan}%s is stable: unconscious, but no longer dying.{/}" % m.name)


class DeathMixin:
    def death_saves_round(self):
        """End of the round: each of your dying monsters rolls a death save."""
        if not MD.nuzlocke(self.player) or MD.is_daily(self.game):     # (Pell's loaners never die)
            return
        for m in self.player.party:
            if m.dying:
                death_save(m, self.msg)
