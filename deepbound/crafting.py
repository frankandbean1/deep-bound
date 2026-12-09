"""Build-crafting: shaping a monster beyond levels and gear.

  - Essences: beaten monsters sometimes drop their creature type's essence (data/crafting.toml).
  - Infusions: Ione the Grafter works essences into a monster for a small permanent bonus. A monster has
    1 infusion slot, and a second from level 10. Minor ones cost 4 essences and 100 gold; major ones
    8 essences and 300 gold, from level 8. They read like traits (Monster.perks includes them).
  - The tutor: Master Kel teaches a technique beyond a monster's own list: one its kind of creature
    (its type) commonly knows, or a spell of its school, at or below its level.
  - Technique growth: a technique a monster of yours uses often grows. Practised (20 uses): +1 use, or
    +1 damage for an at-will one. Mastered (60 uses): +1 to hit and +1 to its save DC.
  - Rites (Thessaly): remove a flaw, swap a trait for one of three, or re-choose ability score increases.
  - Boons: after each guardian (and at some shrines) pick 1 of 3 bonuses that last until you go home.
  - Camp practice: on a short rest, instead of healing, a monster swaps a technique from its own list or
    takes an infusion from essences you carry.
Wild monsters get none of this: only bound ones grow this way, and only a little.
"""
from .core import RNG, chance
from .datafiles import load, check, where
from . import items as IT
from . import species as SP
from . import techniques as TQ

_DATA = load("crafting.toml")

ESSENCES = {}           # id -> dict(ctype, name, desc, item)
BY_CTYPE = {}           # creature type -> essence id
for _id, _d in _DATA.get("essences", {}).items():
    check("crafting.toml", "essences." + _id, _d, ("ctype", "name", "desc"), (), dict(ctype=str, name=str, desc=str))
    iid = "essence_" + _id
    ESSENCES[_id] = dict(_d, item=iid)
    BY_CTYPE[_d["ctype"]] = _id
    IT.item(iid, _d["name"], "essence", 15, "Essence: %s %s" % (_d["desc"], "Infused by Ione the Grafter in town."),
            use=None)

_EFFECTS = ("ac", "hit", "dmg", "saves", "init", "hp_pct", "hp_per_level", "mods", "resist", "rider", "crit", "xp")
INFUSIONS = {}
for _id, _d in _DATA.get("infusions", {}).items():
    check("crafting.toml", "infusions." + _id, _d, ("essence", "tier", "name", "desc"), _EFFECTS,
          dict(essence=str, tier=int, name=str, desc=str, ac=int, hit=int, dmg=int, saves=int, init=int,
               hp_pct=int, hp_per_level=(int, float), mods=dict, resist=list, rider=str, crit=int, xp=(int, float)))
    if _d["essence"] not in ESSENCES:
        from .datafiles import DataError
        raise DataError("%s: unknown essence %r" % (where("crafting.toml", "infusions." + _id), _d["essence"]))
    INFUSIONS[_id] = dict(_d, id=_id)

_PERKS = ("mon_hit", "mon_ac", "mon_saves", "mon_init", "floor_heal_pct", "heal_pct", "gold_pct", "xp_pct",
          "bind_dc", "crit_range", "light", "perception", "last_stand", "bond_pct", "bench_xp")
BOONS = {}
for _id, _d in _DATA.get("boons", {}).items():
    check("crafting.toml", "boons." + _id, _d, ("name", "desc"), _PERKS, None)
    BOONS[_id] = dict(_d, id=_id)

INFUSION_COST = {1: (4, 100), 2: (8, 300)}       # tier -> (essences, gold)
MAJOR_LEVEL = 8
PRACTISED, MASTERED = 20, 60                      # uses for a technique to grow


def ctype_root(ctype):
    return ctype.split(" (")[0]


# ---------------------------------------------------------------- essences
def essence_of(m):
    return BY_CTYPE.get(ctype_root(m.ctype))


DROP = {"Common": 0.1, "Uncommon": 0.12, "Rare": 0.18, "Very Rare": 0.3, "Legendary": 1.0}


def drops(m, guardian=False, mult=1.0):
    """Essences a beaten foe leaves: [(item id, count)]. mult: an Essence Hunter in the party doubles the odds."""
    e = essence_of(m)
    if e is None:
        return []
    if guardian:
        return [(ESSENCES[e]["item"], 2)]
    return [(ESSENCES[e]["item"], 1)] if chance(min(1.0, DROP.get(m.rarity, 0.2) * mult)) else []


def carried(p):
    """Essences in the pack: {essence id: count}."""
    return {e: p.count(d["item"]) for e, d in ESSENCES.items() if p.count(d["item"])}


# ---------------------------------------------------------------- infusions
def slots(m):
    return 1 + (m.level >= 10)


def infusion_options(m, p):
    """Infusions m could take now: [(id, why not or None)]."""
    out = []
    have = carried(p)
    for iid, inf in INFUSIONS.items():
        n, gold = INFUSION_COST[inf["tier"]]
        why = None
        if iid in m.infusions:
            why = "already infused"
        elif len(m.infusions) >= slots(m):
            why = "no free slot"
        elif inf["tier"] == 2 and m.level < MAJOR_LEVEL:
            why = "level %d needed" % MAJOR_LEVEL
        elif have.get(inf["essence"], 0) < n:
            why = "needs %d %s" % (n, ESSENCES[inf["essence"]]["name"])
        out.append((iid, why))
    return out


def infuse(game, m, iid, gold=True):
    """Work infusion iid into m, paying its essences (and gold, in town). True if done."""
    p = game.player
    inf = INFUSIONS[iid]
    n, cost = INFUSION_COST[inf["tier"]]
    why = dict(infusion_options(m, p)).get(iid)
    if why or (gold and p.total_gold() < cost):
        return False
    if gold:
        game.spend(cost)
    p.take_item(ESSENCES[inf["essence"]]["item"], n)
    frac = m.hp / max(1, m.max_hp)
    m.infusions.append(iid)
    m.hp = max(1, int(round(m.max_hp * frac))) if m.hp > 0 else 0
    game.ui.log("{magenta}%s takes the infusion: %s.{/} {gray}(%s){/}" % (m.label(), inf["name"], inf["desc"]))
    return True


def unweave(game, m, iid):
    if iid in m.infusions:
        m.infusions.remove(iid)
        m.hp = min(m.hp, m.max_hp)
        game.ui.log("Ione draws the %s back out of %s." % (INFUSIONS[iid]["name"], m.label()))


# ---------------------------------------------------------------- the tutor
_COMMON = None


def _root(sid):
    """The first stage of a species' evolution line (so a line's own moves count once)."""
    seen = set()
    while SP.SPECIES[sid].get("prevo") and sid not in seen:
        seen.add(sid)
        sid = SP.SPECIES[sid]["prevo"]
    return sid


TEACHABLE_FLAGS = {"area", "concentration", "best_stat", "drain", "weapon", "adv_vs_armor", "reckless", "help",
                   "guard", "construct_disadv", "corrode", "undead_bane", "and_poison", "second_wind"}


def _common_by_type():
    """{creature type: {technique: the lowest level any of its kind learns it}} for techniques at least three
    evolution lines of that type learn (so one creature's signature move is never taught)."""
    global _COMMON
    if _COMMON is None:
        seen = {}
        for sid, s in SP.SPECIES.items():
            ct = ctype_root(s["ctype"])
            for lv, t in s["learnset"]:
                d = seen.setdefault(ct, {}).setdefault(t, [99, set()])
                d[0] = min(d[0], lv)
                d[1].add(_root(sid))
        from .traits import PERSONALITIES
        bond = {d.get("tech") for d in PERSONALITIES.values()}
        _COMMON = {ct: {t: v[0] for t, v in ts.items() if len(v[1]) >= 3 and t not in bond and t in TQ.TECHS
                        and set(TQ.get(t).flags) <= TEACHABLE_FLAGS} for ct, ts in seen.items()}
    return _COMMON


def tutor_options(m):
    """Techniques Master Kel can teach m: [(technique, level its kind learns it)], strongest first. A
    technique is taught a little later than its kind learns it (at two thirds of m's level), so a bound
    monster can't outgrow its wild cousins."""
    from .traits import SCHOOLS
    own = {t for lv, t in m.sp["learnset"]}
    pool = dict(_common_by_type().get(ctype_root(m.ctype), {}))
    if getattr(m, "school", "") in SCHOOLS:
        for lv, t in SCHOOLS[m.school]["spells"]:
            pool[t] = min(pool.get(t, 99), lv)
    hands = "weapon" in m.slots()
    out = []
    for t, lv in pool.items():
        if t in m.techs or t in own or t not in TQ.TECHS or lv > max(1, m.level * 2 // 3):
            continue
        if "weapon" in TQ.get(t).flags and not hands:
            continue
        out.append((t, lv))
    return sorted(out, key=lambda x: (-x[1], TQ.get(x[0]).name))


def tutor_cost(lv):
    return 40 + 15 * lv


# ---------------------------------------------------------------- technique growth
def tech_rank(m, tid):
    n = m.tech_xp.get(tid, 0)
    return 2 if n >= MASTERED else (1 if n >= PRACTISED else 0)


RANK_NAMES = ["", "Practised", "Mastered"]


def used(m, tid):
    """m (yours) used technique tid: count it. Returns the new rank's name if it just grew."""
    before = tech_rank(m, tid)
    m.tech_xp[tid] = m.tech_xp.get(tid, 0) + 1
    after = tech_rank(m, tid)
    return RANK_NAMES[after] if after > before else None


def rank_effect(tid, rank):
    t = TQ.get(tid)
    parts = []
    if rank >= 1:
        parts.append("+1 use" if t.uses else "+1 damage")
    if rank >= 2:
        parts.append("+1 to hit and save DC")
    return ", ".join(parts)


# ---------------------------------------------------------------- rites
def flaws(m):
    from .traits import TRAITS
    return [t for t in m.traits if TRAITS[t].get("good", 1) == -1]


def three_traits(m):
    """Three traits m doesn't have, none of them flaws."""
    from .traits import TRAITS
    pool = [t for t, d in TRAITS.items() if t not in m.traits and d.get("good", 1) != -1 and t != "risen"
            and d.get("weight", 10) > 0]
    RNG.shuffle(pool)
    return pool[:3]


def asi_points(m):
    return sum(m.asi.values())


def retrain_asi(m):
    """Take back its ability score increases to choose them again. Returns how many it gets to choose."""
    n = asi_points(m) // 2
    for a in m.asi:
        m.asi[a] = 0
    m.pending_asi += n
    m.hp = min(m.hp, m.max_hp)
    return n


# ---------------------------------------------------------------- boons
def boons(p):
    return [b for b in p.flags.get("boons", []) if b in BOONS]


def boon_choices(p, n=3):
    pool = [b for b in BOONS if b not in boons(p)]
    RNG.shuffle(pool)
    return pool[:n]


def offer_boon(game, why):
    """Offer 1 of 3 boons for the rest of this trip."""
    p = game.player
    opts = boon_choices(p)
    if not opts:
        return None
    i = game.ui.choose("%s: choose a boon for this trip" % why, [BOONS[b]["name"] for b in opts], cancel=False,
                       desc=lambda i: BOONS[opts[i]]["desc"] + "\n\n{gray}Boons last until you go home.{/}")
    b = opts[i if i is not None else 0]
    p.flags.setdefault("boons", []).append(b)
    game.ui.log("{yellow}Boon: %s.{/} %s" % (BOONS[b]["name"], BOONS[b]["desc"]))
    return b


def end_trip(p):
    p.flags.pop("boons", None)
