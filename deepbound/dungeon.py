"""Procedural dungeon floors: rooms, corridors, field of view, entities."""
from .core import RNG, RARITY_WEIGHT, MAX_FLOOR, chance, weighted_choice
from . import species as SP
from . import items as IT
from . import forge as FG
from .monster import Monster, generate
from . import layouts as LO
from .layouts import Room, WALL, FLOOR, HAZARD   # noqa: F401  (re-exported)

W, H = 66, 30


class Entity:
    def __init__(self, kind, x, y, glyph="?", color="white", data=None, hidden=False, blocks=True):
        self.kind = kind
        self.x, self.y = x, y
        self.glyph = glyph
        self.color = color
        self.data = data or {}
        self.hidden = hidden
        self.blocks = blocks

    @property
    def mon(self):
        return self.data.get("mon")

    def to_dict(self):
        d = dict(self.data)
        for k in MON_KEYS:
            if isinstance(d.get(k), Monster):
                d[k] = d[k].to_dict()
        for k in ("team", "band"):
            if k in d:
                d[k] = [m.to_dict() if isinstance(m, Monster) else m for m in d[k]]
        return dict(kind=self.kind, x=self.x, y=self.y, glyph=self.glyph, color=self.color, data=d,
                    hidden=self.hidden, blocks=self.blocks)

    @classmethod
    def from_dict(cls, d):
        data = dict(d["data"])
        for k in MON_KEYS:
            if isinstance(data.get(k), dict):
                data[k] = Monster.from_dict(data[k])
        for k in ("team", "band"):
            if k in data:
                data[k] = [Monster.from_dict(m) if isinstance(m, dict) else m for m in data[k]]
        return cls(d["kind"], d["x"], d["y"], d["glyph"], d["color"], data, d["hidden"], d["blocks"])


MON_KEYS = ("mon", "pack", "captive", "leader", "dragon", "fiend", "impostor")   # entity data that holds a monster

FIXTURES = ("npc", "chest", "fountain", "shrine", "cage", "waystone")    # blocking things that never move


class Floor:
    def __init__(self, depth):
        self.depth = depth
        self.tiles = [[WALL] * W for _ in range(H)]
        self.explored = [[False] * W for _ in range(H)]
        self.entities = []
        self.rooms = []
        self.start = (1, 1)
        self.stairs = (2, 2)
        self.visible = set()
        self.torch = False
        self.boss_alive = False
        self.turns = 0
        self.layout = "halls"
        self.mods = []          # floor conditions, see layouts.CONDITIONS
        self.level_bonus = 0    # extra levels for wild monsters (the Wild Surge challenge)

    # ---------------------------------------------------------------- helpers
    def in_bounds(self, x, y):
        return 0 <= x < W and 0 <= y < H

    def walkable(self, x, y):
        return self.in_bounds(x, y) and self.tiles[y][x] != WALL and self.tiles[y][x] != HAZARD

    def has(self, mod):
        return mod in self.mods

    def entity_at(self, x, y, blocking_only=False):
        for e in self.entities:
            if e.x == x and e.y == y and (not blocking_only or e.blocks):
                return e
        return None

    def entities_at(self, x, y):
        return [e for e in self.entities if e.x == x and e.y == y]

    def free_spot(self, room=None, avoid=(), keep_open=False):
        """A random empty tile (in `room`, or any room). With keep_open, only a tile where something that
        never moves (a chest, a shrine, a person) can stand without cutting off any part of the floor."""
        for _ in range(200):
            r = room or RNG.choice(self.rooms)
            x, y = r.random_point()
            if (x, y) in (self.start, self.stairs) or (x, y) in avoid:
                continue
            if self.walkable(x, y) and not self.entity_at(x, y) and (not keep_open or self.keeps_open((x, y))):
                return x, y
        return None

    def keeps_open(self, spot=None):
        """Can every open tile still be reached from the start with the floor's fixtures (and one more on
        `spot`) standing where they are? Monsters don't count: they move, or are beaten."""
        shut = {(e.x, e.y) for e in self.entities if e.blocks and e.kind in FIXTURES}
        if spot:
            shut.add(spot)
        open_tiles = sum(1 for y, row in enumerate(self.tiles) for x in range(len(row))
                         if self.walkable(x, y) and (x, y) not in shut)
        seen = {self.start}
        q = [self.start]
        while q:
            x, y = q.pop()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n not in seen and n not in shut and self.walkable(*n):
                    seen.add(n)
                    q.append(n)
        return len(seen) == open_tiles

    def clear_the_way(self):
        """Move any fixture that cuts off part of the floor to the nearest tile where it doesn't (for
        floors saved before fixtures were placed with care). Uses no dice, so replays stay the same."""
        moved = 0
        for e in [e for e in self.entities if e.blocks and e.kind in FIXTURES]:
            if self.keeps_open():
                break
            self.entities.remove(e)
            if self.keeps_open():
                spots = sorted(((x, y) for y, row in enumerate(self.tiles) for x in range(len(row))
                                if self.walkable(x, y) and not self.entity_at(x, y)
                                and (x, y) not in (self.start, self.stairs)),
                               key=lambda t: (abs(t[0] - e.x) + abs(t[1] - e.y), t[1], t[0]))
                spot = next((t for t in spots if self.keeps_open(t)), None)
                if spot:
                    e.x, e.y = spot
                    moved += 1
            self.entities.append(e)
        return moved

    def room_of(self, x, y):
        for r in self.rooms:
            if r.x <= x < r.x + r.w and r.y <= y < r.y + r.h:
                return r
        return None

    # ---------------------------------------------------------------- FOV
    def compute_fov(self, px, py, radius):
        vis = set()
        r2 = radius * radius + radius
        for y in range(py - radius, py + radius + 1):
            for x in range(px - radius, px + radius + 1):
                if not self.in_bounds(x, y):
                    continue
                if (x - px) ** 2 + (y - py) ** 2 > r2:
                    continue
                if self.los(px, py, x, y):
                    vis.add((x, y))
        self.visible = vis
        for x, y in vis:
            self.explored[y][x] = True
        return vis

    def los(self, x0, y0, x1, y1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx, sy = (1 if x1 > x0 else -1), (1 if y1 > y0 else -1)
        err = dx - dy
        x, y = x0, y0
        while (x, y) != (x1, y1):
            if (x, y) != (x0, y0) and self.tiles[y][x] == WALL:
                return False
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy
        return True

    def reveal_all(self):
        for y in range(H):
            for x in range(W):
                if self.tiles[y][x] != WALL or any(
                        self.in_bounds(x + dx, y + dy) and self.tiles[y + dy][x + dx] != WALL
                        for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                    self.explored[y][x] = True

    # ---------------------------------------------------------------- persistence
    def to_dict(self):
        return dict(depth=self.depth, tiles=["".join(r) for r in self.tiles],
                    explored=["".join("1" if c else "0" for c in r) for r in self.explored],
                    entities=[e.to_dict() for e in self.entities], rooms=[r.to_list() for r in self.rooms],
                    start=self.start, stairs=self.stairs, torch=self.torch, boss_alive=self.boss_alive,
                    turns=self.turns, layout=self.layout, mods=self.mods,
                    level_bonus=self.level_bonus)

    @classmethod
    def from_dict(cls, d):
        f = cls(d["depth"])
        f.tiles = [list(r) for r in d["tiles"]]
        f.explored = [[c == "1" for c in r] for r in d["explored"]]
        f.entities = [Entity.from_dict(e) for e in d["entities"]]
        f.rooms = [Room(*r) for r in d["rooms"]]
        f.start, f.stairs = tuple(d["start"]), tuple(d["stairs"])
        f.torch, f.boss_alive, f.turns = d["torch"], d["boss_alive"], d.get("turns", 0)
        f.layout, f.mods = d.get("layout", "halls"), list(d.get("mods", []))
        f.level_bonus = d.get("level_bonus", 0)
        return f


# ==================================================================== spawning
GENTLE_FLOORS = 3   # on floors up to this, wild monsters skip the random extra level, and rarity adds 1 at most

# wild monsters this many levels above the base curve from these floors on: one below on floor 6 (the
# door into the Crypts), one above from floor 8, none on
# floors 14-15 (where the Forge Halls' giants and golems arrive, as the guardian approaches), and one again
# in the Underdark. Below it on floors 21-25: teams there sit at the level cap, and the fiends' challenge
# ratings, not their levels, make each floor harder than the last (wild levels hold at about 16-17 there).
WILD_LIFT = ((6, -1), (7, 0), (8, 1), (14, 0), (16, 1), (21, -1), (22, -2), (23, -3))


def wild_lift(depth):
    """Extra wild levels on the middle floors, where a team that has kept pace would otherwise out-level
    everything it meets."""
    return ([0] + [n for d, n in WILD_LIFT if depth >= d])[-1]


def wild_level(depth, rarity):
    if depth > MAX_FLOOR:
        return 20
    base = 1 + round((depth - 1) * 0.8) + wild_lift(depth)
    rare = {"Rare": 1, "Very Rare": 2, "Legendary": 3}.get(rarity, 0)
    if depth <= GENTLE_FLOORS:          # (a new binder's first floors: no surprises above the floor's level)
        return max(1, base + min(1, rare))
    base += RNG.randint(-1, 1)
    base += rare
    return max(1, min(20, base))


def guardian_level(depth):
    """Guardians sit a fixed one (floor 5) or two levels above the local wild level, so they never randomly
    land in a higher damage tier than a party that has kept pace with the floor."""
    return max(1, min(20, 1 + round((depth - 1) * 0.8) + min(2, depth // 5)))


# Guardian HP multiplier by floor: the main dial for the boss difficulty curve (see tools/bosssim.py).
GUARDIAN_HP = {5: 2.0, 10: 2.6, 15: 2.2, 20: 3.0, 25: 2.1}
DEEP_EVERY = 5              # past the last guardian, a deep guardian waits on every fifth floor (30, 35...)


def is_deep_guardian_floor(depth):
    return depth > MAX_FLOOR and depth % DEEP_EVERY == 0


def has_guardian(depth):
    return depth in SP.BOSSES or is_deep_guardian_floor(depth)


def deep_guardian_sid(depth, cycle=0):
    """Who guards a deep floor: one of the Undervault's guardians, in a rotation that moves on each time you
    come home after beating a deep guardian (cycle)."""
    pool = SP.DEEP_BOSSES
    return pool[(depth // DEEP_EVERY - MAX_FLOOR // DEEP_EVERY - 1 + cycle) % len(pool)]


def guardian_hp(depth):
    """A guardian's HP multiplier: set per floor down to 25, then a little more every deep floor."""
    if depth in GUARDIAN_HP:
        return GUARDIAN_HP[depth]
    if depth > MAX_FLOOR:
        return GUARDIAN_HP[MAX_FLOOR] + 0.25 * ((depth - MAX_FLOOR) // DEEP_EVERY)
    return 2.4


def make_guardian(sid, depth, gleam_odds=160):
    m = generate(sid, guardian_level(depth), gleam_odds=max(2, gleam_odds // 2), elite=True, floor=depth)
    m.boss_hp = guardian_hp(depth) * SP.get(sid).get("guard_hp", 1.0)    # (guard_hp: a per-guardian tune)
    FG.kit_out(m, depth, guardian=True)
    title_guardian(m, depth)
    # guardians fight with their whole repertoire, not a random four
    full = []
    for t in m.learnable_upto():
        if t not in full:
            full.append(t)
    m.techs = full[-6:]
    m.restore()
    m.hp = m.max_hp
    return m


# Guardians earn a title from their nature and their floor: "Irarigorax the Savage, Tyrant of the Warrens".
EPITHET = {"mighty": "the Mighty", "agile": "the Swift", "hardy": "the Unbroken", "clever": "the Cunning",
           "perceptive": "the Watchful", "commanding": "the Commander", "thick_skinned": "Ironhide",
           "swift": "the Fleet", "savage": "the Savage", "lucky": "the Lucky", "vampiric": "the Bloodthirsty",
           "thorny": "the Thorned", "resolute": "the Resolute", "tough": "the Enduring", "prodigy": "the Prodigy",
           "keen_eyed": "the Keen-Eyed", "emberborn": "the Burning", "frostborn": "the Cold",
           "stormborn": "Stormcaller", "venomous": "the Venomous"}
EPITHETS = ["the Cruel", "the Grim", "the Old", "the Hungry", "the Black", "the Pale", "the Dread", "the Proud",
            "the Patient", "the Undying", "Oathbreaker", "the Red"]
ROLE = {"Dragon": ["Tyrant", "Wyrm-King", "Terror"], "Undead": ["Lord", "Master", "Warden"],
        "Giant": ["Warlord", "Chieftain", "King"], "Fiend": ["Prince", "Tormentor", "Master"],
        "Aberration": ["Dreamer", "Devourer", "Mind"], "Humanoid": ["Chief", "Captain", "High Priest", "Master"],
        "Monstrosity": ["Beast", "Terror", "Hunter"], "Fey": ["Chief", "Warlord", "King"],
        "Construct": ["Guardian", "Warden"], "Elemental": ["Heart", "Fury"], "Ooze": ["Hunger"], "Plant": ["Root"],
        "Beast": ["Terror", "Hunter"], "Celestial": ["Warden"]}
PLACE = [(5, "the Warrens"), (10, "the Crypts"), (15, "the Forge"), (20, "the Deep Reaches"), (25, "the Abyss")]


def title_guardian(m, depth):
    """Give a guardian a title. Only named guardians get one: their name already says who they are."""
    if not m.given:
        return
    good = [t for t in m.traits if t in EPITHET]
    ep = EPITHET[good[0]] if good else RNG.choice(EPITHETS)
    role = RNG.choice(ROLE.get(m.ctype, ["Master"]))
    place = next((p for top, p in PLACE if depth <= top), "the Endless Below")
    m.surname = "%s, %s of %s" % (ep, role, place)


MINION_LEVELS = 2           # a guardian's minions are this many levels below it


def ascended(sid, level):
    """The form a species would have grown into by `level`."""
    while True:
        evo = SP.SPECIES[sid]["evo"]
        if evo and evo.get("level") and level >= evo["level"]:
            sid = evo["to"]
        else:
            return sid


def guardian_minions(boss, depth):
    """The monsters a guardian calls to its side: one fights beside it, the rest wait to step in."""
    lvl = max(1, boss.level - MINION_LEVELS)
    out = []
    for slot in SP.get(boss.sid)["minions"]:    # each slot of the retinue may be one of several kinds
        m = generate(ascended(RNG.choice(slot.split("|")), lvl), lvl, floor=depth)
        FG.kit_out(m, depth)
        out.append(m)
    return out


def guardian_foes(boss, depth):
    """Everything on the guardian's side of the fight: the guardian first, then its minions."""
    return [boss] + guardian_minions(boss, depth)


def spawn_table(depth, lure=False):
    table = []
    for sid, s in SP.SPECIES.items():
        fl = s["floors"]
        if not fl or s["boss"]:
            continue
        lo, hi = fl
        if depth > MAX_FLOOR:
            ok = hi >= 21 or s["rarity"] in ("Very Rare", "Legendary")
        else:
            ok = lo <= depth <= hi
        if not ok:
            continue
        w = RARITY_WEIGHT[s["rarity"]]
        if lure and s["rarity"] not in ("Common", "Uncommon"):
            w *= 3
        # fade in/out at the edges of a species' range
        if depth <= MAX_FLOOR and (depth == lo or depth == hi) and hi - lo > 2:
            w *= 0.6
        table.append((sid, w))
    return table


def floor_wild(f, lure=False, gleam_odds=160):
    """A wild monster for this floor, following its conditions."""
    if f.depth <= MAX_FLOOR and chance(STRAY_CHANCE * (3 if lure else 1)):
        m = roll_stray(f.depth, gleam_odds)
        if m is not None:
            return m
    m = roll_wild(f.depth + (3 if f.has("migration") else 0), lure, gleam_odds, f.level_bonus)
    if notable_eligible(m) and chance(NOTABLE_CHANCE):
        make_notable(m, f.depth)
    return m


NOTABLE_CHANCE = 0.025      # a common or uncommon armed humanoid that carries something rare
STRAY_CHANCE = 0.01         # a Rare or Very Rare creature far above its usual depths


def roll_stray(depth, gleam_odds=160):
    """A stray: a Rare or Very Rare creature that lives far deeper, wandered up. A couple of levels above
    this floor's monsters, so it's a real fight and a real prize, but at a level the floor can answer."""
    pool = [(sid, RARITY_WEIGHT[s["rarity"]]) for sid, s in SP.SPECIES.items()
            if s["floors"] and not s["boss"] and s["rarity"] in ("Rare", "Very Rare")
            and depth + 3 <= s["floors"][0] <= depth + 10]
    if not pool:
        return None
    sid = weighted_choice(pool)
    m = generate(sid, min(20, wild_level(depth, "Rare") + 1), gleam_odds=gleam_odds, floor=depth)
    FG.kit_out(m, depth)
    m.stray = True
    return m


def notable_eligible(m):
    return (m.rarity in ("Common", "Uncommon") and "weapon" in m.slots() and not m.elite
            and m.ctype.split(" (")[0] in ("Humanoid", "Fey", "Dragon", "Fiend", "Giant"))


def make_notable(m, depth):
    """A notable: an ordinary humanoid carrying a Rare (deeper, sometimes Very Rare) weapon or armour you can
    see, and the makings of a great one: good aptitudes, a level up on its kin, and a star more Potential.
    Strong for its floor and worth binding to keep for the long run, not a monster from deeper down."""
    slot = "armor" if "armor" in m.slots() and chance(0.4) else "weapon"
    rarity = "Very Rare" if depth >= 10 and chance(0.25) else "Rare"
    old = getattr(m, slot)
    base = old if old and not FG.is_forged(old) else (FG.FORGED.get(old, {}).get("base") if old else None)
    iid = FG.forge(base=base, kind=None if base else ("weapon" if slot == "weapon" else "armor"), rarity=rarity,
                   owner=m.name, depth=depth)
    setattr(m, slot, iid)
    m.apt = {a: max(v, 1) for a, v in m.apt.items()}
    if m.potential is not None and m.potential < 5:
        m.breakthrough = max(m.breakthrough, 1)
    m.level = min(20, m.level + 1)
    m.notable = True
    m.attune_best()
    m.restore()
    return iid


def notable_item(m):
    """The rare piece a notable carries (its rarest worn arms), or None."""
    if not getattr(m, "notable", False):
        return None
    worn = [i for s, i in m.worn() if s != "gear" and IT.get(i).get("rarity") in ("Rare", "Very Rare", "Legendary")]
    return worn[0] if worn else None


def roll_wild(depth, lure=False, gleam_odds=160, bonus=0):
    sid = weighted_choice(spawn_table(depth, lure))
    s = SP.get(sid)
    lvl = min(20, wild_level(depth, s["rarity"]) + bonus)
    # wild monsters above their ascension level would have ascended
    evo = s["evo"]
    if evo and evo.get("level") and lvl >= evo["level"] + 2 and chance(0.5):
        sid = RNG.choice([evo["to"]] + evo["alt"]) if evo.get("alt") else evo["to"]
    if lure:
        gleam_odds //= 2
    m = generate(sid, lvl, gleam_odds=gleam_odds, floor=depth)
    FG.kit_out(m, depth)
    return m


PACK_DEPTH = 3             # wild monsters start running in pairs from this floor
PACK_CHANCE = 0.15         # ...on floor PACK_DEPTH, rising to
PACK_CHANCE_DEEP = 0.35    # ...this by PACK_FULL_DEPTH
PACK_FULL_DEPTH = 12


def pack_chance(depth):
    """How often a wild monster has a companion: more often the deeper you go."""
    if depth < PACK_DEPTH:
        return 0.0
    t = min(1.0, (depth - PACK_DEPTH) / float(PACK_FULL_DEPTH - PACK_DEPTH))
    return PACK_CHANCE + (PACK_CHANCE_DEEP - PACK_CHANCE) * t


def pack_bonus(depth):
    """How many levels (or floors) stronger a pack companion can be: none on the first few pack floors,
    then 1 from floor 6, 2 from floor 14 and 3 from floor 22."""
    return 0 if depth < 6 else 1 + (depth - 6) // 8


def maybe_pack(f, e, lure=False, gleam_odds=160):
    """Sometimes a wild monster has a companion, and the two fight you together as a double battle.
    Half the time it's another of its own kind."""
    m = e.data["mon"]
    if e.data.get("lurker") or f.depth < PACK_DEPTH:
        return e
    odds = pack_chance(f.depth)
    if f.has("teeming"):
        odds = min(0.6, odds * 2)
    if not chance(odds):
        return e
    bonus = pack_bonus(f.depth)
    sid, level = m.sid, m.level
    if chance(0.5):             # something else from this floor (rolled here, so it never comes from the next biome)
        other = floor_wild(f, lure, gleam_odds)
        sid, level = other.sid, other.level
    mate = generate(sid, level + RNG.randint(0, bonus), gleam_odds=gleam_odds, floor=f.depth)
    FG.kit_out(mate, f.depth)
    e.data["pack"] = mate
    return e


# ---------------------------------------------------------------- war bands
# A leader and its followers, fought as one team (see data/bands.toml). They turn up in place of a
# lone wild monster, once there are bands that live on this floor.
BAND_CHANCE = 0.12
BAND_DIP = 2                # followers come this many levels (or one more) below the floor's wild level


def _here(sid, depth):
    """Is this kind already roaming by this floor?"""
    fl = SP.get(sid)["floors"]
    return bool(fl) and fl[0] <= depth


def band_table(depth):
    """(faction id, weight) for every faction that can field a band on this floor."""
    out = []
    for bid, b in BANDS.items():
        lo, hi = b["floors"]
        if lo <= depth <= hi and any(_here(s, depth) for s in b["leaders"]) and \
                any(_here(s, depth) for s in b["followers"] + b["pets"]):
            out.append((bid, b["weight"]))
    return out


FACTION_WEIGHT = {}         # set from your reputation before a floor is made: hostile factions turn up more


def band_size(depth):
    """How many follow the leader: two near the top, up to four in the depths."""
    return 2 + (depth >= 9) + (depth >= 16)


def band_name(b, leader):
    noun = RNG.choice(b["nouns"])
    if leader.given:
        return "%s %s" % (leader.given + ("'" if leader.given.endswith("s") else "'s"), noun)
    return "The %s %s" % (RNG.choice(["Black", "Red", "Grey", "Iron", "Bone", "Ash", "Hollow", "Ninth", "Last"]), noun)


def roll_band(depth, gleam_odds=160, bonus=0, faction=None):
    """(leader, followers, name) for a war band on this floor, or None if no faction roams here. The band
    is put together fresh: the strongest leaders already roaming here are likeliest, followers lean the
    same way, and a faction of one people makes everyone that people."""
    table = [(f, w * FACTION_WEIGHT.get(f, 1.0)) for f, w in band_table(depth) if faction is None or f == faction]
    if not table:
        return None
    fid = weighted_choice(table)
    b = BANDS[fid]
    lvl = min(20, wild_level(depth, "Common") + bonus)
    leaders = [s for s in b["leaders"] if _here(s, depth)]
    lead_sid = weighted_choice([(s, (SP.get(s)["floors"][0] + 1) ** 2) for s in leaders])
    pool = [(s, SP.get(s)["floors"][0] + 1) for s in b["followers"] if _here(s, depth)]
    pets = [(s, SP.get(s)["floors"][0] + 1) for s in b["pets"] if _here(s, depth)]
    n = max(2, band_size(depth) - RNG.randint(0, 1))
    picks, npets = [], 0
    for _ in range(n):
        use_pet = pets and npets < 2 and (not pool or chance(0.3))
        sid = weighted_choice(pets if use_pet else pool)
        npets += bool(use_pet)
        picks.append(sid)
    leader = generate(lead_sid, min(20, lvl + b.get("lead", 0)), gleam_odds=gleam_odds, floor=depth)
    followers = [generate(sid, max(1, lvl - BAND_DIP - RNG.randint(0, 1)), gleam_odds=gleam_odds, floor=depth)
                 for sid in picks]
    if b.get("people"):                         # a band of one people: a drow patrol is all drow
        from .monster import give_name
        for m in [leader] + followers:
            if m.people:
                m.people = b["people"]
                give_name(m)
    for m in [leader] + followers:
        FG.kit_out(m, depth)
        m.faction = fid
    return leader, followers, band_name(b, leader)


def maybe_band(f, gleam_odds=160):
    """Sometimes a war band waits where a lone monster would."""
    if not band_table(f.depth) or not chance(BAND_CHANCE):
        return None
    return roll_band(f.depth, gleam_odds, f.level_bonus)


def _load_bands():
    from .datafiles import load, check, where as _w, DataError
    out = {}
    for bid, d in load("bands.toml").items():
        check("bands.toml", bid, d, ("name", "leaders", "followers", "floors", "nouns"),
              ("pets", "weight", "lead", "people", "desc"),
              dict(name=str, leaders=list, followers=list, pets=list, floors=list, nouns=list, weight=(int, float),
                   lead=int, people=str, desc=str))
        for sid in d["leaders"] + d["followers"] + d.get("pets", []):
            if sid not in SP.SPECIES:
                raise DataError("%s: unknown species %r" % (_w("bands.toml", bid), sid))
        if len(d["floors"]) != 2 or not d["followers"] or not d["leaders"]:
            raise DataError("%s: needs floors = [lo, hi], leaders and followers" % _w("bands.toml", bid))
        out[bid] = dict(dict(weight=10, pets=[]), **d)
    return out


BANDS = _load_bands()


def monster_entity(mon, x, y):
    from . import abilities as AB
    ambusher = AB.of(mon).ambusher
    lurker = ambusher and mon.sid == "mimic"
    from .core import RARITY_COLOR
    color = "yellow" if mon.gleaming else RARITY_COLOR[mon.rarity]
    glyph = "&" if lurker else mon.glyph
    return Entity("monster", x, y, glyph, color, dict(mon=mon, cooldown=0, lurker=lurker,
                                                       still=ambusher))


# ==================================================================== generation
def bfs_dist(f, start):
    from collections import deque
    dist = {start: 0}
    q = deque([start])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in dist and f.walkable(*n):
                dist[n] = dist[(x, y)] + 1
                q.append(n)
    return dist


def generate_floor(depth, game):
    f = Floor(depth)
    boss = has_guardian(depth)
    f.layout = LO.choose_layout(depth, boss)
    LO.LAYOUTS[f.layout][1](f)
    if not boss and depth >= 2 and f.layout != "warrens" and chance(0.35):
        LO.add_hazard(f)
    start_room = f.rooms[0]
    f.start = LO.anchor(f, start_room)
    LO.ensure_connected(f, f.start)
    # decorate with rubble/fungus/bones depending on biome
    deco = {1: ",", 2: "_", 3: ":", 4: '"', 5: "'"}[min(5, (min(depth, 25) - 1) // 5 + 1)]
    for r in f.rooms:
        for _ in range(RNG.randint(0, 4)):
            x, y = r.random_point()
            if f.tiles[y][x] == FLOOR:
                f.tiles[y][x] = deco
    dist = bfs_dist(f, f.start)
    far = max(f.rooms[1:], key=lambda r: dist.get(LO.anchor(f, r), 0))
    f.stairs = LO.anchor(f, far)
    f.tiles[f.stairs[1]][f.stairs[0]] = ">"
    f.mods = LO.roll_conditions(depth, boss)
    from .modes import level_bonus
    f.level_bonus = level_bonus(game)
    populate(f, depth, game, start_room, far)
    return f


def populate(f, depth, game, start_room, stairs_room):
    p = game.player
    run = game.run
    lure = run.get("lure", 0) > 0
    gleam_odds = game.gleam_odds(f)
    others = [r for r in f.rooms if r is not start_room]
    # stairs back up (only on the first floor of a run), in a corner of the start room
    if depth == run.get("start_floor"):
        spots = [(x, y) for y in range(start_room.y, start_room.y + start_room.h)
                 for x in range(start_room.x, start_room.x + start_room.w)
                 if f.walkable(x, y) and (x, y) != f.start]
        x, y = min(spots, key=lambda t: (t[1], t[0])) if spots else f.start
        f.entities.append(Entity("exit", x, y, "<", "white", blocks=False))
    # boss guards the stairs
    boss_sid = RNG.choice(SP.BOSSES[depth]) if depth in SP.BOSSES else None
    if is_deep_guardian_floor(depth):
        cycle = game.player.flags.get("deep_cycle", 0) if game is not None and game.player is not None else 0
        boss_sid = deep_guardian_sid(depth, cycle)
    if boss_sid:
        sx, sy = f.stairs
        spot = None
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1)):
            if f.walkable(sx + dx, sy + dy):
                spot = (sx + dx, sy + dy)
                break
        spot = spot or f.free_spot(stairs_room)
        boss = make_guardian(boss_sid, depth, gleam_odds)
        e = Entity("boss", spot[0], spot[1], boss.glyph, "red", dict(mon=boss))
        f.entities.append(e)
        f.boss_alive = True
        if depth != MAX_FLOOR:
            wp = f.free_spot(stairs_room, keep_open=True)
            if wp:
                f.entities.append(Entity("waystone", wp[0], wp[1], "0", "cyan", blocks=True))
    # wild monsters
    n = 6 + depth // 4
    if f.has("teeming"):
        n = n * 3 // 2
    if f.has("sanctuary"):
        n = n * 2 // 3
    for _ in range(n):
        spot = f.free_spot(RNG.choice(others))
        if not spot:
            continue
        band = maybe_band(f, gleam_odds)
        if band:
            e = monster_entity(band[0], *spot)
            e.data["band"], e.data["band_name"] = band[1], band[2]
            f.entities.append(e)
            continue
        mon = floor_wild(f, lure, gleam_odds)
        f.entities.append(maybe_pack(f, monster_entity(mon, *spot), lure, gleam_odds))
    # loot
    for _ in range(RNG.randint(2, 4) + (3 if f.has("hoard") else 0)):
        spot = f.free_spot()
        if spot:
            amt = RNG.randint(5, 15) * (1 + depth // 2)
            f.entities.append(Entity("gold", spot[0], spot[1], "$", "yellow", dict(amount=amt), blocks=False))
    for _ in range(RNG.randint(2, 4)):
        spot = f.free_spot()
        if spot:
            iid = roll_loot(depth, minor=True)
            f.entities.append(Entity("item", spot[0], spot[1], "!", "cyan", dict(item=iid), blocks=False))
    for _ in range(RNG.randint(1, 3) + (RNG.randint(2, 3) if f.has("hoard") else 0) + f.has("trapped")):
        spot = f.free_spot(RNG.choice(others), keep_open=True)
        if spot:
            locked = chance(0.3)
            f.entities.append(Entity("chest", spot[0], spot[1], "&", "red" if locked else "yellow",
                                     dict(locked=locked, depth=depth)))
    # traps
    for _ in range(RNG.randint(2, 3 + depth // 5) * (2 if f.has("trapped") else 1)):
        spot = f.free_spot()
        if spot:
            kind = RNG.choice(["dart", "dart", "fire", "net", "alarm", "pit"])
            f.entities.append(Entity("trap", spot[0], spot[1], "^", "red", dict(trap=kind, dc=12 + depth // 3),
                                     hidden=True, blocks=False))
    # features & NPCs
    feats = []
    if chance(0.3) or f.has("sanctuary"):
        feats.append("fountain")
    if chance(0.25) or f.has("sanctuary"):
        feats.append("shrine")
    if chance(0.3):
        feats.append("peddler")
    if chance(0.2):
        feats.append("hermit")
    if chance(0.2):
        feats.append("wounded")
    if chance(0.15):
        feats.append("cage")
    if chance(0.12):
        feats.append("sphinx")
    if chance(0.3 + (0.1 if depth >= 10 else 0)) or depth in (3, 8, 13, 18, 23):
        feats.append("rival")
    if depth >= 10 and chance(0.15):           # (deeper floors: sometimes a second binder)
        feats.append("rival")
    from . import trainers as TR
    if depth >= TR.CHAMPION_FROM and not has_guardian(depth) and chance(TR.CHAMPION_CHANCE):
        feats.append("champion")
    for ft, odds, lo in (("adventurer", 0.15, 2), ("prisoners", 0.10, 3), ("ritual", 0.08, 4), ("lair", 0.07, 4),
                         ("trader", 0.10, 6), ("slavers", 0.05, 6), ("rift", 0.04, 8)):
        if depth >= lo and chance(odds):
            feats.append(ft)
    for q in p.quests:
        if q["type"] == "rescue" and q["floor"] == depth and not q.get("found"):
            feats.append("lost")
    for ft in feats:
        spot = f.free_spot(RNG.choice(others), keep_open=True)
        if not spot:
            continue
        x, y = spot
        if ft == "fountain":
            f.entities.append(Entity("fountain", x, y, "{", "cyan", dict(used=False)))
        elif ft == "shrine":
            f.entities.append(Entity("shrine", x, y, "_", "yellow", dict(used=False)))
        elif ft == "peddler":
            f.entities.append(Entity("npc", x, y, "@", "yellow", dict(npc="peddler", stock=peddler_stock(depth))))
        elif ft == "hermit":
            f.entities.append(Entity("npc", x, y, "@", "green", dict(npc="hermit", used=False)))
        elif ft == "wounded":
            f.entities.append(Entity("npc", x, y, "@", "red", dict(npc="wounded", used=False,
                                                                   mon=roll_person(depth, -1))))
        elif ft in EVENT_MAKERS:
            ent = EVENT_MAKERS[ft](depth, x, y)
            if ent is not None:
                f.entities.append(ent)
        elif ft == "sphinx":
            f.entities.append(Entity("npc", x, y, "@", "magenta", dict(npc="sphinx", used=False)))
        elif ft == "cage":
            mon = roll_wild(depth + 2 + (3 if f.has("migration") else 0), True, gleam_odds, f.level_bonus)
            f.entities.append(Entity("cage", x, y, "=", "cyan", dict(mon=mon)))
        elif ft == "rival":
            corvin = depth in (3, 8, 13, 18, 23) and not any(e.data.get("corvin") for e in f.entities)
            f.entities.append(make_rival(depth, x, y, corvin=corvin))
        elif ft == "champion":
            from .trainers import make_champion
            f.entities.append(make_champion(depth, x, y))
        elif ft == "lost":
            q = [q for q in p.quests if q["type"] == "rescue" and q["floor"] == depth][0]
            f.entities.append(Entity("npc", x, y, "@", "cyan", dict(npc="lost", who=q["who"], qid=q["id"])))


# ---------------------------------------------------------------- the new encounters
def roll_person(depth, dl=0):
    """A named humanoid (or goblinoid...) of a kind already met by this floor."""
    from .hiring import hireable_sid
    pool = [s for s, d in SP.SPECIES.items() if hireable_sid(s) and d["floors"] and d["floors"][0] <= depth]
    if not pool:
        return None
    sid = weighted_choice([(s, SP.get(s)["floors"][0] + 1) for s in pool])
    m = generate(sid, max(1, min(20, wild_level(depth, "Common") + dl)), gleaming=False, floor=depth)
    FG.kit_out(m, depth)
    return m


def make_adventurer(depth, x, y):
    m = roll_person(depth, 1)
    if m is None:
        return None
    goods = [FG.forge(rarity=FG.roll_rarity(depth + 2, magic=True), depth=depth) for _ in range(RNG.randint(1, 2))]
    return Entity("npc", x, y, "@", "cyan", dict(npc="adventurer", mon=m, goods=goods))


def make_prisoners(depth, x, y):
    band = roll_band(depth)
    captive = roll_person(depth, -2)
    if not band or captive is None:
        return None
    d = dict(npc="prisoners", leader=band[0], band=band[1], band_name=band[2], captive=captive)
    # now and then the "prisoner" is a shapechanger or a spy in disguise (Insight sees through it)
    fakes = [s for s in ("doppelganger", "yuan_ti_infiltrator", "intellect_devourer")
             if SP.get(s)["floors"] and SP.get(s)["floors"][0] <= depth + 2]
    if fakes and chance(0.25):
        imp = generate(RNG.choice(fakes), min(20, wild_level(depth, "Common") + 1), floor=depth)
        FG.kit_out(imp, depth)
        d["impostor"] = imp
    return Entity("npc", x, y, "@", "white", d)


def event_pool(kind):
    return [sid for sid, s in SP.SPECIES.items() if s.get("event") == kind]


SLAVER_FACTIONS = ("drow", "duergar", "outlaws", "goblin_warband", "githyanki")


def make_slavers(depth, x, y):
    """Slavers leading a captive in chains: something that doesn't belong in the dungeon at all."""
    pool = event_pool("captive")
    here = [f for f, w in band_table(depth) if f in SLAVER_FACTIONS]
    band = roll_band(depth, faction=RNG.choice(here)) if here else roll_band(depth)
    if not band or not pool:
        return None
    sid = RNG.choice(pool)
    captive = generate(sid, min(20, wild_level(depth, SP.get(sid)["rarity"]) + 1), floor=depth)
    FG.kit_out(captive, depth)
    return Entity("npc", x, y, "@", "white", dict(npc="slavers", leader=band[0], band=band[1], band_name=band[2],
                                                  captive=captive, price=40 * depth + 60))


def make_rift(depth, x, y):
    """A tear in the air: something from another plane is about to step through."""
    pool = event_pool("rift")
    if not pool:
        return None
    sid = RNG.choice(pool)
    m = generate(sid, min(20, wild_level(depth, SP.get(sid)["rarity"]) + 1), floor=depth)
    return Entity("npc", x, y, "*", "magenta", dict(npc="rift", mon=m))


def make_ritual(depth, x, y):
    from .events import RITUAL_TURNS
    band = roll_band(depth, faction="cult")
    fiends = [s for s, d in SP.SPECIES.items() if d["ctype"] == "Fiend" and d["floors"] and not d["boss"]
              and d["floors"][0] <= depth + 4 and d.get("cr") is not None]
    if not band or not fiends:
        return None
    sid = weighted_choice([(s, SP.get(s)["floors"][0] + 1) for s in fiends])
    fiend = generate(sid, min(20, wild_level(depth, "Common") + 2), elite=True, floor=depth)
    fiend.boss_hp = 1.5
    FG.kit_out(fiend, depth, guardian=True)
    fiend.restore()
    return Entity("npc", x, y, "_", "red", dict(npc="ritual", leader=band[0], band=band[1], band_name=band[2],
                                                fiend=fiend, turns=RITUAL_TURNS))


def make_lair(depth, x, y):
    dragons = [s for s, d in SP.SPECIES.items() if d["ctype"] == "Dragon" and d["floors"] and not d["boss"]
               and d.get("names") == "dragon" and d["floors"][0] <= depth + 3]
    if not dragons:
        return None
    sid = weighted_choice([(s, SP.get(s)["floors"][0] + 1) for s in dragons])
    m = generate(sid, min(20, wild_level(depth, "Common") + 1), floor=depth)
    return Entity("npc", x, y, "D", "yellow", dict(npc="lair", dragon=m, gold=40 * depth + RNG.randint(0, 20 * depth)))


def make_trader(depth, x, y):
    from .names import name_for
    goods = [FG.forge(kind=RNG.choice(["weapon", "armor", "shield"]), rarity=RNG.choice(["Uncommon", "Uncommon", "Rare"]),
                      depth=depth) for _ in range(3)]
    return Entity("npc", x, y, "@", "white", dict(npc="trader", goods=goods, name=name_for("duergar")[0]))


EVENT_MAKERS = {"adventurer": make_adventurer, "prisoners": make_prisoners, "ritual": make_ritual,
                "lair": make_lair, "trader": make_trader, "slavers": make_slavers, "rift": make_rift}


RIVAL_NAMES = ["Hesk the Chalkthief", "Marigold Venn", "Brother Ozric", "Tilda Two-Circles", "Fenwick Drabb",
               "Sable Orrin", "Old Quillon", "Pella of the Lamps", "Dorrit Kask", "Yarrow Finch"]


def make_rival(depth, x, y, corvin=False):
    """A rival binder: a mixed or themed team, trained harder the deeper it is (trainers.py)."""
    from . import trainers as TR
    theme, tname, team = TR.make_rival_team(depth, corvin)
    if corvin:
        name = "Corvin Ashgrave"
        data = dict(npc="rival", name=name, team=team, reward=60 + depth * 25, corvin=True, double=depth >= 13,
                    quote="So you're still crawling around down here? Let's see what you've bound.",
                    quote_lose="Tch. Lucky dice. I'll be waiting deeper down.")
        return Entity("npc", x, y, "@", "red", data)
    name = tname or RNG.choice(RIVAL_NAMES)
    data = dict(npc="rival", name=name, team=team, reward=30 + depth * 15 + (10 * depth if theme else 0),
                theme=theme or "", double=len(team) >= 2 and chance(0.5),
                quote=RNG.choice(["A fellow binder! Show me your circle-work!",
                                  "These depths are mine. Prove you deserve them.",
                                  "I've been itching for a real fight. Draw your chalk!"] + (
                    ["My %s are the finest on this floor. Care to test that?" % TR_WORD.get(theme, "monsters")]
                    if theme else [])),
                quote_lose=RNG.choice(["Well fought. Here, take this.", "My circles... broken...",
                                       "I'll stick to the shallows for a while."]))
    return Entity("npc", x, y, "@", "magenta", data)


TR_WORD = dict(beast="beasts", dead="dead", fiend="fiends", web="spiders", forge="constructs", green="growing things",
               wyrm="drakes", mind="horrors", folk="fighters")


LOOT_MINOR = [("healing_draught", 30), ("greater_draught", 10), ("antitoxin", 8), ("smelling_salts", 6),
              ("clay_vessel", 18), ("silver_vessel", 8), ("honey_bait", 10), ("torch", 6), ("revival_feather", 5),
              ("trail_rations", 8), ("binding_net", 5), ("cracked_vessel", 8)]
LOOT_MAJOR = [("superior_draught", 10), ("greater_draught", 15), ("revival_feather", 12), ("focus_elixir", 8),
              ("runed_vessel", 10), ("silver_vessel", 14), ("lullaby_vessel", 6), ("dusk_vessel", 5),
              ("verdant_vessel", 5), ("sleep_dust", 6), ("recall_scroll", 6), ("lure_incense", 5),
              ("panacea", 5), ("astral_vessel", 2), ("tincture_of_growth", 1.5), ("sovereign_seal", 0.4),
              ("heartwood_seed", 1), ("moonstone", 1), ("ember_core", 0.8),
              ("storm_shard", 0.8), ("titan_core", 0.5), ("dream_pearl", 0.6),
              ("eternal_flame", 0.25), ("phoenix_ash", 2), ("alchemist_fire", 5),
              ("skeleton_key", 4), ("animate_dead", 0.6)]


def roll_loot(depth, minor=False):
    table = LOOT_MINOR if minor or (depth < 4 and chance(0.6)) else LOOT_MAJOR
    if table is LOOT_MAJOR and chance(0.08):
        return roll_gear(depth)
    return weighted_choice(table)


def roll_gear(depth):
    """A piece of monster gear: the rare kinds get likelier the deeper you are. Half the time it's a
    one-of-a-kind magic piece from the forge."""
    if chance(0.5):
        return FG.forge(rarity=FG.roll_rarity(depth, magic=True), depth=depth)
    if chance(min(0.6, depth / 30.0)):
        return RNG.choice(IT.LOOT_GEAR)
    return RNG.choice([i for i in IT.GEAR_STOCK if IT.get(i).get("unlock", 0) <= depth + 3])


def peddler_stock(depth):
    pool = ["healing_draught", "greater_draught", "revival_feather", "silver_vessel", "runed_vessel",
            "lullaby_vessel", "quick_vessel", "recall_scroll", "smoke_bomb", "sleep_dust", "lure_incense",
            "focus_elixir", "panacea", "superior_draught", "honey_bait", "wyrm_vessel", "dusk_vessel",
            "heartwood_seed", "moonstone", "ember_core", "storm_shard", "animate_dead"]
    picks = RNG.sample(pool, 6)
    if chance(0.6):
        picks.append(roll_gear(depth + 5))
    return picks
