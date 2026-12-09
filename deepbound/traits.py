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


# Feats: perks a creature of modest Potential chooses as it grows. Same fields as traits, plus hook,
# hp_per_level and save_prof.
_FEAT_FIELDS = tuple(f for f in _TRAIT_FIELDS if f not in ("good", "weight")) + ("hook", "hp_per_level", "save_prof")
for _id, _d in _DATA.get("feats", {}).items():
    check("traits.toml", "feats.%s" % _id, _d, ("name", "desc"), _FEAT_FIELDS,
          dict(name=str, desc=str, mods=dict, resist=list, vuln=list, flags=list, hook=str, hp_per_level=int,
               save_prof=list))
FEATS = dict(_DATA.get("feats", {}))

# Peoples: what a humanoid is born as (human, dwarf, drow...), with a small trait. Same fields as feats,
# plus adj, names (naming culture), weight and common (floors where it is four times as common).
for _id, _d in _DATA.get("peoples", {}).items():
    check("traits.toml", "peoples.%s" % _id, _d, ("name", "adj", "names", "desc"),
          _FEAT_FIELDS + ("weight", "common"),
          dict(name=str, adj=str, names=str, desc=str, mods=dict, resist=list, vuln=list, flags=list, hook=str,
               hp_per_level=int, save_prof=list, weight=int, common=list))
PEOPLES = {k: dict(dict(weight=10), **d) for k, d in _DATA.get("peoples", {}).items()}


def trait_name(tid):
    return TRAITS[tid]["name"]


FIELD_SKILLS = {k: (d["name"], d["desc"]) for k, d in _DATA["field_skills"].items()}

# Personalities: how a monster's bond grows, and its bond technique at Loyal.
for _id, _d in _DATA["personalities"].items():
    check("traits.toml", "personalities.%s" % _id, _d, ("name", "desc", "tech"), (), dict(name=str, desc=str, tech=str))
PERSONALITIES = dict(_DATA["personalities"])
PERSONALITY_ORDER = sorted(PERSONALITIES)


# Schools of magic: a caster is born to one its kind lists, and learns the school's spells too.
def _parse_spells(where, text):
    out = []
    for chunk in text.split():
        try:
            lv, techs = chunk.split(":")
            out += [(int(lv), t) for t in techs.split(",")]
        except ValueError:
            from .datafiles import DataError
            raise DataError("%s: bad spells chunk %r" % (where, chunk)) from None
    return out


for _id, _d in _DATA.get("schools", {}).items():
    check("traits.toml", "schools.%s" % _id, _d, ("name", "adj", "spells", "desc"), (),
          dict(name=str, adj=str, spells=str, desc=str))
SCHOOLS = {k: dict(d, spells=_parse_spells("traits.toml: schools.%s" % k, d["spells"]))
           for k, d in _DATA.get("schools", {}).items()}


# Guardian lairs: once a round the lair acts (battle/lair.py). Keyed here by the guardian that rules it.
_LAIR_KINDS = ("damage", "cond", "mend", "boon")
LAIRS = {}
for _id, _d in _DATA.get("lairs", {}).items():
    check("traits.toml", "lairs.%s" % _id, _d, ("name", "guardians", "actions"), (),
          dict(name=str, guardians=list, actions=list))
    for _a in _d["actions"]:
        if _a.get("kind") not in _LAIR_KINDS or not _a.get("text"):
            from .datafiles import DataError
            raise DataError("traits.toml: lairs.%s: each action needs text and a kind (%s)" % (
                _id, ", ".join(_LAIR_KINDS)))
    for _g in _d["guardians"]:
        LAIRS[_g] = dict(_d, id=_id)
