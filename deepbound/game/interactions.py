"""Walking into things: monsters, chests, people, fountains, shrines, waystones."""
from .. import game as G           # (the package: its save folder can be changed from outside)
from ..core import RNG, d20, roll, chance, MAX_FLOOR
from .. import items as IT
from .. import dungeon as DG


class InteractionsMixin:
    # ================================================================ interactions
    def team_danger(self):
        """A few words on how bad things are if the team is badly hurt (under a third of its health, or
        only one monster standing and that one hurt), else None."""
        p = self.player
        if not p.party:
            return None
        frac = sum(max(0, m.hp) for m in p.party) / max(1, sum(m.max_hp for m in p.party))
        alive = [m for m in p.party if m.hp > 0]
        last = len(p.party) > 1 and len(alive) == 1 and alive[0].hp < alive[0].max_hp * 0.5
        if frac < G.DANGER_HP or last:
            return "%d%% health, %d of %d standing" % (round(100 * frac), len(alive), len(p.party))
        return None

    def bump(self, e):
        """Walk into something. Returns False if you thought better of it (nothing happens, no turn passes)."""
        k = e.kind
        if k in ("monster", "boss"):
            danger = self.team_danger()
            if danger and not self.ui.confirm("Your team is badly hurt (%s). Fight %s anyway?" % (
                    danger, "the guardian" if k == "boss" else "the %s" % e.mon.name)):
                self.ui.log("{yellow}You back away.{/} Heal up (i), or head home before the next fight.")
                return False
            self.encounter(e)
        elif k == "chest":
            self.open_chest(e)
        elif k == "npc":
            from .. import events
            events.npc(self, e)
        elif k == "fountain":
            from .. import events
            events.fountain(self, e)
        elif k == "shrine":
            from .. import events
            events.shrine(self, e)
        elif k == "waystone":
            from .. import events
            events.waystone(self, e)
        elif k == "cage":
            from .. import events
            events.cage(self, e)

    def open_chest(self, e):
        p = self.player
        if e.data.get("locked"):
            if self.field_active("lockpick"):
                picker = [m for m in p.party if m.hp > 0 and m.field == "lockpick"][0]
                self.ui.log("%s fiddles with the lock... {green}click!{/}" % picker.label())
            elif p.count("skeleton_key"):
                if not self.ui.confirm("The chest is locked. Use a Skeleton Key?"):
                    return
                p.take_item("skeleton_key")
            else:
                lead = self.lead()
                if not self.ui.confirm("The chest is locked. Have %s force it open? (STR check DC 15)" % lead.name):
                    return
                r = d20()[0]
                tot = r + lead.mod("STR") + (lead.prof if lead.score("STR") >= 14 else 0)
                if tot >= 15:
                    self.ui.log("%s smashes the lock! {gray}[STR %d vs DC 15]{/}" % (lead.label(), tot))
                else:
                    self.ui.log("{red}The lock holds, and the noise echoes...{/} {gray}[STR %d vs DC 15]{/}" % tot)
                    self.alarm(e.x, e.y)
                    return
        self.floor.entities.remove(e)
        p.stats["chests"] = p.stats.get("chests", 0) + 1
        depth = self.floor_no
        g = RNG.randint(10, 30) * (1 + depth // 2)
        got = [DG.roll_loot(depth)]
        if chance(0.5) or e.data.get("locked"):
            got.append(DG.roll_loot(depth))
        if self.field_active("scavenger"):
            got.append(DG.roll_loot(depth))
        for iid in got:
            p.add_item(iid)
        amt = self.gain_gold(g, log=False)
        self.ui.log("You open the chest: {yellow}%d gold{/}, %s." % (
            amt, ", ".join("{cyan}%s{/}" % IT.name(i) for i in got)))

    def alarm(self, x, y):
        f = self.floor
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            nx, ny = x + dx, y + dy
            if f.walkable(nx, ny) and not f.entity_at(nx, ny) and (nx, ny) != self.pos:
                mon = DG.floor_wild(f, False, self.gleam_odds())
                f.entities.append(DG.monster_entity(mon, nx, ny))
                self.ui.log("A wild %s comes to investigate!" % mon.label())
                return

    def trigger_trap(self, e):
        p = self.player
        lead = self.lead()
        kind = e.data["trap"]
        dc = e.data["dc"]
        e.hidden = False
        self.floor.entities.remove(e)
        tier = 1 + self.floor_no // 6
        if kind in ("dart", "fire"):
            sv = lead.save_bonus("DEX")
            r = d20()[0] + sv
            dmg = roll(2 * tier, 4 if kind == "dart" else 6)
            dt = "piercing" if kind == "dart" else "fire"
            if dt in lead.immunes:
                dmg = 0
            elif dt in lead.resists:
                dmg //= 2
            if r >= dc:
                dmg //= 2
            lead.hp = max(1, lead.hp - dmg)
            self.ui.log("{red}A %s trap!{/} %s takes %d %s damage. {gray}[DEX save %d vs DC %d]{/}" % (
                "dart" if kind == "dart" else "fire", lead.label(), dmg, dt, r, dc))
        elif kind == "net":
            self.ui.log("{red}A net drops on you!{/} You struggle free, but nearby monsters close in.")
            for _ in range(3):
                self.move_monsters()
                if self.mode != "dungeon":
                    return
        elif kind == "alarm":
            self.ui.log("{red}A tripwire rings a bell somewhere!{/}")
            self.alarm(*self.pos)
        elif kind == "pit":
            dmg = roll(tier, 6)
            for m in p.party:
                if m.hp > 0:
                    m.hp = max(1, m.hp - dmg)
            if self.floor_no >= MAX_FLOOR or self.floor.boss_alive:
                self.ui.log("{red}You fall into a shallow pit!{/} The party takes %d damage climbing out." % dmg)
            else:
                self.ui.dialog("Trapdoor!", "{red}The floor gives way!{/} You tumble down to the next floor. "
                                            "Each monster takes %d damage." % dmg)
                self.go_to_floor(self.floor_no + 1)
