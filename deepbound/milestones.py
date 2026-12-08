"""Milestones: goals between the guardians, each with a small gold reward.

Earned milestones live in player.flags["milestones"] (id -> the trip it was earned on). check() is called
at the moments that can earn one (a bind, a battle won, coming home, a new floor) with what just happened;
counts that build up over time (the Bestiary, rivals beaten) are worked out from the player each time.
Nothing here rolls dice, so replays earn the same milestones at the same moments.
"""
from . import history as HI
from . import species as SP
from .core import MAX_FLOOR

RARE_UP = ("Rare", "Very Rare", "Legendary")


def _dex(n):
    return lambda g: (g.player.bound_species(), n)


def _dex_share(share):
    return lambda g: (g.player.bound_species(), max(1, round(len(SP.SPECIES) * share)))


def _deepest(n):
    return lambda g: (g.player.deepest, n)


def _safe_streak(g):
    run = 0
    for t in HI.trips(g.player):
        if t["how"] != "home":
            break
        run += 1
    return run, 10


def _bond(g):
    p = g.player
    return max([m.bond_level for m in p.party + p.vault] or [0]), 3      # 3 = Loyal


# id: (name, what earns it, gold, progress(game) -> (have, need) or None for event-earned ones)
MILESTONES = {
    "first_bind":     ("First binding", "Bind your first wild monster.", 25,
                       lambda g: (g.player.stats.get("bound", 0), 1)),
    "rare":           ("A Rare catch", "Bind a Rare monster (or rarer).", 75, None),
    "very_rare":      ("Something special", "Bind a Very Rare monster.", 200, None),
    "legendary":      ("Legend in a vessel", "Bind a Legendary monster.", 500, None),
    "gleaming":       ("It glitters", "Bind a Gleaming monster.", 300, None),
    "full_party":     ("A full party", "Have six monsters in your party.", 50,
                       lambda g: (len(g.player.party), 6)),
    "dex_10":         ("Ten kinds", "Bind ten different kinds of monster.", 100, _dex(10)),
    "dex_quarter":    ("A quarter of the Bestiary", "Bind a quarter of all kinds of monster.", 250,
                       _dex_share(0.25)),
    "dex_half":       ("Bestiary half full", "Bind half of all kinds of monster.", 600, _dex_share(0.5)),
    "dex_full":       ("Every last one", "Bind every kind of monster in the Undervault.", 2000, _dex_share(1.0)),
    "first_guardian": ("Guardian slayer", "Beat (or bind) a floor's guardian.", 150,
                       lambda g: (len(g.player.bosses), 1)),
    "flawless":       ("Not a scratch", "Beat a guardian without any of your monsters fainting.", 300, None),
    "all_guardians":  ("Every guardian", "Beat the guardians of floors 5, 10, 15 and 20.", 400,
                       lambda g: (len([f for f in g.player.bosses if f < MAX_FLOOR]), 4)),
    "victory":        ("The bottom of the Undervault", "Beat the last guardian, on floor 25.", 1000,
                       lambda g: (int(bool(g.player.flags.get("victory"))), 1)),
    "floor_10":       ("Into the deep", "Reach floor 10.", 75, _deepest(10)),
    "floor_20":       ("Deeper still", "Reach floor 20.", 200, _deepest(20)),
    "floor_30":       ("Below the bottom", "Reach floor 30, past the last guardian.", 500, _deepest(30)),
    "floor_40":       ("Where no map goes", "Reach floor 40.", 1000, _deepest(40)),
    "haul":           ("A heavy purse", "Bring 1,000 gold home from a single trip.", 150, None),
    "long_dive":      ("Long dive", "Go down six floors in one trip and come home safe.", 150, None),
    "streak":         ("Careful binder", "Come home safe from ten trips in a row.", 200, _safe_streak),
    "pair":           ("Two against two", "Win a battle against a wild pair.", 50, None),
    "rivals":         ("Rival of rivals", "Beat five rival binders.", 200,
                       lambda g: (g.player.stats.get("rivals", 0), 5)),
    "loyal":          ("Loyal friend", "Raise a monster's bond to Loyal.", 200, _bond),
    "deep_challenge": ("Deep champion", "Complete a deep challenge, below floor 25.", 400, None),
}


def earned(player):
    return player.flags.setdefault("milestones", {})


def progress(game, mid):
    fn = MILESTONES[mid][3]
    return fn(game) if fn else None


def check(game, event=None, **ctx):
    """Award any milestones now earned. event says what just happened ("bind", "battle", "home"...),
    with details in ctx. Returns the ids awarded."""
    p = game.player
    if p is None:
        return []
    got = earned(p)
    new = []

    def award(mid):
        if mid not in got and mid not in new:
            new.append(mid)
    for mid, (_, _, _, fn) in MILESTONES.items():
        if fn is not None:
            have, need = fn(game)
            if have >= need:
                award(mid)
    if event == "bind":
        m = ctx["mon"]
        if m.rarity in RARE_UP:
            award("rare")
        if m.rarity in ("Very Rare", "Legendary"):
            award("very_rare")
        if m.rarity == "Legendary":
            award("legendary")
        if m.gleaming:
            award("gleaming")
    elif event == "battle":
        b = ctx["battle"]
        if ctx["result"] == "win" and b.kind == "wild" and b.double:
            award("pair")
        if ctx["result"] in ("win", "bound") and b.kind == "boss" and not ctx.get("fainted"):
            award("flawless")
    elif event == "home":
        if ctx.get("gold", 0) >= 1000:
            award("haul")
        if ctx.get("floors", 0) >= 6:
            award("long_dive")
    elif event == "deep_challenge":
        award("deep_challenge")
    for mid in new:
        name, desc, gold, _ = MILESTONES[mid]
        if hasattr(game.ui, "cue"):
            game.ui.cue("milestone")
        got[mid] = p.runs
        p.gold += gold
        game.ui.dialog("Milestone!", "{yellow}%s{/}\n%s\n\nReward: {yellow}%d gold{/}, waiting in your purse."
                       "\n\n{gray}See all milestones in your History (h).{/}" % (name, desc, gold))
        game.ui.log("{yellow}Milestone:{/} %s {gray}(+%d gold){/}" % (name, gold))
    return new
