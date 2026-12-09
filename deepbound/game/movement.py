"""Moving: walking, auto-explore, walking to a tile, traps, monsters on the move."""
from ..core import RNG, chance
from .. import items as IT
from .. import dungeon as DG
from .. import travel as TR


class MovementMixin:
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
                from ..layouts import HAZARDS, biome_index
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
        from .. import events
        events.ritual_tick(self)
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
        from .. import pacts as PA
        PA.on_new_floor(self)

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
