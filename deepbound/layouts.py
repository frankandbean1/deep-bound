"""Floor variety: map layouts, impassable terrain and floor conditions.

A layout carves tiles into a Floor and fills floor.rooms with rectangles that are fully open
(spawning and the start and stairs use them). generate_floor in dungeon.py picks a layout for
the biome, may add a band of hazard terrain, then makes sure every room is reachable.
"""
from collections import deque

from .core import RNG, chance, weighted_choice, MAX_FLOOR

WALL, FLOOR, HAZARD = "#", ".", "~"


# ==================================================================== layouts
class Room:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h

    @property
    def center(self):
        return (self.x + self.w // 2, self.y + self.h // 2)

    def intersects(self, o, pad=1):
        return not (self.x + self.w + pad <= o.x or o.x + o.w + pad <= self.x or
                    self.y + self.h + pad <= o.y or o.y + o.h + pad <= self.y)

    def random_point(self):
        return (RNG.randint(self.x, self.x + self.w - 1), RNG.randint(self.y, self.y + self.h - 1))

    def to_list(self):
        return [self.x, self.y, self.w, self.h]


def _dims(f):
    return len(f.tiles[0]), len(f.tiles)


def carve_room(f, r):
    for y in range(r.y, r.y + r.h):
        for x in range(r.x, r.x + r.w):
            f.tiles[y][x] = FLOOR


def carve_h(f, x0, x1, y):
    for x in range(min(x0, x1), max(x0, x1) + 1):
        f.tiles[y][x] = FLOOR


def carve_v(f, y0, y1, x):
    for y in range(min(y0, y1), max(y0, y1) + 1):
        f.tiles[y][x] = FLOOR


def connect(f, a, b):
    (x0, y0), (x1, y1) = a.center, b.center
    if chance(0.5):
        carve_h(f, x0, x1, y0)
        carve_v(f, y0, y1, x1)
    else:
        carve_v(f, y0, y1, x0)
        carve_h(f, x0, x1, y1)


def place_rooms(f, target, wr, hr, tries=300):
    W, H = _dims(f)
    for _ in range(tries):
        if len(f.rooms) >= target:
            break
        w, h = RNG.randint(*wr), RNG.randint(*hr)
        x, y = RNG.randint(1, W - w - 2), RNG.randint(1, H - h - 2)
        r = Room(x, y, w, h)
        if any(r.intersects(o) for o in f.rooms):
            continue
        f.rooms.append(r)


def link_rooms(f, extra=(2, 4)):
    rooms = sorted(f.rooms, key=lambda r: r.center[0])
    for a, b in zip(rooms, rooms[1:]):
        connect(f, a, b)
    for _ in range(RNG.randint(*extra)):
        connect(f, RNG.choice(f.rooms), RNG.choice(f.rooms))


def layout_halls(f):
    """Rooms joined by corridors: the classic delve."""
    place_rooms(f, RNG.randint(9, 13), (5, 13), (4, 7))
    for r in f.rooms:
        carve_room(f, r)
    link_rooms(f)


def layout_pillared(f):
    """A few great halls held up by rows of pillars."""
    place_rooms(f, RNG.randint(4, 6), (12, 20), (7, 10))
    for r in f.rooms:
        carve_room(f, r)
    link_rooms(f, (1, 2))
    for r in f.rooms:
        cx, cy = r.center
        for y in range(r.y + 2, r.y + r.h - 2, 3):
            for x in range(r.x + 2, r.x + r.w - 2, 3):
                if x != cx and y != cy:
                    f.tiles[y][x] = WALL


def layout_caverns(f):
    """Natural caves grown by cellular automaton, with a few open chambers."""
    W, H = _dims(f)
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            f.tiles[y][x] = WALL if chance(0.45) else FLOOR
    for _ in range(4):
        nxt = [row[:] for row in f.tiles]
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                walls = sum(f.tiles[y + dy][x + dx] == WALL for dy in (-1, 0, 1) for dx in (-1, 0, 1))
                nxt[y][x] = WALL if walls >= 5 else FLOOR
        f.tiles = nxt
    place_rooms(f, RNG.randint(8, 11), (3, 7), (3, 5))
    for r in f.rooms:
        carve_room(f, r)


def layout_warrens(f):
    """Twisting tunnels dug by something with too many legs, opening into small burrows."""
    W, H = _dims(f)
    cells = [(x, y) for y in range(1, H - 1, 2) for x in range(1, W - 1, 2)]
    start = RNG.choice(cells)
    f.tiles[start[1]][start[0]] = FLOOR
    stack, seen = [start], {start}
    while stack:
        x, y = stack[-1]
        nbrs = [(x + dx, y + dy) for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2))
                if 1 <= x + dx < W - 1 and 1 <= y + dy < H - 1 and (x + dx, y + dy) not in seen]
        if not nbrs:
            stack.pop()
            continue
        nx, ny = RNG.choice(nbrs)
        f.tiles[(y + ny) // 2][(x + nx) // 2] = FLOOR
        f.tiles[ny][nx] = FLOOR
        seen.add((nx, ny))
        stack.append((nx, ny))
    # knock through some walls so the warren has loops, not just dead ends
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if f.tiles[y][x] == WALL and chance(0.08):
                horiz = f.tiles[y][x - 1] == FLOOR and f.tiles[y][x + 1] == FLOOR
                vert = f.tiles[y - 1][x] == FLOOR and f.tiles[y + 1][x] == FLOOR
                if horiz != vert:
                    f.tiles[y][x] = FLOOR
    place_rooms(f, RNG.randint(7, 9), (3, 6), (3, 4))
    for r in f.rooms:
        carve_room(f, r)


LAYOUTS = {
    "halls": ("Halls", layout_halls),
    "pillared": ("Pillared Halls", layout_pillared),
    "caverns": ("Caverns", layout_caverns),
    "warrens": ("Warrens", layout_warrens),
}

# layout weights per biome (1-5 by floor band, 6 = the Endless Below)
BIOME_LAYOUTS = {
    1: dict(halls=4, caverns=3, warrens=2, pillared=1),
    2: dict(halls=3, pillared=3, warrens=3, caverns=1),
    3: dict(halls=3, pillared=3, caverns=2, warrens=1),
    4: dict(caverns=4, halls=2, warrens=2, pillared=1),
    5: dict(caverns=3, halls=2, pillared=2, warrens=2),
    6: dict(halls=1, caverns=1, pillared=1, warrens=1),
}

# what the impassable terrain is in each biome, and its colour
HAZARDS = {1: ("deep water", "blue"), 2: ("black water", "blue"), 3: ("lava", "red"),
           4: ("a shimmering rift", "magenta"), 5: ("the void", "magenta"), 6: ("the void", "magenta")}


def biome_index(depth):
    return 6 if depth > MAX_FLOOR else (depth - 1) // 5 + 1


def choose_layout(depth, boss=False):
    if boss:
        return RNG.choice(["halls", "pillared"])
    return weighted_choice(list(BIOME_LAYOUTS[biome_index(depth)].items()))


# ==================================================================== terrain
def add_hazard(f):
    """A meandering band of impassable (but see-through) terrain across the floor."""
    W, H = _dims(f)
    if chance(0.5):
        y = RNG.randint(H // 4, 3 * H // 4)
        for x in range(1, W - 1):
            y = max(2, min(H - 3, y + RNG.choice((-1, 0, 0, 1))))
            for t in range(RNG.choice((1, 2, 2, 3))):
                if f.tiles[y + t - 1][x] == FLOOR:
                    f.tiles[y + t - 1][x] = HAZARD
    else:
        x = RNG.randint(W // 4, 3 * W // 4)
        for y in range(1, H - 1):
            x = max(2, min(W - 3, x + RNG.choice((-1, 0, 0, 1))))
            for t in range(RNG.choice((2, 2, 3, 4))):
                if f.tiles[y][x + t - 1] == FLOOR:
                    f.tiles[y][x + t - 1] = HAZARD
    # a pool or two
    for _ in range(RNG.randint(0, 2)):
        r = RNG.choice(f.rooms)
        cx, cy = r.random_point()
        for dy in (-1, 0, 1):
            for dx in (-2, -1, 0, 1, 2):
                if f.in_bounds(cx + dx, cy + dy) and f.tiles[cy + dy][cx + dx] == FLOOR and chance(0.7):
                    f.tiles[cy + dy][cx + dx] = HAZARD


def anchor(f, r):
    """An open tile in the room, as close to its centre as possible."""
    cx, cy = r.center
    best = None
    for y in range(r.y, r.y + r.h):
        for x in range(r.x, r.x + r.w):
            if f.tiles[y][x] != WALL and f.tiles[y][x] != HAZARD:
                d = abs(x - cx) + abs(y - cy)
                if best is None or d < best[0]:
                    best = (d, (x, y))
    if best is None:
        f.tiles[cy][cx] = FLOOR
        return (cx, cy)
    return best[1]


def reachable(f, start):
    seen = {start}
    q = deque([start])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in seen and f.walkable(*n):
                seen.add(n)
                q.append(n)
    return seen


def ensure_connected(f, start):
    """Tunnel (or bridge) from every room that can't be reached to the nearest reachable tile, then
    wall up any open pocket that is still cut off."""
    reach = reachable(f, start)
    for r in f.rooms:
        a = anchor(f, r)
        if a in reach:
            continue
        tx, ty = min(reach, key=lambda t: abs(t[0] - a[0]) + abs(t[1] - a[1]))
        if chance(0.5):
            carve_h(f, a[0], tx, a[1])
            carve_v(f, a[1], ty, tx)
        else:
            carve_v(f, a[1], ty, a[0])
            carve_h(f, a[0], tx, ty)
        reach = reachable(f, start)
    W, H = _dims(f)
    for y in range(H):
        for x in range(W):
            if f.tiles[y][x] == FLOOR and (x, y) not in reach:
                f.tiles[y][x] = WALL


# ==================================================================== floor conditions
# id: (name, description shown on arrival)
CONDITIONS = {
    "lightless": ("Lightless", "The dark here swallows lamplight. Your light radius is 2 shorter."),
    "teeming": ("Teeming", "The floor crawls with life. Half again as many wild monsters."),
    "hoard": ("Hoard", "Something has been hoarding down here. Extra chests and gold."),
    "gleaming_vein": ("Gleaming Vein", "A vein of strange light runs through the rock. Gleaming monsters are "
                                       "three times as common."),
    "blood_moon": ("Blood Moon", "A red glow seeps from above. Battles turn frenzied from round 6, not 10."),
    "sanctuary": ("Sanctuary", "An old warding still holds. A fountain and a shrine, and fewer monsters."),
    "migration": ("Migration", "Creatures from deeper down have wandered up. Wild monsters come from 3 floors "
                               "deeper."),
    "trapped": ("Trapped", "Whoever built this floor did not want visitors. Twice the traps, and an extra chest."),
    "restless": ("Restless", "Nothing here stays dead or gone for long. Wild monsters return twice as fast."),
}


def roll_conditions(depth, boss=False):
    """Most floors have no condition; deeper floors sometimes have two. Guardian floors never do,
    so guardian fights stay as tuned."""
    if boss or depth < 3:
        return []
    out = []
    if chance(0.35):
        out.append(RNG.choice(sorted(CONDITIONS)))
        if depth >= 12 and chance(0.2):
            second = RNG.choice([c for c in sorted(CONDITIONS) if c not in out])
            out.append(second)
    return out
