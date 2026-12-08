"""Run history: one entry per trip into the Undervault, kept with the save, and the totals the History
screen shows (press h on the map).

An entry says where the trip started, the deepest floor it reached, how it ended (home safe, or the team
wiped out, and by what), and what it brought: gold, monsters bound and defeated. The list keeps the last
KEEP trips; the totals count every trip.
"""

KEEP = 200


def record(game, how, gold, fell_to=None):
    """Add the trip that just ended. how: "home" or "wipe"; gold: banked (home) or lost (wipe)."""
    p = game.player
    r = game.run or {}
    entry = dict(n=p.runs, start=r.get("start_floor", 1), deepest=max(r.get("deepest", 0), game.floor_no),
                 end=game.floor_no, how=how, gold=gold, bound=r.get("bound", 0), defeated=r.get("defeated", 0),
                 daily=r.get("daily"), challenges=list(r.get("challenges", [])))
    if how == "wipe":
        entry["fell_to"] = fell_to or r.get("fell_to") or "the dangers of the deep"
    hist = p.flags.setdefault("history", [])
    hist.append(entry)
    del hist[:-KEEP]
    tot = p.flags.setdefault("history_totals", dict(trips=0, home=0, wipes=0, gold=0, bound=0, defeated=0,
                                                    killers={}, wipe_floors={}))
    tot["trips"] += 1
    tot["bound"] += entry["bound"]
    tot["defeated"] += entry["defeated"]
    if how == "wipe":
        tot["wipes"] += 1
        k = entry["fell_to"]
        tot["killers"][k] = tot["killers"].get(k, 0) + 1
        f = str(entry["end"])
        tot["wipe_floors"][f] = tot["wipe_floors"].get(f, 0) + 1
    else:
        tot["home"] += 1
        tot["gold"] += gold
    return entry


def trips(player):
    """The recorded trips, newest first."""
    return list(reversed(player.flags.get("history", [])))


def totals(player):
    return player.flags.get("history_totals") or dict(trips=0, home=0, wipes=0, gold=0, bound=0, defeated=0,
                                                      killers={}, wipe_floors={})


def describe_foes(b):
    """What beat you in battle b, in a few words ("a wild Bogtoad", "Rival Corvin", "the Hollow Abbot")."""
    names = [m.name for m in b.foe_list]
    if b.kind == "trainer":
        return "Rival %s" % b.trainer["name"]
    if b.kind == "boss":
        return "the guardian %s" % names[0] if not names[0].startswith("The ") else names[0][0].lower() + \
            names[0][1:]
    if len(names) > 1:
        return "a wild pair (%s)" % " and ".join(names)
    return "a wild %s" % names[0]
