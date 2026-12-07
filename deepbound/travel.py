"""Pathfinding for auto-explore and travel-to-stairs.

Paths only cross tiles the player has already seen, never step on known traps or the
way-back-up exit, and route around anything that blocks (monsters, chests, people).
"""
from collections import deque

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))
FEATURES = ("chest", "fountain", "shrine", "waystone", "cage", "npc", "boss")


def _avoid(f):
    """Tiles a path must not cross (unless they are the goal)."""
    bad = set()
    for e in f.entities:
        if e.kind == "trap" and not e.hidden:
            bad.add((e.x, e.y))
        elif e.kind == "exit" or e.blocks:
            bad.add((e.x, e.y))
    return bad


def bfs(game, goal_fn):
    """Shortest known path from the player to the nearest tile where goal_fn is true.
    Returns a list of tiles (excluding the start), [] if already there, or None."""
    f = game.floor
    start = tuple(game.pos)
    if goal_fn(start):
        return []
    avoid = _avoid(f)
    prev = {start: None}
    q = deque([start])
    while q:
        cur = q.popleft()
        for dx, dy in DIRS:
            n = (cur[0] + dx, cur[1] + dy)
            if n in prev or not f.walkable(*n) or not f.explored[n[1]][n[0]]:
                continue
            prev[n] = cur
            if goal_fn(n):
                path = [n]
                while prev[path[-1]] != start:
                    path.append(prev[path[-1]])
                return list(reversed(path))
            if n in avoid:
                continue
            q.append(n)
    return None


def threats(game):
    """Wild monsters in sight that could come after you (not lurkers, not called legendaries,
    not the guardian, which never leaves the stairs)."""
    f = game.floor
    return [e for e in f.entities
            if e.kind == "monster" and (e.x, e.y) in f.visible
            and not e.data.get("lurker") and not e.data.get("still")]


def frontier(game, x, y):
    f = game.floor
    if not f.walkable(x, y):
        return False
    for dx, dy in DIRS:
        nx, ny = x + dx, y + dy
        if f.in_bounds(nx, ny) and not f.explored[ny][nx]:
            return True
    return False


def explore_path(game):
    """Next leg of auto-explore: loose gold and items you have seen first, then the nearest
    unexplored edge of the map."""
    f = game.floor
    loot = {(e.x, e.y) for e in f.entities
            if e.kind in ("gold", "item") and f.explored[e.y][e.x]}
    if loot:
        p = bfs(game, lambda t: t in loot)
        if p:
            return p
    avoid = _avoid(f)        # never aim at a blocked tile (a shrine, a chest) as the edge to explore from
    return bfs(game, lambda t: t not in avoid and frontier(game, *t))


def stairs_path(game):
    f = game.floor
    sx, sy = f.stairs
    if not f.explored[sy][sx]:
        return None
    return bfs(game, lambda t: t == (sx, sy))


def visible_features(game):
    f = game.floor
    return {id(e) for e in f.entities if e.kind in FEATURES and (e.x, e.y) in f.visible}
