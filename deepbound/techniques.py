"""Techniques: the attacks, spells and tricks monsters use in battle.

Damage dice are written at tier 1 and multiply with the user's tier
(levels 1-4 x1, 5-10 x2, 11-16 x3, 17-20 x4), like 5e cantrip scaling.
uses=0 means at-will.  recharge=5 means "Recharge 5-6" (5e breath weapons).
The techniques themselves are in data/techniques.toml.
"""
from dataclasses import dataclass, fields
from .datafiles import load, check, DataError


@dataclass
class Tech:
    id: str
    name: str
    kind: str              # attack | save | auto | heal | buff | curse | temphp | special
    stat: str = "STR"      # ability that powers it (attack bonus / save DC / heal mod)
    dice: str = ""
    dtype: str = ""
    uses: int = 0
    recharge: int = 0
    save: str = ""         # save ability for 'save' techniques (or rider save for attacks)
    half: bool = False     # half damage on a successful save
    hits: int = 1
    cond: str = ""
    dur: int = 2
    chance: float = 1.0    # chance the rider condition triggers on hit
    extra: tuple = ()      # (dice, dtype) bonus damage on hit
    flags: tuple = ()
    prio: int = 0
    melee: bool = True
    desc: str = ""

    @property
    def damaging(self):
        return ((bool(self.dice) and self.kind in ("attack", "save", "auto"))
                or "eye_ray" in self.flags or "prismatic" in self.flags)


TECHS = {}
_FIELDS = {f.name: f for f in fields(Tech)}
_TYPES = dict(name=str, kind=str, stat=str, dice=str, dtype=str, uses=int, recharge=int, save=str, half=bool,
              hits=int, cond=str, dur=int, chance=(int, float), extra=list, flags=list, prio=int, melee=bool,
              desc=str)
KINDS = ("attack", "save", "auto", "heal", "buff", "curse", "temphp", "special")


def _add(tid, d):
    check("techniques.toml", tid, d, ("name", "kind", "stat"), set(_FIELDS) - {"id"}, _TYPES)
    if d["kind"] not in KINDS:
        raise DataError("techniques.toml [%s]: unknown kind %r" % (tid, d["kind"]))
    kw = dict(d)
    kw.setdefault("melee", kw["kind"] == "attack" and kw["stat"] == "STR")
    for k in ("extra", "flags"):
        if k in kw:
            kw[k] = tuple(kw[k])
    if "chance" in kw:
        kw["chance"] = float(kw["chance"])
    TECHS[tid] = Tech(id=tid, **kw)


for _tid, _d in load("techniques.toml").items():
    _add(_tid, _d)


def get(tid):
    return TECHS[tid]
