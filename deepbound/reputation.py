"""Reputation: the war bands' factions remember what you did (player.flags["rep"]: faction -> -5..+5).

Crushing one of their bands, freeing their prisoners or breaking their ritual costs standing; talking a band
down, or taking one of its members into your pay, earns it. A hostile faction (-3 or worse) sends its bands
more often, sometimes hunts you down on a new floor, and is harder to talk down; a friendly one (+3 or
better) lets you pass, and may share draughts, mark the way down or lend you a blade.
"""
from .core import RNG

LOW, HIGH = -5, 5
HOSTILE, FRIENDLY = -3, 3
NAMES = [(-4, "Hated", "red"), (-2, "Hostile", "red"), (-1, "Wary", "yellow"), (0, "Unknown", "gray"),
         (1, "Tolerated", "white"), (3, "Friendly", "green"), (5, "Allied", "cyan")]


def get(player, faction):
    return player.flags.get("rep", {}).get(faction, 0)


def standing(n):
    """("Hostile", "red") for a reputation value."""
    for top, name, color in NAMES:
        if n <= top:
            return name, color
    return NAMES[-1][1:]


def change(game, faction, delta, why=""):
    """Move a faction's opinion of you, and say so when its standing changes."""
    if not faction:
        return
    from .dungeon import BANDS
    p = game.player
    rep = p.flags.setdefault("rep", {})
    old = rep.get(faction, 0)
    new = max(LOW, min(HIGH, old + delta))
    rep[faction] = new
    if standing(new)[0] != standing(old)[0]:
        name, color = standing(new)
        game.ui.log("{%s}The %s now count you %s%s.{/}" % (color, BANDS[faction]["name"], name.lower(),
                                                           " (%s)" % why if why else ""))


def faction_of(e_or_mon):
    """The faction of a band entity or monster ("" for a lone wild monster)."""
    m = getattr(e_or_mon, "mon", e_or_mon)
    return getattr(m, "faction", "") or ""


def weights(player):
    """How often each faction's bands turn up: hostile factions twice as often, friendly ones half."""
    out = {}
    for f, n in player.flags.get("rep", {}).items():
        out[f] = 2.0 if n <= HOSTILE else (0.5 if n >= FRIENDLY else 1.0)
    return out


def hostile(player):
    return [f for f, n in player.flags.get("rep", {}).items() if n <= HOSTILE]


def friendly_help(game, e):
    """A friendly band you bump into lets you pass and offers a little help. Returns True (no fight)."""
    from .dungeon import BANDS
    p = game.player
    f = faction_of(e)
    lead = e.mon
    name = e.data.get("band_name") or "the band"
    k = game.ui.choose("%s (%s) know you as a friend of the %s." % (name, lead.kind_name, BANDS[f]["name"]),
                       ["Pass in peace", "Ask them for help on the road", "Fight them anyway"])
    if k == 2:
        change(game, f, -2, "you turned on friends")
        return False
    game.floor.entities.remove(e)
    if k == 1:
        gift = RNG.choice(["draughts", "map", "draughts"])
        if gift == "draughts":
            p.add_item("greater_draught", 2)
            game.ui.log("{green}%s presses two Greater Draughts into your hands.{/}" % lead.name)
        else:
            game.floor.reveal_all()
            game.mark_stairs()
            game.update_fov()
            game.ui.log("{green}%s sketches the way down on your map.{/}" % lead.name)
    else:
        game.ui.log("{green}%s nods you past.{/}" % name)
    return True
