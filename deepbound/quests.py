"""Guild contracts posted by Captain Ysolde."""
from .core import RNG, chance, MAX_FLOOR
from . import species as SP
from . import dungeon as DG
from . import items as IT

WHO = ["Delver Aldous", "young Pim", "Sister Neve", "the cartographer Ottaline", "Brannoc the Bold",
       "Wren Hollis", "a Guild runner", "Ysolde's nephew Teo", "the scholar Merrow", "Old Gant"]
MAX_ACTIVE = 3


def _reach(p):
    return max(5, min(MAX_FLOOR, p.deepest + 3))


def _new_id():
    return "q%06x" % RNG.randint(0, 0xFFFFFF)


def make_quest(game):
    p = game.player
    reach = _reach(p)
    kinds = [("bind_species", 30), ("bind_type", 14), ("slay_type", 18), ("delve", 12), ("rescue", 14),
             ("boss", 8), ("gleam", 3)]
    from .core import weighted_choice
    k = weighted_choice(kinds)
    q = dict(id=_new_id(), type=k, have=0, need=1, done=False, reward_gold=0, reward_items=[])
    if k == "bind_species":
        cands = [s for s in SP.SPECIES.values() if s["floors"] and s["floors"][0] <= reach
                 and s["rarity"] in ("Common", "Uncommon", "Rare") and not s["boss"]]
        s = RNG.choice(cands)
        q.update(sid=s["id"], title="Bind a %s" % s["name"],
                 desc="A collector wants a living %s. Bind one (it can be found around floors %d-%d)." % (
                     s["name"], s["floors"][0], min(MAX_FLOOR, s["floors"][1])),
                 reward_gold=int({"Common": 70, "Uncommon": 130, "Rare": 260}[s["rarity"]] * (1 + s["floors"][0] / 12)))
        if s["rarity"] == "Rare":
            q["reward_items"] = ["runed_vessel"]
    elif k == "bind_type":
        types = sorted({s["ctype"] for s in SP.SPECIES.values() if s["floors"] and s["floors"][0] <= reach})
        ct = RNG.choice(types)
        q.update(ctype=ct, title="Bind any %s" % ct, desc="The Arcanist needs a bound %s to study." % ct,
                 reward_gold=110 + 10 * p.deepest, reward_items=["silver_vessel"])
    elif k == "slay_type":
        types = sorted({s["ctype"] for s in SP.SPECIES.values() if s["floors"] and s["floors"][0] <= reach})
        ct = RNG.choice(types)
        n = RNG.randint(4, 7)
        q.update(ctype=ct, need=n, title="Cull %d %s monsters" % (n, ct),
                 desc="Too many %ss are pushing up toward the town. Defeat %d of them in battle." % (ct.lower(), n),
                 reward_gold=int(22 * n * (1 + p.deepest / 10)))
    elif k == "delve":
        target = min(MAX_FLOOR, max(3, p.deepest + RNG.randint(1, 3)))
        q.update(floor=target, title="Reach floor %d" % target,
                 desc="The Guild wants fresh maps. Reach floor %d of the Undervault." % target,
                 reward_gold=50 * target, reward_items=["greater_draught"])
    elif k == "rescue":
        deep = min(p.deepest, MAX_FLOOR)       # (past the last guardian the floors go on forever)
        fl = RNG.randint(max(1, deep - 4), min(MAX_FLOOR, max(3, deep + 2)))
        who = RNG.choice(WHO)
        q.update(floor=fl, who=who, found=False, title="Rescue %s (floor %d)" % (who, fl),
                 desc="%s went missing on floor %d. Find them and bring them home alive." % (who[0].upper() + who[1:], fl),
                 reward_gold=80 + 25 * fl, reward_items=[RNG.choice(["revival_feather", "focus_elixir", "lure_incense"])])
    elif k == "boss":
        nxt = [f for f in sorted(SP.BOSSES) if f <= max(5, p.deepest + 5)]
        if p.flags.get("victory"):                  # after the win, the deep guardians post bounties too
            nxt = [f for f in nxt if f == MAX_FLOOR] + [f for f in range(MAX_FLOOR + DG.DEEP_EVERY, p.deepest + 6,
                                                                       DG.DEEP_EVERY)]
        fl = RNG.choice(nxt)
        if DG.is_deep_guardian_floor(fl):
            names = SP.get(DG.deep_guardian_sid(fl, p.flags.get("deep_cycle", 0)))["name"]
        else:
            names = " or ".join(SP.get(b)["name"] for b in SP.BOSSES[fl])
        q.update(floor=fl, title="Bounty: Guardian of floor %d" % fl,
                 desc="Defeat (or bind!) the guardian of floor %d. Scouts report %s." % (fl, names),
                 reward_gold=250 * (fl // 5) + 100, reward_items=["astral_vessel" if fl >= 15 else "runed_vessel"])
    elif k == "gleam":
        q.update(title="Bind a Gleaming monster",
                 desc="A noble will pay a fortune for any Gleaming monster, bound alive. Good luck - you'll need it.",
                 reward_gold=900, reward_items=["astral_vessel", "lure_incense"])
    return q


def refresh_offers(game, partial=False):
    p = game.player
    if partial:
        keep = [q for q in p.offers if chance(0.5)]
    else:
        keep = []
    while len(keep) < 4:
        q = make_quest(game)
        if any(o["title"] == q["title"] for o in keep + p.quests):
            continue
        keep.append(q)
    p.offers = keep


def accept(game, q):
    p = game.player
    if len(p.quests) >= MAX_ACTIVE:
        return False
    p.offers.remove(q)
    p.quests.append(q)
    if q["type"] == "delve" and p.deepest >= q["floor"]:
        pass
    return True


def _progress(game, q, msg):
    if not q["done"] and q["have"] >= q["need"]:
        q["done"] = True
        game.ui.log("{yellow}Contract complete: %s!{/} Return to the Guild for your reward." % q["title"])
    elif not q["done"]:
        game.ui.log("{gray}Contract progress: %s (%d/%d){/}" % (q["title"], q["have"], q["need"]))


def on_bind(game, m):
    for q in game.player.quests:
        if q["done"]:
            continue
        t = q["type"]
        if (t == "bind_species" and m.sid == q["sid"]) or (t == "bind_type" and m.ctype == q["ctype"]) \
                or (t == "gleam" and m.gleaming):
            q["have"] = 1
            _progress(game, q, "")


def on_defeat(game, m):
    for q in game.player.quests:
        if not q["done"] and q["type"] == "slay_type" and m.ctype == q["ctype"]:
            q["have"] += 1
            _progress(game, q, "")


def on_floor(game, depth):
    for q in game.player.quests:
        if not q["done"] and q["type"] == "delve" and depth >= q["floor"]:
            q["have"] = 1
            _progress(game, q, "")


def on_boss(game, depth):
    for q in game.player.quests:
        if not q["done"] and q["type"] == "boss" and q["floor"] == depth:
            q["have"] = 1
            _progress(game, q, "")


def on_rescue(game, qid):
    for q in game.player.quests:
        if q["id"] == qid:
            q["found"] = True


def on_return(game):
    for q in game.player.quests:
        if q["type"] == "rescue" and q.get("found") and not q["done"]:
            q["have"] = 1
            q["done"] = True
            who = q["who"][0].upper() + q["who"][1:]
            game.ui.log("{yellow}%s is home safe! Contract complete.{/}" % who)


def on_wipe(game):
    for q in game.player.quests:
        if q["type"] == "rescue" and q.get("found") and not q["done"]:
            q["found"] = False


def turn_in(game, q):
    p = game.player
    if not q["done"]:
        return False
    p.quests.remove(q)
    p.gold += q["reward_gold"]
    for i in q["reward_items"]:
        p.add_item(i)
    p.done_quests += 1
    items = ", ".join(IT.name(i) for i in q["reward_items"])
    game.ui.dialog("Captain Ysolde", "Good work, binder. Here's your pay: {yellow}%d gold{/}%s." % (
        q["reward_gold"], (" and " + items) if items else ""))
    return True
