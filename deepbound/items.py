"""Items: consumables, binding vessels, catalysts and curios, loaded from data/items.toml."""
from .datafiles import load, check, where, DataError

ITEMS = {}
USES = ("battle", "field", "both", "passive")
_OPTIONAL = ("use", "unlock", "amount", "party", "pct", "cures", "bonus", "vs", "helpless", "quick", "heart",
             "cond", "save", "dur", "dmg", "dtype", "holds",
             # gear
             "mods", "ac", "hit", "init", "saves", "hp_pct", "xp", "crit", "resist", "vuln", "cond_immune",
             "flags", "rider", "loot",
             # data packs: sold in town (consumables by Maren, vessels and catalysts by their sellers)
             "shop",
             # arms (arms.toml)
             "dice", "props", "mastery", "focus", "armor_ac", "cat", "str", "shield")
ARMS_KINDS = ("weapon", "armor", "shield")
PROPS = ("finesse", "light", "thrown", "two_handed", "heavy", "ranged")
MASTERIES = ("nick", "vex", "slow", "sap", "topple", "push", "cleave", "graze")
ARMOR_CATS = ("light", "medium", "heavy")


def item(id, name, kind, price, desc, use="both", **kw):
    d = dict(id=id, name=name, kind=kind, price=price, desc=desc, use=use)
    d.update(kw)
    ITEMS[id] = d


def _check_arms(fname, iid, d):
    w = where(fname, iid)
    k = d["kind"]
    if k == "weapon":
        if not d.get("focus") and not ("dice" in d and "dtype" in d and d.get("mastery") in MASTERIES):
            raise DataError("%s: a weapon needs dice, dtype and a mastery (%s), or focus" % (w, ", ".join(MASTERIES)))
        bad = [x for x in d.get("props", []) if x not in PROPS]
        if bad:
            raise DataError("%s: unknown props %s (known: %s)" % (w, bad, ", ".join(PROPS)))
    elif k == "armor" and ("armor_ac" not in d or d.get("cat") not in ARMOR_CATS):
        raise DataError("%s: armour needs armor_ac and cat (%s)" % (w, ", ".join(ARMOR_CATS)))
    elif k == "shield" and "shield" not in d:
        raise DataError("%s: a shield needs shield = AC" % w)


for _fname in ("items.toml", "arms.toml"):
    for _iid, _d in load(_fname).items():
        check(_fname, _iid, _d, ("name", "kind", "price", "desc"), _OPTIONAL,
              dict(name=str, kind=str, price=int, desc=str, use=str, unlock=int, amount=int, pct=int, cures=list,
                   bonus=int, vs=dict, mods=dict, ac=int, hit=int, init=int, saves=int, hp_pct=int,
                   xp=(int, float), crit=int, resist=list, vuln=list, cond_immune=list, flags=list, rider=str,
                   loot=bool, shop=bool, holds=int, dice=str, props=list, mastery=str, focus=int, armor_ac=int, cat=str,
                   str=int, shield=int))
        if _d["kind"] in ARMS_KINDS:
            _check_arms(_fname, _iid, _d)
        _kw = dict(_d)
        if _kw.get("use", "both") not in USES:
            raise DataError("%s: use should be one of %s" % (where(_fname, _iid), ", ".join(USES)))
        if _kw.get("use") == "passive":
            _kw["use"] = None
        item(_iid, **_kw)

# The strongest Potential (1-5 stars) a vessel can hold; creatures with no Potential fit any vessel.
VESSEL_HOLDS_DEFAULT = 5


def vessel_holds(iid):
    return ITEMS[iid].get("holds", VESSEL_HOLDS_DEFAULT)


# --- legendary sigils: one per wild Legendary. Used on its floors, it calls that Legendary to the floor.
SIGIL_STOCK = []    # (item id, deepest floor needed before Thessaly will sell it)


def _make_sigils():
    from . import species as SP
    for sid, s in SP.SPECIES.items():
        if s["rarity"] != "Legendary" or not s["floors"]:
            continue
        lo = s["floors"][0]
        short = s["name"].split(",")[0]
        iid = "sigil_" + sid
        item(iid, "Sigil of %s" % short, "sigil", 900 + 60 * lo,
             "Carved with %s's true name. Used on floor %d or deeper, it calls %s to that floor and marks "
             "where it waits. Called legendaries arrive drained: one less Legendary Resistance." % (short, lo, short),
             use="field", summons=sid, min_floor=lo)
        SIGIL_STOCK.append((iid, lo))


_make_sigils()

SHOP_STOCK = [
    ("healing_draught", 0), ("greater_draught", 5), ("superior_draught", 10), ("supreme_draught", 20),
    ("revival_feather", 0), ("phoenix_ash", 15), ("antitoxin", 0), ("smelling_salts", 0), ("panacea", 10),
    ("focus_elixir", 5), ("trail_rations", 0), ("honey_bait", 0), ("binding_net", 0), ("sleep_dust", 5),
    ("smoke_bomb", 0), ("alchemist_fire", 5), ("recall_scroll", 0), ("torch", 0), ("lure_incense", 5),
    ("ward_chalk", 0), ("skeleton_key", 0), ("geas_scroll", 5),
]
VESSEL_STOCK = ["clay_vessel", "silver_vessel", "verdant_vessel", "quick_vessel", "lullaby_vessel", "heart_vessel",
                "runed_vessel", "dusk_vessel", "gearlock_vessel", "wyrm_vessel", "astral_vessel"]
CATALYST_STOCK = [("heartwood_seed", 5), ("moonstone", 5), ("ember_core", 10), ("storm_shard", 15),
                  ("titan_core", 15), ("dream_pearl", 15), ("eternal_flame", 20), ("phylactery", 25),
                  ("tome_of_technique", 0), ("tincture_of_growth", 10)]

# Items a data pack marks shop = true join the right seller's stock, unlocked by their "unlock" floor.
for _iid, _d in ITEMS.items():
    if not _d.get("shop"):
        continue
    if _d["kind"] == "vessel":
        if _iid not in VESSEL_STOCK:
            VESSEL_STOCK.append(_iid)
    elif _d["kind"] == "catalyst":
        if _iid not in dict(CATALYST_STOCK):
            CATALYST_STOCK.append((_iid, _d.get("unlock", 0)))
    elif _d["kind"] != "gear" and _d["kind"] not in ARMS_KINDS and _iid not in dict(SHOP_STOCK):
        SHOP_STOCK.append((_iid, _d.get("unlock", 0)))


def get(iid):
    d = ITEMS.get(iid)
    if d is None:
        if iid.startswith("@"):                 # one-of-a-kind gear from the forge
            from . import forge
            return forge.lookup(iid)
        d = _reinforced(iid)
    return d


def name(iid):
    return get(iid)["name"]


def label(iid):
    """The item's name in its rarity's colour (forged gear), or just its name."""
    it = get(iid)
    if it.get("rarity"):
        from .core import RARITY_COLOR
        return "{%s}%s{/}" % (RARITY_COLOR.get(it["rarity"], "white"), it["name"])
    return it["name"]


# ---------------------------------------------------------------- reinforced gear
# Garrick can reinforce a piece of gear up to +2. A reinforced piece is its own item, "<id>+<n>",
# so it stacks, saves and equips like any other; its numbers are worked out here.
MAX_PLUS = 2
PLUS_UNLOCK = {1: 5, 2: 15}             # the waystone Garrick needs to have heard of before each step
UPGRADE_STEP = dict(ac=1, hit=1, init=2, saves=1, hp_pct=5, xp=0.1)
_STEP_TEXT = dict(ac="+%d AC", hit="+%d to hit", init="+%d initiative", saves="+%d to saves",
                  hp_pct="+%d%% max HP", xp="+%d%% XP")
_PLUS = {}


def split(iid):
    """(base id, reinforcement level) of an item id."""
    base, _, n = iid.partition("+")
    return base, int(n) if n.isdigit() else 0


def base(iid):
    return split(iid)[0]


def reinforced_id(iid):
    """The id of the next step of reinforcement for this gear, or None at the top."""
    b, n = split(iid)
    if ITEMS.get(b, {}).get("kind") != "gear" or n >= MAX_PLUS:
        return None
    return "%s+%d" % (b, n + 1)


def reinforce_cost(iid):
    b, n = split(iid)
    return ITEMS[b]["price"] * (n + 1)


MAX_MAGIC = 3          # arms come as +1, +2 or +3 magic pieces, found rather than reinforced
_MAGIC_TEXT = dict(weapon="+%d to hit and damage", armor="+%d AC", shield="+%d AC")


def magic_id(iid, n):
    """The +n magic version of a weapon, armour or shield (n = 0: the plain one)."""
    return base(iid) if n <= 0 else "%s+%d" % (base(iid), min(MAX_MAGIC, n))


def _magic(iid, src, b, n):
    if not 1 <= n <= MAX_MAGIC:
        raise KeyError(iid)
    if src.get("focus"):
        text = "+%d to its INT, WIS and CHA attacks and save DCs" % n
    else:
        text = _MAGIC_TEXT[src["kind"]] % n
    d = dict(src, id=iid, name="%s +%d" % (src["name"], n), price=src["price"] * (2 + 3 * n), plus=n, base=b,
             desc="%s Magic +%d: %s." % (src["desc"], n, text))
    _PLUS[iid] = d
    return d


def _reinforced(iid):
    if iid in _PLUS:
        return _PLUS[iid]
    b, n = split(iid)
    src = ITEMS.get(b)
    if src is not None and src["kind"] in ARMS_KINDS:
        return _magic(iid, src, b, n)
    if src is None or src["kind"] != "gear" or not 1 <= n <= MAX_PLUS:
        raise KeyError(iid)
    d = dict(src, id=iid, name="%s +%d" % (src["name"], n), price=src["price"] * (1 + n), plus=n, base=b)
    gains = []
    if src.get("mods"):
        d["mods"] = {a: v + n for a, v in src["mods"].items()}
        gains += ["+%d %s" % (n, a) for a in src["mods"]]
    stats = [k for k in UPGRADE_STEP if k in src]
    if not stats and not src.get("mods"):
        stats = ["saves"]                   # a piece with a special effect gets sturdier instead
    for k in stats:
        step = UPGRADE_STEP[k] * n
        d[k] = round(src.get(k, 1.0 if k == "xp" else 0) + step, 2)
        gains.append(_STEP_TEXT[k] % (round(step * 100) if k == "xp" else step))
    d["desc"] = "%s Reinforced +%d: a further %s." % (src["desc"], n, ", ".join(gains))
    _PLUS[iid] = d
    return d


# Monster gear. Garrick sells the plain pieces once you have reached their unlock floor;
# loot gear only comes from chests, guardians and the peddler.
GEAR = [i for i, d in ITEMS.items() if d["kind"] == "gear"]
GEAR_STOCK = [i for i in GEAR if not ITEMS[i].get("loot")]
LOOT_GEAR = [i for i in GEAR if ITEMS[i].get("loot") or ITEMS[i].get("unlock", 0) >= 15]

# Arms: weapons, armour and shields. Garrick sells the plain ones; magic ones are found.
ARMS = [i for i, d in ITEMS.items() if d["kind"] in ARMS_KINDS]


ATTUNE_RARITIES = ("Very Rare", "Legendary", "Artifact")
ATTUNE_RANK = {"Very Rare": 1, "Legendary": 2, "Artifact": 3}


def needs_attunement(iid):
    """Very Rare and better gear works only for the one monster attuned to it (see Monster.item)."""
    return bool(iid) and get(iid).get("rarity") in ATTUNE_RARITIES


def plain_name(iid):
    """What an unattuned piece works as: its plain arms ("longsword"), or "a trinket with no magic"."""
    it = get(iid)
    return ITEMS[it["base"]]["name"] if it.get("base") in ITEMS else "plain trinket"


def slot_of(iid):
    """Which slot an item goes in: weapon, offhand, armor or gear (a trinket); None if not wearable."""
    return {"weapon": "weapon", "shield": "offhand", "armor": "armor", "gear": "gear"}.get(get(iid)["kind"])


def wearable(iid):
    return slot_of(iid) is not None


import importlib as _importlib                                   # noqa: E402
_importlib.import_module(".crafting", __package__)              # (registers the essences as items)
