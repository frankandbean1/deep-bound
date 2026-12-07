"""The summoner's path, background and talents, loaded from data/summoner.toml."""
from .datafiles import load, check, DataError

EFFECTS = dict(bind_dc=int, bind_dc_vs=dict, mon_hit=int, mon_ac=int, mon_saves=int, mon_init=int,
               heal_pct=int, gold_pct=int, price_pct=int, xp_pct=int, bond_pct=int, floor_heal_pct=int,
               light=int, perception=int, power_uses=int, bench_xp=bool)
POWERS = ("binding_glyph", "rallying_call", "arcane_bolt", "flash_powder")

_DATA = load("summoner.toml")
_COMMON = dict(EFFECTS, name=str, desc=str, perks=str, kit=dict, gold=int)
_OPT = {
    "paths": tuple(EFFECTS) + ("perks", "kit", "gold", "power", "power_name", "power_desc"),
    "backgrounds": tuple(EFFECTS) + ("perks", "kit", "gold"),
    "talents": tuple(EFFECTS),
}
for _sect, _opt in _OPT.items():
    for _id, _d in _DATA[_sect].items():
        check("summoner.toml", "%s.%s" % (_sect, _id), _d, ("name", "desc"), _opt,
              dict(_COMMON, power=str, power_name=str, power_desc=str))
        if _sect == "paths" and _d.get("power") not in POWERS:
            raise DataError("summoner.toml [paths.%s]: power should be one of %s" % (_id, ", ".join(POWERS)))

PATHS = _DATA["paths"]
BACKGROUNDS = _DATA["backgrounds"]
TALENTS = _DATA["talents"]


def sources(p):
    """The path, background and talents a player has, as data tables."""
    out = []
    if p.path in PATHS:
        out.append(PATHS[p.path])
    if p.background in BACKGROUNDS:
        out.append(BACKGROUNDS[p.background])
    out += [TALENTS[t] for t in p.talents if t in TALENTS]
    return out
