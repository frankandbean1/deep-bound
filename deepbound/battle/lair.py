"""Guardian lairs: once a round, before anyone moves, the guardian's lair acts (data: traits.toml lairs)."""
from ..core import RNG, roll
from ..traits import LAIRS


class LairMixin:
    def lair(self):
        """The lair of the guardian this battle is against, or None."""
        if self.kind != "boss" or not self.foe_list:
            return None
        return LAIRS.get(self.foe_list[0].sid)

    def lair_action(self):
        """The lair acts, while its guardian still stands."""
        lair = self.lair()
        boss = next((c for c in self.foes if c.mon is self.foe_list[0]), None)
        if lair is None or boss is None or not boss.alive:
            return
        acts = lair["actions"]
        choices = [i for i in range(len(acts)) if i != getattr(self, "_lair_last", None)] or [0]
        i = RNG.choice(choices)
        self._lair_last = i
        a = acts[i]
        self.msg("{magenta}%s:{/} %s" % (lair["name"], a["text"]))
        dc = 9 + boss.mon.prof
        tier = 1 + self.game.floor_no // 10
        mine = [c for c in self.allies if c.alive]
        targets = mine if a.get("target", "all") == "all" else ([RNG.choice(mine)] if mine else [])
        kind = a["kind"]
        if kind == "damage":
            n, s = a["dice"].split("d")
            for c in targets:
                dmg = roll(int(n) * tier, int(s))
                if a.get("save") and self.saving_throw(c, a["save"], dc, dmg=dmg):
                    dmg = dmg // 2 if a.get("half") else 0
                self.deal_damage(None, c, dmg, a["dtype"])
        elif kind == "cond":
            for c in targets:
                if not a.get("save") or not self.saving_throw(c, a["save"], dc, cond=a["cond"]):
                    self.apply_cond(c, a["cond"], a.get("dur", 1), dc, a.get("save"))
        elif kind == "mend":
            self.heal(boss, boss.mon.max_hp * a.get("pct", 8) // 100, verb="draws back")
        elif kind == "boon":
            for c in self.foes:
                if c.alive:
                    self.apply_cond(c, a["cond"], a.get("dur", 2), 0, None)
        self.check_faints()
