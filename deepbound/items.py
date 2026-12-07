"""Items: consumables, binding vessels, catalysts and curios, loaded from data/items.toml."""
from .datafiles import load, check, DataError

ITEMS = {}
USES = ("battle", "field", "both", "passive")
_OPTIONAL = ("use", "unlock", "amount", "party", "pct", "cures", "bonus", "vs", "helpless", "quick", "heart",
             "cond", "save", "dur", "dmg", "dtype",
             # gear
             "mods", "ac", "hit", "init", "saves", "hp_pct", "xp", "crit", "resist", "vuln", "cond_immune",
             "flags", "rider", "loot")


def item(id, name, kind, price, desc, use="both", **kw):
    d = dict(id=id, name=name, kind=kind, price=price, desc=desc, use=use)
    d.update(kw)
    ITEMS[id] = d


for _iid, _d in load("items.toml").items():
    check("items.toml", _iid, _d, ("name", "kind", "price", "desc"), _OPTIONAL,
          dict(name=str, kind=str, price=int, desc=str, use=str, unlock=int, amount=int, pct=int, cures=list,
               bonus=int, vs=dict, mods=dict, ac=int, hit=int, init=int, saves=int, hp_pct=int,
               xp=(int, float), crit=int, resist=list, vuln=list, cond_immune=list, flags=list, rider=str,
               loot=bool))
    _kw = dict(_d)
    if _kw.get("use", "both") not in USES:
        raise DataError("items.toml [%s]: use should be one of %s" % (_iid, ", ".join(USES)))
    if _kw.get("use") == "passive":
        _kw["use"] = None
    item(_iid, **_kw)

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
    ("ward_chalk", 0), ("skeleton_key", 0),
]
VESSEL_STOCK = ["clay_vessel", "silver_vessel", "verdant_vessel", "quick_vessel", "lullaby_vessel", "heart_vessel",
                "runed_vessel", "dusk_vessel", "gearlock_vessel", "wyrm_vessel", "astral_vessel"]
CATALYST_STOCK = [("heartwood_seed", 5), ("sun_shard", 5), ("moonstone", 10), ("ember_core", 10), ("storm_shard", 15),
                  ("titan_core", 15), ("dream_pearl", 15), ("eternal_flame", 20),
                  ("tome_of_technique", 0), ("tincture_of_growth", 10)]


def get(iid):
    return ITEMS[iid]


def name(iid):
    return ITEMS[iid]["name"]


# Monster gear. Garrick sells the plain pieces once you have reached their unlock floor;
# loot gear only comes from chests, guardians and the peddler.
GEAR = [i for i, d in ITEMS.items() if d["kind"] == "gear"]
GEAR_STOCK = [i for i in GEAR if not ITEMS[i].get("loot")]
LOOT_GEAR = [i for i in GEAR if ITEMS[i].get("loot") or ITEMS[i].get("unlock", 0) >= 15]
