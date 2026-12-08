"""Species abilities (innate passives) and individual traits (random modifiers)."""

from .datafiles import load, check

_DATA = load("traits.toml")
_TRAIT_FIELDS = ("good", "weight", "mods", "ac", "init", "crit", "hit", "dmg", "saves", "hp_pct", "xp", "will",
                 "resist", "vuln", "rider", "flags")
for _sect in ("abilities", "traits", "field_skills"):
    for _id, _d in _DATA[_sect].items():
        check("traits.toml", "%s.%s" % (_sect, _id), _d, ("name", "desc"),
              _TRAIT_FIELDS if _sect == "traits" else (),
              dict(name=str, desc=str, good=int, weight=int, mods=dict, resist=list, vuln=list, flags=list))

# Abilities: every species is born with one of two, or (rarely) a hidden one. Behaviour is in
# abilities.py.
ABILITIES = {k: (d["name"], d["desc"]) for k, d in _DATA["abilities"].items()}


def ability_name(aid):
    return ABILITIES.get(aid, (aid.title(), ""))[0]


def ability_desc(aid):
    return ABILITIES.get(aid, ("", ""))[1]


# Traits: random per-individual modifiers.  good: 1 positive, 0 mixed, -1 flaw.
# will: modifier to the monster's saving throws against binding (positive = harder).
TRAITS = {k: dict(dict(good=1, weight=10), **d) for k, d in _DATA["traits"].items()}


def trait_name(tid):
    return TRAITS[tid]["name"]


FIELD_SKILLS = {k: (d["name"], d["desc"]) for k, d in _DATA["field_skills"].items()}

# Personalities: how a monster's bond grows, and its bond technique at Loyal.
for _id, _d in _DATA["personalities"].items():
    check("traits.toml", "personalities.%s" % _id, _d, ("name", "desc", "tech"), (), dict(name=str, desc=str, tech=str))
PERSONALITIES = dict(_DATA["personalities"])
PERSONALITY_ORDER = sorted(PERSONALITIES)
