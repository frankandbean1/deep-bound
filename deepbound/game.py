"""Game state: runs, exploration, events, growth, quests, saving."""
import json
import os

from . import modes as MD
from . import replay as RP
from .core import RNG, d20, roll, chance, MAX_FLOOR, GLEAM_ODDS, xp_to_next
from . import species as SP
from . import items as IT
from . import techniques as TQ
from . import dungeon as DG
from . import quests as QS
from . import saves
from . import history as HI
from . import milestones as MS
from .datafiles import active as active_packs
from . import travel as TR
from .battle import Battle
from .monster import generate
from .player import Player

SAVE_DIR = os.environ.get("DEEPBOUND_SAVE_DIR", os.path.join(os.path.expanduser("~"), ".deepbound"))
SAVE_PATH = os.path.join(SAVE_DIR, "save.json")
DANGER_HP = 0.35            # the team counts as badly hurt under this share of its health (see team_danger)
SLOTS = 3                   # save slots: 1 is save.json (as it always was), the others save2.json, save3.json


def slot_path(n):
    return SAVE_PATH if n == 1 else os.path.join(SAVE_DIR, "save%d.json" % n)


def slot_summary(n):
    """One line about the game saved in slot n, or None if the slot is empty."""
    path = slot_path(n)
    if not os.path.exists(path):
        return None
    try:
        with open(path) as fh:
            d = json.load(fh)
        p = Player.from_dict(saves.migrate(d)["player"])
    except Exception:
        return "{red}(can't be read){/}"
    where = "in the Undervault, floor %d" % d.get("floor_no", 0) if d.get("mode") == "dungeon" else "in Lanternfall"
    return "%s, Binder Rank %d, deepest floor %d, %s%s" % (
        p.name, p.rank(), p.deepest, where, "  {yellow}(won){/}" if p.flags.get("victory") else "")


class Game:
    def __init__(self, ui, controller=None):
        self.ui = ui
        self.controller = controller or ui
        self.player = None
        self.mode = "town"
        self.floor = None
        self.floor_no = 0
        self.pos = (0, 0)
        self.run = {}
        self.town = None
        self.over = False
        self.replaying = False      # watching a replay: never saves
        self.slot = 1

    # ================================================================ setup / persistence
    @staticmethod
    def make_starter(sid):
        """A starter is a fair roll: grade C or better, no flaw traits."""
        for _ in range(200):
            m = generate(sid, 4, gleaming=False)
            if m.grade() in ("C", "B", "A") and not any(t in m.traits for t in (
                    "docile", "slothful", "sickly", "clumsy", "cowardly", "frail", "runt", "brittle", "hexed")):
                return m
        return m

    def new_game(self, name, starter_sid, mon=None, path="", background=""):
        from .town import Town
        p = Player(name)
        m = mon or self.make_starter(starter_sid)
        p.party.append(m)
        p.dex(starter_sid).update(seen=True, bound=True)
        p.add_item("clay_vessel", 6)
        p.add_item("healing_draught", 4)
        p.add_item("revival_feather", 1)
        p.add_item("honey_bait", 2)
        self.player = p
        self.set_origin(path, background)
        QS.refresh_offers(self)
        self.town = Town(self)
        self.enter_town()
        return m

    def set_origin(self, path, background):
        """Choose the summoner's path and background, and hand out their starting kits."""
        from .summoner import PATHS, BACKGROUNDS
        p = self.player
        p.path, p.background = path, background
        for d in (PATHS.get(path), BACKGROUNDS.get(background)):
            if d:
                for iid, n in d.get("kit", {}).items():
                    p.add_item(iid, n)
                p.gold += d.get("gold", 0)

    def talent_offer(self):
        from .summoner import offered
        return offered(self.player)

    def check_talents(self):
        """Offer a talent for each Binder Rank gained since the last pick."""
        from .summoner import TALENTS, capstone
        p = self.player
        cap = capstone(p)
        if cap and not p.flags.get("capstone"):
            p.flags["capstone"] = cap
            self.ui.dialog("Capstone", "{yellow}Binder Rank %d!{/} Your path reaches its peak.\n\n"
                                       "{cyan}%s{/}: %s" % (p.rank(), TALENTS[cap]["name"], TALENTS[cap]["desc"]))
        while p.pending_talents() > 0:
            opts = self.talent_offer()
            if not opts:
                return
            t = self.controller.choose_talent(opts)
            if t not in opts:
                return
            p.talents.append(t)
            self.ui.log("{yellow}Talent learned: %s{/} - %s" % (TALENTS[t]["name"], TALENTS[t]["desc"]))

    def save_dict(self):
        d = dict(version=saves.VERSION, player=self.player.to_dict(), mode=self.mode, floor_no=self.floor_no,
                 pos=self.pos, run=self.run, floor=self.floor.to_dict() if self.floor else None,
                 packs=[pk["id"] for pk in active_packs()])
        if self.mode == "dungeon":
            d["rng"] = RP.rng_state()       # so a continued run (and its replay) rolls the same dice
        return d

    def save(self):
        if self.replaying:
            return
        os.makedirs(SAVE_DIR, exist_ok=True)
        d = self.save_dict()
        path = slot_path(self.slot)
        tmp = "%s.%d.tmp" % (path, os.getpid())
        with open(tmp, "w") as fh:
            json.dump(d, fh)
        os.replace(tmp, path)

    @staticmethod
    def has_save(slot=None):
        """Is there a saved game (in this slot, or in any)?"""
        return any(os.path.exists(slot_path(n)) for n in ([slot] if slot else range(1, SLOTS + 1)))

    @staticmethod
    def delete_save(slot):
        os.remove(slot_path(slot))

    def load(self, slot=None):
        self.slot = slot or self.slot
        path = slot_path(self.slot)
        with open(path) as fh:
            d = json.load(fh)
        current = d.get("version", 1) == saves.VERSION
        self.load_dict(saves.migrate(d, path))
        if current:
            saves.drop_upgrade_backups(path)

    def load_dict(self, d):
        from .town import Town
        d = saves.migrate(d)
        saves.check_content(d)
        self.player = Player.from_dict(d["player"])
        self.mode = d["mode"]
        self.floor_no = d["floor_no"]
        self.pos = tuple(d["pos"])
        self.run = d["run"]
        self.floor = DG.Floor.from_dict(d["floor"]) if d.get("floor") else None
        if self.floor:
            self.floor.clear_the_way()
        self.town = Town(self)
        if self.mode == "town":
            self.enter_town()
        else:
            if d.get("rng"):
                RP.set_rng(d["rng"])
            self.update_fov()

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

    def go_to_floor(self, depth):
        p = self.player
        self.floor_no = depth
        if MD.is_daily(self):
            with MD.seeded(MD.floor_seed(self, depth)):
                self.floor = DG.generate_floor(depth, self)
        else:
            self.floor = DG.generate_floor(depth, self)
        self.pos = self.floor.start
        if self.run is not None:
            self.run["deepest"] = max(self.run.get("deepest", 0), depth)
        known = depth < p.deepest and not MD.is_daily(self)
        if depth > p.deepest:
            p.deepest = depth
        if depth > 1:
            for m in p.party:
                if m.hp > 0:
                    self.bond_gain(m, self.BOND_PER_FLOOR * (2 if m.personality == "playful" else 1))
        name, color = SP.biome_for(depth)
        from .layouts import LAYOUTS, CONDITIONS
        self.ui.log("{%s}Floor %d - %s{/} {gray}(%s){/}" % (color, depth, name, LAYOUTS[self.floor.layout][0]))
        for c in self.floor.mods:
            self.ui.log("{magenta}%s:{/} %s" % CONDITIONS[c])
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
        else:
            MD.finish(self, safe=False)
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
        HI.record(self, "wipe", lost_gold)
        for m in p.party:
            m.hp = 0
        p.lost.extend(p.party)
        names = ", ".join(m.name for m in p.party)
        p.party = []
        if not keep:
            p.inv = {}
        p.run_gold = 0
        p.wipes += 1
        QS.on_wipe(self)
        note = MD.finish(self, safe=False)
        lost = ("Your party ({yellow}%s{/}) is lost in the depths.\n\n"
                "Captain Ysolde at the Guild can arrange a recovery... for a price." % names) if names else \
            "Pell's loaned monsters limp home to him, none the worse."
        self.ui.dialog("Defeat", "{red}Your party has fallen on floor %d.{/}\n\n"
                       "Scavengers drag you back to the surface. You lost the %d gold you carried and %d items.\n"
                       "%s%s" % (self.floor_no, lost_gold, lost_items, lost, "\n\n" + note if note else ""))
        # move vault monsters up
        while len(p.party) < 6 and p.vault:
            p.party.append(p.vault.pop(0))
        if not p.party:
            sid = RNG.choice(["ratling", "burrowpup", "bogtoad", "shellback", "gloop", "webling"])
            m = generate(sid, max(4, int(p.deepest * 0.7)), gleaming=False)
            p.party.append(m)
            p.dex(sid).update(seen=True, bound=True)
            p.add_item("clay_vessel", 5)
            p.add_item("healing_draught", 3)
            self.ui.dialog("Ollo", "Oh, you poor thing. Here, take this %s from the Menagerie, "
                                   "and Maren packed you some draughts and vessels. "
                                   "Bring it back in one piece, alright?" % m.name)
        p.heal_all()
        self.enter_town()
        QS.refresh_offers(self, partial=True)
        self.autosave()

    # ================================================================ movement
    def path_to(self, goal):
        """The way to a tile (clicked on the map), over ground you've seen and around what blocks; the
        last step may walk into the tile itself (a monster, a person, a chest). None if there's no way."""
        goal = tuple(goal)
        if self.mode == "dungeon":
            return TR.bfs(self, lambda t: t == goal)
        t = self.town
        start = tuple(self.pos)
        prev = {start: None}
        q = [start]
        for cur in q:
            for dx, dy in TR.DIRS:
                n = (cur[0] + dx, cur[1] + dy)
                if n in prev:
                    continue
                prev[n] = cur
                if n == goal:
                    path = [n]
                    while prev[path[-1]] != start:
                        path.append(prev[path[-1]])
                    return list(reversed(path))
                if t.walkable(*n) and not t.npc_at(*n) and n != t.well:
                    q.append(n)
        return [] if goal == start else None

    def auto_step(self, mode, goal=None):
        """Take one step of auto-explore ('explore'), travel-to-stairs ('stairs') or walking to a tile
        ('to', in town too). Returns None to keep going, or why it stopped: 'done', 'unknown', 'arrived',
        'left', 'fight', 'hurt', 'threat' or 'feature'."""
        if mode == "to":
            path = self.path_to(goal)
            if path is None:
                return "unknown"
        elif self.mode != "dungeon":
            return "left"
        else:
            path = TR.explore_path(self) if mode == "explore" else TR.stairs_path(self)
            if path is None:
                return "done" if mode == "explore" else "unknown"
        if not path:
            return "arrived"
        if self.mode == "town":
            nx, ny = path[0]
            self.town.try_move(nx - self.pos[0], ny - self.pos[1])
            if self.mode != "town" or self.over:
                return "left"
            return "arrived" if len(path) == 1 else None
        seen = {id(e) for e in TR.threats(self)}
        p = self.player
        hp = sum(m.hp for m in p.party)
        fights, depth = getattr(self, "fights", 0), self.floor_no
        feats = TR.visible_features(self)
        nx, ny = path[0]
        self.try_move(nx - self.pos[0], ny - self.pos[1])
        if self.over or self.mode != "dungeon" or self.floor_no != depth:
            return "left"
        if getattr(self, "fights", 0) != fights:
            return "fight"
        if sum(m.hp for m in p.party) < hp:
            return "hurt"
        if mode == "to":            # (walking to a monster you can see: stop only for new ones)
            if any(id(e) not in seen for e in TR.threats(self)):
                return "threat"
            return "arrived" if len(path) == 1 else None
        if TR.threats(self):
            return "threat"
        if mode == "explore" and TR.visible_features(self) - feats:
            return "feature"
        if mode == "stairs" and tuple(self.pos) == tuple(self.floor.stairs):
            return "arrived"
        return None

    def try_move(self, dx, dy):
        if self.mode == "town":
            return self.town.try_move(dx, dy)
        f = self.floor
        nx, ny = self.pos[0] + dx, self.pos[1] + dy
        if not f.walkable(nx, ny):
            if f.in_bounds(nx, ny) and f.tiles[ny][nx] == DG.HAZARD:
                from .layouts import HAZARDS, biome_index
                self.ui.log("{gray}You can't cross %s.{/}" % HAZARDS[biome_index(self.floor_no)][0])
            return False
        e = f.entity_at(nx, ny, blocking_only=True)
        if e:
            if self.bump(e) is False:
                return False
            self.end_turn()
            return True
        self.pos = (nx, ny)
        self.player.stats["steps"] = self.player.stats.get("steps", 0) + 1
        self.step_effects()
        if self.mode == "dungeon":
            self.end_turn()
        return True

    def step_effects(self):
        f = self.floor
        x, y = self.pos
        for e in list(f.entities_at(x, y)):
            if e.kind == "gold":
                f.entities.remove(e)
                self.gain_gold(e.data["amount"])
            elif e.kind == "item":
                f.entities.remove(e)
                self.player.add_item(e.data["item"])
                self.ui.log("You pick up a {cyan}%s{/}." % IT.name(e.data["item"]))
            elif e.kind == "trap":
                self.trigger_trap(e)
            elif e.kind == "exit":
                if self.ui.confirm("Climb back up to Lanternfall? (Your run gold is banked.)"):
                    self.return_to_town("safe")
                    return
        if (x, y) == f.stairs:
            self.ui.log("Stairs lead down. Press {yellow}>{/} to descend.")

    def descend(self):
        f = self.floor
        if self.pos != f.stairs:
            self.ui.log("There are no stairs here.")
            return
        if f.boss_alive:
            self.ui.log("{red}A guardian's power seals the stairs. Defeat or bind it first.{/}")
            return
        nxt = self.floor_no + 1
        danger = self.team_danger()
        if danger and not self.ui.confirm("Your team is badly hurt (%s). Go deeper anyway?" % danger):
            self.ui.log("{yellow}You stay on this floor.{/} Heal up (i), or head home: the < stairs where you "
                        "came in, or a Recall Scroll.")
            return
        self.ui.log("You descend deeper...")
        self.go_to_floor(nxt)

    def end_turn(self):
        if self.mode != "dungeon":
            return
        f = self.floor
        f.turns += 1
        r = self.run
        for k in ("lure", "ward"):
            if r.get(k, 0) > 0:
                r[k] -= 1
                if r[k] == 0:
                    self.ui.log("{gray}The %s wears off.{/}" % ("lure incense" if k == "lure" else "ward chalk"))
        self.move_monsters()
        if self.mode != "dungeon":
            return
        if f.turns % (22 if f.has("restless") else 45) == 0:
            self.respawn()
        self.update_fov()

    def respawn(self):
        f = self.floor
        count = sum(1 for e in f.entities if e.kind == "monster")
        if count >= 8 + self.floor_no // 4:
            return
        for _ in range(20):
            spot = f.free_spot()
            if spot and spot not in f.visible:
                lure = self.run.get("lure", 0) > 0
                mon = DG.floor_wild(f, lure, self.gleam_odds())
                f.entities.append(DG.maybe_pack(f, DG.monster_entity(mon, *spot), lure, self.gleam_odds()))
                return

    def move_monsters(self):
        f = self.floor
        px, py = self.pos
        lead = self.lead()
        ward = self.run.get("ward", 0) > 0 or self.field_active("warden")
        for e in list(f.entities):
            if e.kind != "monster" or e not in f.entities:
                continue
            d = e.data
            if d.get("cooldown", 0) > 0:
                d["cooldown"] -= 1
                continue
            if d.get("still"):
                continue
            m = e.mon
            dist = max(abs(e.x - px), abs(e.y - py))
            sees = dist <= 7 and f.los(e.x, e.y, px, py)
            flee = m.has("skittish") or (ward and lead and m.level < lead.level)
            if sees and flee:
                self.step_entity(e, away=True)
            elif sees:
                if dist <= 1:
                    self.encounter(e)
                    if self.mode != "dungeon":
                        return
                    continue
                self.step_entity(e)
                if max(abs(e.x - px), abs(e.y - py)) == 0:
                    pass
            elif chance(0.35):
                dx, dy = RNG.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
                nx, ny = e.x + dx, e.y + dy
                if f.walkable(nx, ny) and not f.entity_at(nx, ny, True) and (nx, ny) != self.pos \
                        and f.tiles[ny][nx] != ">":
                    e.x, e.y = nx, ny

    def step_entity(self, e, away=False):
        f = self.floor
        px, py = self.pos
        best = None
        cur = (e.x - px) ** 2 + (e.y - py) ** 2
        opts = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
        RNG.shuffle(opts)
        for dx, dy in opts:
            nx, ny = e.x + dx, e.y + dy
            if not f.walkable(nx, ny) or f.entity_at(nx, ny, True) or (nx, ny) == (px, py):
                continue
            dd = (nx - px) ** 2 + (ny - py) ** 2
            if (away and dd > cur) or (not away and dd < cur):
                cur = dd
                best = (nx, ny)
        if best:
            e.x, e.y = best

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
        if frac < DANGER_HP or last:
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
            from . import events
            events.npc(self, e)
        elif k == "fountain":
            from . import events
            events.fountain(self, e)
        elif k == "shrine":
            from . import events
            events.shrine(self, e)
        elif k == "waystone":
            from . import events
            events.waystone(self, e)
        elif k == "cage":
            from . import events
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

    # ================================================================ battles
    def encounter(self, e):
        if not self.player.first_healthy():
            self.wipe()
            return
        if e.kind == "boss":
            minions = DG.guardian_minions(e.mon, self.floor_no)
            if minions and e.mon.hp > 0:
                self.fight(Battle(self, [e.mon] + minions, kind="boss", double=True), e)
                return
            kind = "boss"
        else:
            kind = "wild"
        ambush = e.data.get("lurker") or e.data.get("still")
        if e.data.get("lurker"):
            self.ui.log("{red}The chest opens its mouth!{/}")
        mate = e.data.get("pack")
        if kind == "wild" and mate is not None and mate.hp > 0 and e.mon.hp > 0:
            self.fight(Battle(self, [e.mon, mate], kind=kind, double=True), e)
            return
        self.fight(Battle(self, [e.mon], kind=kind, ambush=bool(ambush)), e)

    def trainer_battle(self, e):
        if not self.player.first_healthy():
            self.wipe()
            return "lose"
        d = e.data
        for m in d["team"]:
            m.restore()
        b = Battle(self, d["team"], kind="trainer", trainer=dict(
            name=d["name"], reward=d["reward"], quote_lose=d.get("quote_lose")), double=d.get("double", False))
        return self.fight(b, e)

    def fight(self, b, e=None):
        self.fights = getattr(self, "fights", 0) + 1
        p = self.player
        if not p.first_healthy():
            self.wipe()
            return "lose"
        if e is not None and e.data.get("called") and b.foe.legres:
            b.foe.legres -= 1
        kills0 = {m.uid: m.kills for m in p.party}
        standing0 = {m.uid for m in p.party if m.hp > 0}
        self.battle_spot = (e.x, e.y) if e is not None else None      # (where the fight is, for the map)
        self.ui.battle_start(b)
        res = b.run()
        self.ui.battle_end(b)
        f = self.floor
        if b.gold_won:
            self.gain_gold(b.gold_won, log=False)
        if res == "win":
            if e is not None and e in f.entities:
                f.entities.remove(e)
            if e is not None and e.kind == "boss" and b.foe_list[0] not in b.bound_all:
                f.boss_alive = False
                self.boss_down(b.foe_list[0], bound=False)    # (a bound guardian is handled by on_bind)
            if b.kind == "trainer":
                p.stats["rivals"] = p.stats.get("rivals", 0) + 1
                if e is not None and e.data.get("corvin"):
                    p.add_item(RNG.choice(["runed_vessel", "superior_draught", "focus_elixir", "phoenix_ash"]))
        elif res == "bound":
            if e is not None and e in f.entities:
                f.entities.remove(e)
        if res in ("win", "bound", "foe_fled"):
            for m in b.bound_all:
                self.on_bind(m, e)
        elif b.bound_all:
            self.ui.log("{red}In the chaos, the vessel%s you sealed crack%s open and %s slip%s away.{/}" % (
                ("s", "", "they", "") if len(b.bound_all) > 1 else ("", "s", "it", "s")))
        elif res == "fled":
            if e is not None:
                e.data["cooldown"] = 6
        elif res == "foe_fled":
            if e is not None and e in f.entities:
                f.entities.remove(e)
        if res == "lose":
            self.run["fell_to"] = HI.describe_foes(b)
            self.wipe()
            return res
        MS.check(self, "battle", battle=b, result=res,
                 fainted=any(m.uid in standing0 and m.hp <= 0 for m in p.party + p.vault))
        for m in p.party:
            if m.uid in b.participants:
                n = 2 if res in ("win", "bound") and m.hp > 0 else 1
                self.bond_gain(m, n + self.personality_bond(m, b, res, kills0.get(m.uid, m.kills)))
        self.growth_all()
        self.check_talents()
        return res

    BOND_PER_FLOOR = 1

    def personality_bond(self, m, b, res, kills_before):
        """Extra bond a monster's personality earns it from a battle it fought in."""
        won = res in ("win", "bound")
        pers = m.personality
        if pers == "brave" and m.kills > kills_before:
            return 1
        if pers == "proud" and res == "win" and b.kind in ("trainer", "boss"):
            return 2
        if pers == "steadfast" and won and 0 < m.hp * 4 < m.max_hp:
            return 1
        return 0

    def bond_gain(self, m, n):
        """Add bond points; announce a new bond level."""
        from .monster import BOND_LEVELS
        before = m.bond_level
        m.bond += n * (1 + self.player.perk("bond_pct") / 100.0)
        if m.bond_level > before:
            need, name, perk = BOND_LEVELS[m.bond_level]
            extra = ""
            if before < m.LOYAL <= m.bond_level and m.bond_tech:
                t = TQ.get(m.bond_tech)
                m.uses[t.id] = m.max_uses(t.id)
                extra += "\n\n{cyan}%s unlocks its bond technique: %s!{/} %s {gray}(A fifth technique, " \
                         "using its best ability.){/}" % (m.name, t.name, t.desc)
            to = m.sp["evo"] and m.sp["evo"].get("to")
            if to and m.sp["evo"].get("bond", 99) <= m.bond_level and before < m.sp["evo"]["bond"]:
                extra += "\n\n{yellow}%s trusts you enough to ascend%s.{/}" % (
                    m.name, "" if m.level >= m.sp["evo"]["level"] else " when it reaches level %d" % m.sp["evo"]["level"])
            self.ui.dialog("Bond", "{magenta}Your bond with %s deepens: %s!{/}\n\n%s%s" % (m.name, name, perk, extra))

    def equip(self, m, iid):
        """Give m a piece of gear from the pack; whatever it held goes back in the pack."""
        p = self.player
        if not p.take_item(iid):
            return False
        old = m.gear
        if old:
            p.add_item(old)
        m.gear = iid
        m.hp = min(m.hp, m.max_hp)
        self.ui.log("%s now holds the {cyan}%s{/}%s." % (
            m.label(), IT.name(iid), " (the %s goes back in your pack)" % IT.name(old) if old else ""))
        return True

    def unequip(self, m):
        if not m.gear:
            return False
        self.player.add_item(m.gear)
        self.ui.log("You take the %s from %s." % (IT.name(m.gear), m.label()))
        m.gear = ""
        m.hp = min(m.hp, m.max_hp)
        return True

    def boss_down(self, boss, bound):
        p = self.player
        depth = self.floor_no
        if depth not in p.bosses:
            p.bosses.append(depth)
        QS.on_boss(self, depth)
        self.floor.boss_alive = False
        prize = RNG.choice(IT.LOOT_GEAR)
        p.add_item(prize)
        attuned = ""
        if depth != MAX_FLOOR and depth not in p.waystones:     # (no need to walk over and touch it)
            p.waystones.append(depth)
            p.waystones.sort()
            attuned = ("\n\nThe waystone by the stairs wakes. {cyan}Attuned to floor %d:{/} from now on you can "
                       "start runs from floor %d." % (depth, depth + 1))
        deep = ""
        if DG.is_deep_guardian_floor(depth):         # a deep guardian: a bigger hoard, and the lineup moves on
            gold = 250 * ((depth - MAX_FLOOR) // DG.DEEP_EVERY + 1)
            p.run_gold += gold
            p.add_item("astral_vessel")
            p.flags["deep_rotate"] = True
            deep = ("\n\n{magenta}A deep guardian's hoard:{/} {yellow}%d gold{/} and an {cyan}Astral Vessel{/}. "
                    "When you next come home, the deep guardians change places." % gold)
        self.ui.dialog("Guardian Defeated", "{yellow}The guardian of floor %d has fallen!{/}\n"
                       "The seal on the stairs breaks.\n\nAmong its hoard you find a {cyan}%s{/}: %s%s%s" % (
                           depth, IT.name(prize), IT.get(prize)["desc"], deep, attuned))
        if deep:
            MS.check(self, "deep_challenge")
        if depth == MAX_FLOOR:
            first = not p.flags.get("victory")
            p.flags["victory"] = True
            p.victories += 1
            self.ui.victory(first, SP.get(boss.sid)["name"])

    def on_bind(self, m, e=None):
        p = self.player
        was_elite = m.elite
        m.elite = False
        if len(m.techs) > 4:
            from .monster import choose_techs
            m.techs = choose_techs(m)
            m.restore_uses()
        m.hp = min(m.hp, m.max_hp)
        for s in list(m.uses):
            m.uses[s] = min(m.uses[s], m.max_uses(s))
        if m.heart:
            m.hp = m.max_hp
        m.caught_floor = self.floor_no
        entry = p.dex(m.sid)
        first = not entry["bound"]
        entry["bound"] = True
        entry["seen"] = True
        if m.gleaming:
            entry["gbound"] = True
            p.stats["gleam_bound"] = p.stats.get("gleam_bound", 0) + 1
        p.stats["bound"] = p.stats.get("bound", 0) + 1
        if self.run:
            self.run["bound"] = self.run.get("bound", 0) + 1
        old_rank = p.rank()
        nick = self.ui.ask_text("Give %s a name? (Enter to skip)" % m.sp["name"], "")
        if nick:
            m.nick = nick[:16]
        where = p.add_monster(m)
        if where == "vault":
            self.ui.log("%s is sent to Ollo's Menagerie (your party is full)." % m.label())
        else:
            self.ui.log("%s joins your party!" % m.label())
        if first:
            self.ui.log("{cyan}New bestiary entry: %s!{/}" % m.sp["name"])
            for x in p.party:
                if x is not m and x.hp > 0 and x.personality == "curious":
                    self.bond_gain(x, 1)
        if p.rank() > old_rank:
            self.ui.dialog("Binder Rank Up!", "Your Binder Rank rose to {yellow}%d (%s){/}!\n"
                           "Your binding DC is now higher." % (p.rank(), p.rank_title()))
        QS.on_bind(self, m)
        MS.check(self, "bind", mon=m)
        if was_elite and e is not None and e.kind == "boss":
            self.boss_down(m, bound=True)

    def on_defeat(self, mon, battle):
        self.player.dex(mon.sid)["defeated"] = self.player.dex(mon.sid).get("defeated", 0) + 1
        self.player.stats["defeated"] = self.player.stats.get("defeated", 0) + 1
        if self.run:
            self.run["defeated"] = self.run.get("defeated", 0) + 1
        QS.on_defeat(self, mon)

    def after_xp(self, lines):
        pass

    # ================================================================ growth
    def growth_all(self):
        for m in list(self.player.party):
            self.growth(m)

    def growth(self, m):
        ui = self.controller
        while m.pending_asi > 0:
            a, b = ui.choose_asi(m)
            m.apply_asi(a, b)
        while m.pending_learn:
            t = m.pending_learn.pop(0)
            if t in m.techs:
                continue
            if len(m.techs) < 4:
                m.learn(t)
                self.ui.log("%s learned {cyan}%s{/}!" % (m.label(), TQ.get(t).name))
                continue
            old = ui.choose_forget(m, t)
            if old:
                m.learn(t, replace=old)
                self.ui.log("%s forgot %s and learned {cyan}%s{/}!" % (m.label(), TQ.get(old).name, TQ.get(t).name))
            else:
                self.ui.log("%s did not learn %s." % (m.label(), TQ.get(t).name))
        to = m.evo_ready()
        if to and not m.__dict__.get("_evo_declined_at") == m.level:
            if ui.confirm_evolve(m, to):
                self.do_evolve(m, to)
            else:
                m.__dict__["_evo_declined_at"] = m.level

    def do_evolve(self, m, to):
        old = m.name
        oldsp = m.sp["name"]
        new_techs = m.evolve(to)
        self.player.dex(to).update(seen=True, bound=True)
        self.ui.dialog("Ascension!", "{yellow}%s is ascending!{/}\n\n%s's form shifts and grows...\n"
                       "It became a {cyan}%s{/}!" % (old, oldsp, m.sp["name"]))
        for t in new_techs:
            m.pending_learn.append(t)
        self.growth(m)

    # ================================================================ items
    def apply_item(self, m, iid, combatant=None, log=None):
        log = log or self.ui.log
        it = IT.get(iid)
        k = it["kind"]
        if k == "heal":
            if m.hp <= 0:
                log("It has no effect on a fainted monster.")
                return False
            amt = it["amount"]
            if m.trait_flag("gluttonous"):
                amt = int(amt * 1.5)
            amt = int(amt * (1 + self.player.perk("heal_pct") / 100.0))
            if combatant is not None and combatant.has("withered"):
                log("%s is withered and can't heal!" % m.label())
                return True
            before = m.hp
            m.hp = min(m.max_hp, m.hp + amt)
            log("%s recovers {green}%d HP{/}." % (m.label(), m.hp - before))
            if combatant is None and m.hp > before and m.personality == "gentle" and m in self.player.party:
                self.bond_gain(m, 1)
        elif k == "revive":
            if m.hp > 0:
                log("%s isn't fainted." % m.label())
                return False
            m.hp = max(1, m.max_hp * it["pct"] // 100)
            log("%s is revived with {green}%d HP{/}!" % (m.label(), m.hp))
        elif k == "cure":
            if combatant is None:
                log("Nothing to cure.")
                return True
            cures = it["cures"]
            from .conditions import CONDITIONS
            removed = [c for c in list(combatant.st) if (c in cures or ("*" in cures and CONDITIONS[c]["bad"]))]
            for c in removed:
                combatant.st.pop(c, None)
            log("%s is cured%s." % (m.label(), (" of " + ", ".join(removed)) if removed else " (nothing to cure)"))
        elif k == "restore":
            m.restore_uses()
            log("%s's techniques are fully restored." % m.label())
        return True

    def use_sigil(self, iid, it):
        sid = it["summons"]
        name = SP.get(sid)["name"]
        if self.mode != "dungeon":
            self.ui.log("The sigil is cold here. Speak it in the depths.")
            return False
        if self.floor_no < it["min_floor"]:
            self.ui.log("The sigil stays cold. %s dwells on floor %d or deeper." % (name, it["min_floor"]))
            return False
        f = self.floor
        if any(e.kind == "monster" and e.mon.sid == sid for e in f.entities):
            self.ui.log("%s is already on this floor." % name)
            return False
        far = [r for r in f.rooms if r is not f.room_of(*self.pos)] or f.rooms
        spot = None
        for _ in range(20):
            spot = f.free_spot(RNG.choice(far))
            if spot and spot not in f.visible:
                break
        if not spot:
            self.ui.log("The sigil flickers, but finds no room for %s here." % name)
            return False
        self.player.take_item(iid)
        mon = DG.generate(sid, DG.wild_level(self.floor_no, "Legendary"), gleam_odds=self.gleam_odds())
        e = DG.monster_entity(mon, *spot)
        e.data.update(still=True, beacon=True, called=True)
        f.entities.append(e)
        f.explored[spot[1]][spot[0]] = True
        self.ui.dialog("The Sigil Answers", "You speak the true name carved on the sigil.\n\n"
                       "Far off, something vast turns toward you. {magenta}%s{/} has come, and waits for you "
                       "(marked on your map)." % name)
        return True

    def use_field_item(self, iid, target=None):
        """Use an item from the inventory outside battle. Returns True if consumed."""
        p = self.player
        it = IT.get(iid)
        k = it["kind"]
        if k in ("vessel", "bait", "battle", "cure") or it["use"] == "battle":
            self.ui.log("That can only be used in battle.")
            return False
        if iid == "trail_rations":
            for m in p.party:
                if m.hp > 0:
                    m.hp = min(m.max_hp, m.hp + it["amount"])
            p.take_item(iid)
            self.ui.log("The party shares trail rations. {green}+10 HP each.{/}")
            return True
        if iid == "recall_scroll":
            if self.mode != "dungeon":
                self.ui.log("You're already in town.")
                return False
            p.take_item(iid)
            self.ui.log("The scroll crumbles to light...")
            self.return_to_town("safe")
            return True
        if iid == "torch":
            if self.mode != "dungeon":
                return False
            p.take_item(iid)
            self.floor.torch = True
            self.update_fov()
            self.ui.log("You light a torch. The shadows retreat.")
            return True
        if k == "sigil":
            return self.use_sigil(iid, it)
        if k == "gear":
            return target is not None and self.equip(target, iid)
        if iid in ("lure_incense", "ward_chalk"):
            if self.mode != "dungeon":
                self.ui.log("Save that for the dungeon.")
                return False
            p.take_item(iid)
            self.run["lure" if iid == "lure_incense" else "ward"] = 150
            self.ui.log("You light the incense. Rare things stir in the dark..." if iid == "lure_incense"
                        else "You draw warding circles. Weaker monsters will keep their distance.")
            return True
        if target is None:
            return False
        m = target
        if k in ("heal", "revive", "restore"):
            if self.apply_item(m, iid):
                p.take_item(iid)
                return True
            return False
        if k == "catalyst":
            evo = m.sp["evo"]
            if evo and evo.get("item") == iid:
                p.take_item(iid)
                self.do_evolve(m, evo["to"])
                return True
            self.ui.log("The %s has no effect on %s." % (it["name"], m.label()))
            return False
        if k == "growth":
            if m.level >= 20:
                self.ui.log("%s is already at its peak." % m.label())
                return False
            p.take_item(iid)
            need = xp_to_next(m.level) - m.xp
            ev = m.gain_xp(need)
            self.ui.log("%s grew to level %d!" % (m.label(), m.level))
            for e in ev:
                if e[0] == "learned":
                    self.ui.log("%s learned {cyan}%s{/}!" % (m.label(), TQ.get(e[1]).name))
            self.growth(m)
            return True
        if k == "tome":
            opts = [t for t in m.learnable_upto() + m.sp["wild"] if t not in m.techs]
            opts = list(dict.fromkeys(opts))
            if not opts:
                self.ui.log("%s has nothing to relearn." % m.label())
                return False
            i = self.ui.choose_tech("Teach %s which technique?" % m.name, opts, m)
            if i is None:
                return False
            p.take_item(iid)
            m.pending_learn.append(opts[i])
            self.growth(m)
            return True
        return False
