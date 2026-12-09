"""Checks across data files: everything an entry refers to exists.

Each loader checks its own entries as it reads them. These checks need several files at once (a
species learning a technique, an item summoning a species), so they run after everything is loaded:
at start-up when data packs are installed, and in the test suite.
"""


def problems():
    """A list of problems, each naming the entry (and the pack it came from); empty when all is well."""
    from . import species as SP, techniques as TQ, items as IT, abilities as AB
    from .art import ART
    from .conditions import CONDITIONS
    from .core import DTYPES
    from .datafiles import where
    from .traits import ABILITIES, FIELD_SKILLS, TRAITS, PERSONALITIES
    out = []

    def bad(fname, eid, msg):
        out.append("%s: %s" % (where(fname, eid), msg))

    from .traits import LAIRS, SCHOOLS
    from .conditions import CONDITIONS
    for g, lair in LAIRS.items():
        if g not in SP.SPECIES or not SP.SPECIES[g]["boss"]:
            bad("traits.toml", "lairs." + lair["id"], "%r isn't a guardian" % g)
        for a in lair["actions"]:
            if a.get("cond") and a["cond"] not in CONDITIONS:
                bad("traits.toml", "lairs." + lair["id"], "unknown condition %r" % a["cond"])
    for sc, d in SCHOOLS.items():
        for _, t in d["spells"]:
            if t not in TQ.TECHS:
                bad("traits.toml", "schools." + sc, "unknown spell %r" % t)
    for sid, s in SP.SPECIES.items():
        for _, t in s["learnset"]:
            if t not in TQ.TECHS:
                bad("species.toml", sid, "learns unknown technique %r" % t)
            elif t in ("help", "guard", "struggle"):
                bad("species.toml", sid, "learns %r, which every monster already has where it applies" % t)
        if not any(lv <= 1 for lv, _ in s["learnset"]):
            bad("species.toml", sid, "learns nothing at level 1")
        for t in s["wild"]:
            if t not in TQ.TECHS:
                bad("species.toml", sid, "unknown wild technique %r" % t)
        for a in s["abilities"] + [s["hidden"]]:
            if a not in ABILITIES:
                bad("species.toml", sid, "unknown ability %r" % a)
        if len(s["glyph"]) != 1:
            bad("species.toml", sid, "glyph should be one character")
        if s["art"] not in ART:
            bad("species.toml", sid, "unknown art %r (one of %s)" % (s["art"], ", ".join(sorted(ART))))
        if s["field"] and s["field"] not in FIELD_SKILLS:
            bad("species.toml", sid, "unknown field skill %r" % s["field"])
        for c in s["cimm"]:
            if c not in CONDITIONS:
                bad("species.toml", sid, "unknown condition %r" % c)
        for d in s["res"] + s["vul"] + s["imm"]:
            if d not in DTYPES:
                bad("species.toml", sid, "unknown damage type %r" % d)
        evo = s["evo"]
        if evo:
            for to in [evo["to"]] + list(evo.get("alt", [])):
                if to not in SP.SPECIES:
                    bad("species.toml", sid, "ascends to unknown species %r" % to)
            if evo.get("item") and (evo["item"] not in IT.ITEMS or IT.ITEMS[evo["item"]]["kind"] != "catalyst"):
                bad("species.toml", sid, "ascension item %r is not a catalyst" % evo["item"])
    targets = [t for s in SP.SPECIES.values() if s["evo"] for t in [s["evo"]["to"]] + list(s["evo"].get("alt", []))]
    for t in sorted({t for t in targets if targets.count(t) > 1}):
        bad("species.toml", t, "more than one species ascends into it")
    for t in TQ.TECHS.values():
        if t.cond and t.cond not in CONDITIONS:
            bad("techniques.toml", t.id, "unknown condition %r" % t.cond)
        if t.dtype and t.dtype not in DTYPES:
            bad("techniques.toml", t.id, "unknown damage type %r" % t.dtype)
    for tid, tr in TRAITS.items():
        for d in tr.get("resist", []) + tr.get("vuln", []):
            if d not in DTYPES:
                bad("traits.toml", "traits." + tid, "unknown damage type %r" % d)
    for aid in ABILITIES:
        if aid not in AB.REGISTRY and aid not in AB.HANDLED_BY_FLAGS:
            bad("traits.toml", "abilities." + aid, "no behaviour for this ability (new abilities need code in "
                                                   "abilities.py; a data pack can only use existing ones)")
    for pid, d in PERSONALITIES.items():
        if d["tech"] not in TQ.TECHS:
            bad("traits.toml", "personalities." + pid, "unknown technique %r" % d["tech"])
    for iid, it in IT.ITEMS.items():
        if it.get("summons") and it["summons"] not in SP.SPECIES:
            bad("items.toml", iid, "summons unknown species %r" % it["summons"])
        for d in it.get("resist", []) + it.get("vuln", []):
            if d not in DTYPES:
                bad("items.toml", iid, "unknown damage type %r" % d)
        for c in it.get("cond_immune", []) + it.get("cures", []) + ([it["cond"]] if it.get("cond") else []):
            if c not in CONDITIONS and c != "*":                 # (cures = ["*"]: every condition)
                bad("items.toml", iid, "unknown condition %r" % c)
    return out
