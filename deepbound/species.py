"""The bestiary of the Undervault, loaded from data/species.toml.

Scores are STR DEX CON INT WIS CHA.  floors=(min, max) for wild appearances,
None if the form only appears through ascension (evolution).
"""
from .core import RARITY_XP, RARITIES, CTYPES
from .datafiles import load, check, where as _where, DataError

SPECIES = {}
ORDER = []

_REQUIRED = ("name", "glyph", "color", "gcolor", "ctype", "rarity", "scores", "hd", "ac", "learnset",
             "abilities", "hidden")
_OPTIONAL = ("floors", "saves", "res", "vul", "imm", "cimm", "evo", "field", "art", "desc", "wild", "legres",
             "boss", "stage", "hard", "minions", "cr", "potential", "peoples",
             "names", "titles", "kit", "arms", "guard_hp",
             "purse", "schools", "reactions", "event")
_TYPES = dict(name=str, glyph=str, color=str, gcolor=str, ctype=str, rarity=str, floors=list, scores=list,
              hd=int, ac=int, learnset=str, abilities=list, hidden=str, saves=list, res=list, vul=list, imm=list,
              cimm=list, evo=dict, field=str, art=str, desc=str, wild=list, legres=int, boss=bool, stage=int,
              hard=int, minions=list, cr=(str, int, float), potential=int,
              peoples=(bool, list), names=str, titles=list, kit=str, arms=list, guard_hp=(int, float),
              purse=(int, float), schools=list, reactions=list, event=str)


# What a creature can wear: "full" (weapon, shield, armour, trinket: people, goblinoids, giants, armed
# undead...), "armed" (weapon and trinket) or "trinket" (a trinket only: beasts, oozes, dragons...).
KITS = {"full": ("weapon", "offhand", "armor", "gear"), "armed": ("weapon", "gear"), "trinket": ("gear",)}


def parse_cr(cr):
    """A challenge rating as a number: "1/8" -> 0.125, 5 -> 5.0."""
    if isinstance(cr, str) and "/" in cr:
        a, b = cr.split("/")
        return int(a) / int(b)
    return float(cr)


def potential_for_cr(cr):
    """Potential (1-5 stars) from a challenge rating; see docs/monster-overhaul.md."""
    for top, pot in ((0.25, 1), (1, 2), (4, 3), (9, 4)):
        if cr <= top:
            return pot
    return 5


def _parse_learnset(sid, learn):
    learnset = []
    for chunk in learn.split():
        try:
            lv, techs = chunk.split(":")
            for t in techs.split(","):
                learnset.append((int(lv), t))
        except ValueError:
            raise DataError("%s: bad learnset chunk %r" % (_where("species.toml", sid), chunk)) from None
    return learnset


def _add(sid, d):
    check("species.toml", sid, d, _REQUIRED, _OPTIONAL, _TYPES)
    where = _where("species.toml", sid)
    if d["rarity"] not in RARITIES:
        raise DataError("%s: unknown rarity %r" % (where, d["rarity"]))
    if d["ctype"] not in CTYPES:
        raise DataError("%s: unknown creature type %r" % (where, d["ctype"]))
    if len(d["scores"]) != 6:
        raise DataError("%s: scores needs 6 numbers (STR DEX CON INT WIS CHA)" % where)
    evo = d.get("evo")
    if evo is not None and (set(evo) - {"to", "level", "item", "bond", "alt"} or "to" not in evo
                            or ("bond" in evo and "level" not in evo)):
        raise DataError("%s: evo needs to, and level or item (bond only with level)" % where)
    floors = d.get("floors")
    if floors is not None and (len(floors) != 2 or floors[0] > floors[1]):
        raise DataError("%s: floors should be [min, max]" % where)
    stage, boss = d.get("stage", 1), d.get("boss", False)
    try:
        cr = parse_cr(d["cr"]) if "cr" in d else None
    except (ValueError, ZeroDivisionError):
        raise DataError("%s: bad cr %r" % (where, d["cr"])) from None
    pot = d.get("potential", potential_for_cr(cr) if cr is not None else None)
    from .traits import PEOPLES
    from .names import CULTURES
    peoples = d.get("peoples", False)
    peoples = sorted(PEOPLES) if peoples is True else list(peoples or [])
    for x in peoples:
        if x not in PEOPLES:
            raise DataError("%s: unknown people %r" % (where, x))
    if d.get("kit", "trinket") not in KITS:
        raise DataError("%s: kit should be one of %s" % (where, ", ".join(KITS)))
    from . import items as IT
    for a in d.get("arms", []):
        slot = {"weapon": "weapon", "shield": "offhand", "armor": "armor"}.get(IT.ITEMS.get(a, {}).get("kind"))
        if slot not in KITS[d.get("kit", "trinket")]:
            raise DataError("%s: %r isn't arms its kit can carry" % (where, a))
    if d.get("names") and d["names"] not in CULTURES:
        raise DataError("%s: unknown naming culture %r (try %s)" % (where, d["names"], ", ".join(sorted(CULTURES))))
    for x in d.get("reactions", []):
        if x not in ("parry", "deflect"):
            raise DataError("%s: unknown reaction %r (parry or deflect)" % (where, x))
    from .traits import SCHOOLS
    for x in d.get("schools", []):
        if x not in SCHOOLS:
            raise DataError("%s: unknown school %r (try %s)" % (where, x, ", ".join(sorted(SCHOOLS))))
    if pot is not None and not 1 <= pot <= 5:
        raise DataError("%s: potential should be 1-5" % where)
    SPECIES[sid] = dict(
        id=sid, name=d["name"], glyph=d["glyph"], color=d["color"], gcolor=d["gcolor"], ctype=d["ctype"],
        rarity=d["rarity"], floors=tuple(floors) if floors else None, scores=list(d["scores"]), hd=d["hd"],
        ac=d["ac"], learnset=_parse_learnset(sid, d["learnset"]), abilities=list(d["abilities"]),
        hidden=d["hidden"], saves=list(d.get("saves", [])), res=list(d.get("res", [])),
        vul=list(d.get("vul", [])), imm=list(d.get("imm", [])), cimm=list(d.get("cimm", [])),
        evo=d.get("evo"), field=d.get("field"), art=d.get("art", "quad"), desc=d.get("desc", ""),
        wild=list(d.get("wild", [])), legres=d.get("legres", 0), boss=boss, stage=stage,
        xp=RARITY_XP[d["rarity"]] + 15 * (stage - 1) + (40 if boss else 0), hard=d.get("hard", 0),
        prevo=None, minions=list(d.get("minions", [])), cr=cr, potential=pot,
        peoples=peoples, names=d.get("names", ""), titles=list(d.get("titles", [])),
        kit=d.get("kit", "trinket"), arms=list(d.get("arms", [])), guard_hp=float(d.get("guard_hp", 1.0)),
        purse=float(d.get("purse", 1.0)), schools=list(d.get("schools", [])), reactions=list(d.get("reactions", [])),
        event=d.get("event", ""),
    )
    ORDER.append(sid)


for _sid, _d in load("species.toml").items():
    _add(_sid, _d)

# ---------------------------------------------------------------- derived links
for _sid, _s in SPECIES.items():
    if _s["evo"]:
        for _to in [_s["evo"]["to"]] + list(_s["evo"].get("alt", [])):
            SPECIES[_to]["prevo"] = _sid
    for _slot in _s["minions"]:                 # a slot may offer a choice: "kobold_warrior|winged_kobold"
        for _m in _slot.split("|"):
            if _m not in SPECIES:
                raise DataError("%s: unknown minion %r" % (_where("species.toml", _sid), _m))

# Each guardian floor rolls one of its guardians whenever the floor is generated.
BOSSES = {5: ["g_black_wyrmling", "g_goblin_boss", "g_bugbear_chief"],
          10: ["g_ghast_gravecaller", "g_minotaur", "g_wight_lord"],
          15: ["g_fire_giant", "g_young_red_dragon", "g_hobgoblin_warlord"],
          20: ["g_aboleth", "g_drow_priestess", "g_death_priest", "g_beholder"], 25: ["g_lich", "g_vampire", "g_mummy_lord"]}
# Past floor 25, a deep guardian waits every fifth floor, in a rotation that moves on as you beat them.
DEEP_BOSSES = ["g_adult_red_dragon", "g_death_knight", "g_marilith", "g_adult_black_dragon", "g_vampire_umbral_lord",
               "g_balor", "g_dracolich", "g_purple_worm", "g_pit_fiend", "g_demilich", "g_death_tyrant", "g_ancient_red_dragon", "g_blob",
               # the demon princes and archdevils (Mordenkainen's Tome of Foes), taking their turn in the deep
               "g_demogorgon", "g_bael", "g_orcus", "g_moloch", "g_baphomet", "g_hutijin", "g_yeenoghu", "g_geryon",
               "g_juiblex", "g_titivilus", "g_zuggtmoy", "g_zariel", "g_grazzt", "g_frazurbluu"]
# Your first companion: a familiar, an alchemist's creation, a sellsword, a haunted blade, a hound or a
# risen servant.
STARTERS = ["pseudodragon", "homunculus", "warrior_infantry", "animated_flying_sword", "wolf", "skeleton"]

BIOMES = [
    (1, 5, "The Upper Warrens", "green"),
    (6, 10, "The Sunken Crypts", "blue"),
    (11, 15, "The Forge Halls", "red"),
    (16, 20, "The Underdark Reaches", "magenta"),
    (21, 25, "The Abyssal Deep", "magenta"),
]


def biome_for(floor):
    for lo, hi, name, color in BIOMES:
        if lo <= floor <= hi:
            return name, color
    return "The Endless Below", "red"


def get(sid):
    return SPECIES[sid]
