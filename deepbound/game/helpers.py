"""Small helpers: field skills, light, gold, XP."""
from .. import modes as MD
from ..core import GLEAM_ODDS


class HelpersMixin:
    # ================================================================ helpers
    def gleam_odds(self, floor=None):
        """1-in-N odds of a Gleaming monster, on the given floor (default: the current one)."""
        o = GLEAM_ODDS
        if self.player.has_key("gleamcharm"):
            o //= 2
        floor = floor or (self.floor if self.mode == "dungeon" else None)
        if floor is not None and floor.has("gleaming_vein"):
            o //= 3
        return o

    def field_active(self, skill):
        return any(m.hp > 0 and m.field == skill for m in self.player.party)

    def lead(self):
        return self.player.first_healthy()

    def light_radius(self):
        r = 5
        if self.field_active("light"):
            r += 2
        if self.floor and self.floor.torch:
            r += 2
        r = max(2, r + self.player.perk("light"))
        if self.floor and self.floor.has("lightless"):
            r = max(2, r - 2)
        return r

    def gold_mult(self):
        m = 1.0
        if self.field_active("forager"):
            m += 0.3
        if self.field_active("gold_sense"):
            m += 0.6
        m += self.player.perk("gold_pct") / 100.0
        return m * MD.difficulty(self.player)["gold"]

    def gain_gold(self, amt, log=True):
        amt = int(amt * self.gold_mult())
        if self.mode == "dungeon":
            self.player.run_gold += amt
        else:
            self.player.gold += amt
        if log:
            self.ui.log("You gain {yellow}%d gold{/}." % amt)
        return amt

    def spend(self, amt):
        p = self.player
        if p.total_gold() < amt:
            return False
        take = min(p.run_gold, amt)
        p.run_gold -= take
        p.gold -= amt - take
        return True

    def see(self, mon):
        e = self.player.dex(mon.sid)
        e["seen"] = True
        if mon.gleaming:
            e["gseen"] = True

    def passive_perception(self):
        return max([m.passive_perception for m in self.player.party if m.hp > 0] + [10]) + self.player.perk("perception")
