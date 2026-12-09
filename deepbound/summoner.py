"""The summoner's path, background and talents, loaded from data/summoner.toml."""
from .datafiles import load, check, where, DataError

EFFECTS = dict(bind_dc=int, bind_dc_vs=dict, mon_hit=int, mon_ac=int, mon_saves=int, mon_init=int,
               heal_pct=int, gold_pct=int, price_pct=int, xp_pct=int, bond_pct=int, floor_heal_pct=int,
               light=int, perception=int, power_uses=int, bench_xp=bool, power_boost=int, bind_dc_low=int,
               reveal_stairs=bool, sure_flee=bool, crit_range=int, last_stand=bool, seal_no_shatter=bool, skills=list)
CAPSTONE_RANK = 10
POWERS = ("binding_glyph", "rallying_call", "arcane_bolt", "flash_powder")

_DATA = load("summoner.toml")
_COMMON = dict(EFFECTS, name=str, desc=str, perks=str, kit=dict, gold=int)
_OPT = {
    "paths": tuple(EFFECTS) + ("perks", "kit", "gold", "power", "power_name", "power_desc"),
    "backgrounds": tuple(EFFECTS) + ("perks", "kit", "gold"),
    "talents": tuple(EFFECTS) + ("path", "rank", "capstone", "tradeoff"),
}
for _sect, _opt in _OPT.items():
    for _id, _d in _DATA[_sect].items():
        check("summoner.toml", "%s.%s" % (_sect, _id), _d, ("name", "desc"), _opt,
              dict(_COMMON, power=str, power_name=str, power_desc=str, path=str, rank=int, capstone=bool,
                   tradeoff=bool))
        if _sect == "paths" and _d.get("power") not in POWERS:
            raise DataError("%s: power should be one of %s" % (where("summoner.toml", "paths." + _id),
                                                              ", ".join(POWERS)))

PATHS = _DATA["paths"]
BACKGROUNDS = _DATA["backgrounds"]
TALENTS = _DATA["talents"]

CAPSTONES = {}              # path -> the talent its binders gain at Binder Rank 10
for _id, _d in TALENTS.items():
    if "path" in _d and _d["path"] not in PATHS:
        raise DataError("%s: unknown path %r" % (where("summoner.toml", "talents." + _id), _d["path"]))
    if _d.get("capstone"):
        if "path" not in _d or _d["path"] in CAPSTONES:
            raise DataError("%s: a capstone needs a path, and each path has one"
                            % where("summoner.toml", "talents." + _id))
        CAPSTONES[_d["path"]] = _id


def capstone(p):
    """The capstone talent the player has (their path's, from Binder Rank 10), or None."""
    return CAPSTONES.get(p.path) if p.rank() >= CAPSTONE_RANK else None


def offered(p):
    """Talents the player may pick now: not taken, not a capstone, open to their path and rank."""
    out = [t for t, d in TALENTS.items() if t not in p.talents and not d.get("capstone")
           and d.get("path", p.path) == p.path and d.get("rank", 1) <= p.rank()]
    return sorted(out, key=lambda t: 0 if "path" in TALENTS[t] else 2 if TALENTS[t].get("tradeoff") else 1)


def tags(t):
    """Short labels for a talent's kind, for menus."""
    d = TALENTS[t]
    out = []
    if d.get("capstone"):
        out.append("%s capstone" % PATHS[d["path"]]["name"])
    elif "path" in d:
        out.append("%s only" % PATHS[d["path"]]["name"])
    if d.get("tradeoff"):
        out.append("trade-off")
    return out


def sources(p):
    """The path, background, talents and capstone a player has, as data tables."""
    out = []
    if p.path in PATHS:
        out.append(PATHS[p.path])
    if p.background in BACKGROUNDS:
        out.append(BACKGROUNDS[p.background])
    out += [TALENTS[t] for t in p.talents if t in TALENTS]
    cap = capstone(p)
    if cap:
        out.append(TALENTS[cap])
    if p.flags.get("boons"):                    # (this trip's boons: crafting.py)
        from .crafting import BOONS
        out += [BOONS[b] for b in p.flags["boons"] if b in BOONS]
    return out
