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

    def raisable(self, m):
        """Can this dead monster be raised as undead (Nuzlocke rules)?"""
        from ..undeath import raisable
        return raisable(m)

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

    # ================================================================ short rests
    REST_TURNS = 10                 # what a short rest costs (a ritual nearby keeps chanting)
    RESTS_PER_FLOOR = 2             # as D&D allows two short rests a day
    REST_WANDERER = 0.2             # chance something finds your camp (more on a Teeming floor)

    def can_rest(self):
        """None if the party can take a short rest here, else why not."""
        if self.mode != "dungeon":
            return "You can only make camp in the Undervault."
        if self.run.get("rested", []).count(self.floor_no) >= self.RESTS_PER_FLOOR:
            return "You've already rested twice on this floor."
        if not any(m.hp > 0 and m.hp < m.max_hp and m.hit_dice_left for m in self.player.party):
            return "Nobody needs to rest (or has Hit Dice left to spend)."
        vis = self.floor.compute_fov(self.pos[0], self.pos[1], self.light_radius())
        if any(e.kind in ("monster", "boss") and not e.hidden and (e.x, e.y) in vis for e in self.floor.entities):
            return "Not with monsters in sight."
        return None

    def camp_practice(self):
        """A short rest spent practising: one monster swaps in a technique from its own list, or takes an
        infusion from essences you carry (crafting.py)."""
        from .. import crafting as CR
        p = self.player
        ui = self.ui
        mons = [m for m in p.party if not m.dead]
        k = ui.choose_monster("Who practises?", mons)
        if k is None:
            return
        m = mons[k]
        techs = [t for t in dict.fromkeys(m.learnable_upto()) if t not in m.techs]
        ready = [iid for iid, why in CR.infusion_options(m, p) if why is None]
        j = ui.choose("%s practises..." % m.name, ["Swap in a technique from its own list (%d)" % len(techs),
                                                   "Take an infusion from your essences (%d ready)" % len(ready)])
        if j == 0:
            if not techs:
                ui.log("{gray}%s has nothing new to practise.{/}" % m.label())
                return
            i = ui.choose_tech("Practise which technique?", techs, m)
            if i is not None:
                m.pending_learn.append(techs[i])
                self.growth(m)
        elif j == 1:
            if not ready:
                ui.log("{gray}You don't carry the essences for any infusion %s can take.{/}" % m.label())
                return
            from ..town import infuse_menu
            infuse_menu(self, m, gold=False)

    def short_rest(self):
        """Make camp (twice a floor): each hurt monster spends Hit Dice to heal. Something may find the camp
        first. Returns True if the party rested."""
        from ..core import chance
        from .. import dungeon as DG, events as EV
        why = self.can_rest()
        if why:
            self.ui.log("{gray}%s{/}" % why)
            return False
        practise = self.ui.choose("Make camp", ["Rest: your monsters spend Hit Dice to heal",
                                                "Practise: one monster swaps in a technique, or takes an infusion"],
                                  desc=lambda i: ["Each hurt monster spends Hit Dice to heal.",
                                                  "No healing this time. One monster practises: it swaps in a "
                                                  "technique from its own list, or Ione's lessons let you graft "
                                                  "essences you carry into it (no gold at camp)."][i] +
                                  "\n\n{gray}Either way it counts as one of this floor's two rests, and something "
                                  "may find your camp.{/}")
        if practise is None:
            return False
        self.run.setdefault("rested", []).append(self.floor_no)
        self.ui.log("{cyan}You make camp and %s a while...{/}" % ("practise" if practise else "rest"))
        for _ in range(self.REST_TURNS):
            EV.ritual_tick(self)
        if chance((self.REST_WANDERER + (0.15 if self.floor.has("teeming") else 0)) *
                  (0.5 if self.field_active("lookout") else 1)):
            m = DG.floor_wild(self.floor)
            e = DG.monster_entity(m, *self.pos)
            self.ui.log("{red}Something finds your camp: %s!{/}" % m.label())
            self.floor.entities.append(e)
            self.encounter(e)
            if self.mode != "dungeon" or not self.player.first_healthy():
                return False
            if e in self.floor.entities:
                self.floor.entities.remove(e)
        if practise:
            self.camp_practice()
            return True
        for m in self.player.party:
            spent = gained = 0
            mend = 1.5 if self.field_active("mender") else 1
            while m.hp > 0 and m.hit_dice_left and m.max_hp - m.hp >= m.hit_die // 2:
                g = m.spend_hit_die()
                if mend > 1:                    # (a mender at camp: each Hit Die heals half as much again)
                    extra = min(m.max_hp - m.hp, g // 2)
                    m.hp += extra
                    g += extra
                gained += g
                spent += 1
            if spent:
                self.ui.log("%s spends %d Hit %s and recovers {green}%d HP{/} {gray}(%d left){/}." % (
                    m.label(), spent, "Die" if spent == 1 else "Dice", gained, m.hit_dice_left))
        return True
