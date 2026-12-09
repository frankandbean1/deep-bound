"""Town and runs: starting a trip, floors, going home, wipes."""
from .. import hiring as HR
from .. import modes as MD
from .. import replay as RP
from ..core import RNG, chance, MAX_FLOOR
from .. import species as SP
from .. import items as IT
from .. import dungeon as DG
from .. import quests as QS
from .. import history as HI
from .. import milestones as MS
from .. import travel as TR
from ..monster import generate


class RunsMixin:
    # ================================================================ town
    def enter_town(self):
        self.mode = "town"
        self.floor = None
        self.floor_no = 0
        self.pos = self.town.spawn
        self.run = {}

    # ================================================================ runs
    def start_run(self, start_floor, challenges=(), daily=None):
        p = self.player
        p.flags.pop("boons", None)              # (boons last one trip)
        if daily:
            start_floor = 1
        elif not p.first_healthy():
            self.ui.dialog("Ollo", "None of your party can fight! Visit Maren at the shrine, or swap monsters at my Menagerie.")
            return False
        rec = RP.begin(self, dict(start_floor=start_floor, challenges=list(challenges), daily=daily))
        p.runs += 1
        p.run_gold = 0
        self.run = dict(start_floor=start_floor, lure=0, ward=0, found=0, defeated=0, bound=0)
        if rec is not None:
            self.run["replay"] = rec
        MD.begin(self, challenges, daily)
        self.mode = "dungeon"
        self.ui.log("{cyan}You climb down the old well into the Undervault...{/}")
        if daily:
            self.ui.log("{cyan}Daily Delve %s:{/} Pell lends you %s." % (
                daily, ", ".join(m.name for m in p.party)))
        if self.run["challenges"]:
            self.ui.log("{magenta}Challenges:{/} %s" % MD.summary(self.run["challenges"]))
        self.go_to_floor(start_floor)
        return True

    HUNT_CHANCE = 0.25          # a hostile faction that roams this floor tracks you down

    def hunted(self, depth):
        """A faction that hates you may send a band after you as you arrive."""
        from .. import reputation as REP
        f = self.floor
        if f.boss_alive or depth % 5 == 0:
            return
        here = {fid for fid, _ in DG.band_table(depth)}
        for fid in REP.hostile(self.player):
            if fid not in here or not chance(self.HUNT_CHANCE):
                continue
            band = DG.roll_band(depth, faction=fid)
            sx, sy = f.start
            spots = [(x, y) for y in range(len(f.tiles)) for x in range(len(f.tiles[0]))
                     if f.walkable(x, y) and 5 <= max(abs(x - sx), abs(y - sy)) <= 9 and not f.entity_at(x, y)]
            if not band or not spots:
                return
            e = DG.monster_entity(band[0], *RNG.choice(spots))
            e.data["band"], e.data["band_name"], e.data["hunting"] = band[1], band[2], True
            f.entities.append(e)
            self.ui.log("{red}Boots on stone, close behind: %s have tracked you down. They're hunting you.{/}"
                        % band[2])
            return

    def go_to_floor(self, depth):
        p = self.player
        self.floor_no = depth
        from .. import reputation as REP
        DG.FACTION_WEIGHT = {} if MD.is_daily(self) else REP.weights(p)
        if MD.is_daily(self):
            with MD.seeded(MD.floor_seed(self, depth)):
                self.floor = DG.generate_floor(depth, self)
        else:
            self.floor = DG.generate_floor(depth, self)
        DG.FACTION_WEIGHT = {}
        self.pos = self.floor.start
        if not MD.is_daily(self):
            self.hunted(depth)
        if self.run is not None:
            self.run["deepest"] = max(self.run.get("deepest", 0), depth)
        known = depth < p.deepest and not MD.is_daily(self)
        record = depth > p.deepest
        if depth > p.deepest:
            p.deepest = depth
        if depth > 1:
            for m in p.party:
                if m.hp > 0:
                    self.bond_gain(m, self.BOND_PER_FLOOR * (2 if m.personality == "playful" else 1))
                    if record and m.personality == "playful":
                        self.inspire(m)
        name, color = SP.biome_for(depth)
        from ..layouts import LAYOUTS, CONDITIONS
        self.ui.log("{%s}Floor %d - %s{/} {gray}(%s){/}" % (color, depth, name, LAYOUTS[self.floor.layout][0]))
        for c in self.floor.mods:
            self.ui.log("{magenta}%s:{/} %s" % CONDITIONS[c])
        if any(e.kind == "monster" and getattr(e.mon, "stray", False) for e in self.floor.entities):
            self.ui.log("{magenta}Something that doesn't belong this close to the surface prowls this floor.{/}")
        if self.field_active("cartographer"):
            self.floor.reveal_all()
            self.ui.log("{blue}Your bat shrieks into the dark and maps the floor.{/}")
        if known:
            self.mark_way_down()
            self.ui.log("{blue}You've been deeper than this before: the way down is marked on your map. "
                        "(Press > to walk there.){/}")
        elif self.field_active("pathfinder") or p.has_perk("reveal_stairs"):
            self.mark_stairs()
            self.ui.log("{blue}Your pathfinder sniffs the air and knows the way down.{/}" if self.field_active(
                "pathfinder") else "{blue}You read the floor's lie and mark the way down on your map.{/}")
        if self.field_active("herbalist") and chance(0.5):
            herb = RNG.choice(["healing_draught", "healing_draught", "greater_draught", "antitoxin", "smelling_salts"])
            p.add_item(herb)
            self.ui.log("{green}Your herbalist gathers something useful: %s.{/}" % IT.name(herb))
        if self.field_active("gleam_sense") and any(
                e.kind == "monster" and e.mon.gleaming for e in self.floor.entities):
            self.ui.log("{yellow}Your lantern-bearer flickers wildly: something Gleaming is on this floor!{/}")
        if self.field_active("healer"):
            for m in p.party:
                if m.hp > 0:
                    m.hp = min(m.max_hp, m.hp + max(1, m.max_hp * 15 // 100))
            self.ui.log("{green}Your healer tends to the party's wounds.{/}")
        camp = p.perk("floor_heal_pct")
        if camp and depth > 1:
            for m in p.party:
                if m.hp > 0:
                    m.hp = min(m.max_hp, m.hp + max(1, m.max_hp * camp // 100))
            self.ui.log("{green}You tend the party's wounds as you go. (+%d%% HP){/}" % camp)
        if DG.is_deep_guardian_floor(depth):
            self.ui.log("{magenta}Far below the last guardian, something old waits by the stairs: %s.{/}" %
                        SP.get(DG.deep_guardian_sid(depth, p.flags.get("deep_cycle", 0)))["name"])
        elif depth in SP.BOSSES:
            self.ui.log("{red}A heavy presence fills this floor. Something guards the way down.{/}")
        QS.on_floor(self, depth)
        MS.check(self)
        self.update_fov()
        if depth > 1 and depth % 5 == 1 and depth <= MAX_FLOOR:
            self.ui.dialog("", "You enter {%s}%s{/}." % (color, name))
        self.autosave()

    def mark_stairs(self):
        """Put the stairs (and what's around them) on the map."""
        f = self.floor
        sx, sy = f.stairs
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if 0 <= sy + dy < len(f.explored) and 0 <= sx + dx < len(f.explored[0]):
                    f.explored[sy + dy][sx + dx] = True

    def mark_way_down(self):
        """Floors you've been past: put a route from where you arrive to the stairs on the map, so > walks
        straight there."""
        f = self.floor
        start, goal = tuple(f.start), tuple(f.stairs)
        for avoid in (TR._avoid(f) - {goal}, set()):     # around whatever blocks, if there's a way
            prev = {start: None}
            q = [start]
            for cur in q:
                if cur == goal:
                    break
                for dx, dy in TR.DIRS:
                    n = (cur[0] + dx, cur[1] + dy)
                    if n not in prev and n not in avoid and f.walkable(*n):
                        prev[n] = cur
                        q.append(n)
            if goal in prev:
                break
        t = goal if goal in prev else None
        while t is not None:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if f.in_bounds(t[0] + dx, t[1] + dy):
                        f.explored[t[1] + dy][t[0] + dx] = True
            t = prev[t]

    def autosave(self):
        try:
            self.save()
        except OSError:
            pass

    def update_fov(self):
        if self.mode != "dungeon":
            return
        vis = self.floor.compute_fov(self.pos[0], self.pos[1], self.light_radius())
        pp = self.passive_perception()
        trapsense = self.field_active("trapsense")
        for e in self.floor.entities:
            if e.kind == "trap" and e.hidden and (e.x, e.y) in vis:
                dist = max(abs(e.x - self.pos[0]), abs(e.y - self.pos[1]))
                if trapsense or (dist <= 2 and pp >= e.data["dc"]):
                    e.hidden = False
                    self.ui.log("{yellow}You spot a trap!{/} (%s)" % (
                        "your monster senses it" if trapsense else "passive Perception %d" % pp))

    def return_to_town(self, how="safe"):
        p = self.player
        RP.finish(self, how)
        if how == "safe":
            g = p.run_gold
            extra = int(g * MD.gold_bonus(MD.challenges(self)))
            HI.record(self, "home", g + extra)
            trip_floors = (self.run or {}).get("deepest", self.floor_no) - (self.run or {}).get("start_floor", 1) + 1
            p.gold += g + extra
            p.run_gold = 0
            QS.on_return(self)
            note = MD.finish(self, safe=True)
            self.ui.dialog("Lanternfall", "You climb back into the lantern-light of Lanternfall.\n"
                           "Banked {yellow}%d gold{/} from the run.%s%s" % (
                               g, " {magenta}+%d for your challenges.{/}" % extra if extra else "",
                               "\n\n" + note if note else ""))
            HR.settle(self, "safe")
        else:
            MD.finish(self, safe=False)
        from .. import downtime as DT, crafting as CR
        DT.on_return(self)
        CR.end_trip(p)
        self.enter_town()
        QS.refresh_offers(self, partial=True)
        if how == "safe":
            MS.check(self, "home", gold=g + extra, floors=trip_floors)
        if p.flags.pop("deep_rotate", False):
            p.flags["deep_cycle"] = p.flags.get("deep_cycle", 0) + 1
        self.autosave()

    def wipe(self):
        p = self.player
        RP.finish(self, "wipe")
        MD.drop_loaners(self)
        keep = MD.difficulty(p)["keep_items"] and not MD.is_daily(self)
        lost_items = 0 if keep else sum(p.inv.values())
        lost_gold = p.run_gold
        mule = any(m.field == "pack_mule" for m in p.party)
        if mule and lost_gold:                      # (a pack mule carries half the purse home)
            p.gold += lost_gold // 2
            lost_gold -= lost_gold // 2
        HI.record(self, "wipe", lost_gold)
        for m in p.party:
            m.hp = 0
        names = ", ".join(m.name for m in p.party)
        nuz = MD.nuzlocke(p) and not MD.is_daily(self)
        if nuz:                                     # Nuzlocke rules: the whole party dies
            cause = self.run.get("fell_to", "")
            for m in list(p.party):
                m.dead = True
                self.unequip_all(m)
                p.graveyard.append(dict(mon=m.to_dict(), floor=self.floor_no, cause=cause, trip=p.runs))
            p.stats["died"] = p.stats.get("died", 0) + len(p.party)
        else:
            p.lost.extend(p.party)
        p.party = []
        if not keep:
            p.inv = {}
        p.run_gold = 0
        p.wipes += 1
        QS.on_wipe(self)
        note = MD.finish(self, safe=False)
        if nuz and names:
            lost = "{red}Your party ({yellow}%s{/}{red}) is dead.{/} Their names go in your book of the fallen." % names
        else:
            lost = ("Your party ({yellow}%s{/}) is lost in the depths.\n\n"
                    "Captain Ysolde at the Guild can arrange a recovery... for a price." % names) if names else \
                "Pell's loaned monsters limp home to him, none the worse."
        self.ui.dialog("Defeat", "{red}Your party has fallen on floor %d.{/}\n\n"
                       "Scavengers drag you back to the surface. You lost the %d gold you carried and %d items.%s\n"
                       "%s%s" % (self.floor_no, lost_gold, lost_items,
                                 " {green}(Your pack mule hauled the other half home.){/}" if mule and lost_gold else "",
                                 lost, "\n\n" + note if note else ""))
        # move vault monsters up
        while len(p.party) < 6 and p.vault:
            p.party.append(p.vault.pop(0))
        if not p.party:
            sid = RNG.choice(["giant_rat", "kobold_warrior", "goblin_warrior", "skeleton", "wolf", "guard"])
            m = generate(sid, max(4, int(p.deepest * 0.7)), gleaming=False)
            p.party.append(m)
            p.dex(sid).update(seen=True, bound=True)
            p.add_item("clay_vessel", 5)
            p.add_item("healing_draught", 3)
            self.ui.dialog("Ollo", "Oh, you poor thing. Here, take this %s from the Menagerie, "
                                   "and Maren packed you some draughts and vessels. "
                                   "Bring it back in one piece, alright?" % m.name)
        HR.settle(self, "wipe")
        p.heal_all()
        from .. import downtime as DT, crafting as CR
        DT.on_return(self)
        CR.end_trip(p)
        self.enter_town()
        QS.refresh_offers(self, partial=True)
        self.autosave()
