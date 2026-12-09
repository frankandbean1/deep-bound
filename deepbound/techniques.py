"""Techniques: the attacks, spells and tricks monsters use in battle.

Damage dice are written at tier 1 and multiply with the user's tier
(levels 1-4 x1, 5-10 x2, 11-16 x3, 17-20 x4), like 5e cantrip scaling.
uses=0 means at-will.  recharge=5 means "Recharge 5-6" (5e breath weapons).
The techniques themselves are in data/techniques.toml.
"""
from dataclasses import dataclass, fields
from .datafiles import load, check, where, DataError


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
    bonus: int = 0         # set on a weapon attack: a magic weapon's +N to hit and damage
    mastery: str = ""      # set on a weapon attack: what a hit does besides damage (arms.toml)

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

# Every flag the battle engine understands. A flag that isn't here is a typo, and stops start-up.
FLAGS = {
    "adv_vs_armor": "advantage against targets with high AC",
    "and_poison": "a failed save also poisons",
    "area": "hits every foe in a double battle, for 75% each",
    "autohit_if_blur": "never misses while the user is Blurred",
    "avarice": "more dice the more Dragon's Hoard the user has",
    "best_stat": "uses whichever of the user's abilities is highest (bond techniques)",
    "chromatic": "deals whichever element the foe is weakest to",
    "concentration": "the caster must keep its focus: damage forces a CON save (DC 10 or half the damage), "
                     "and failing, fainting or leaving the field ends it",
    "construct_disadv": "Constructs and Elementals save with disadvantage",
    "corrode": "lowers the target's AC",
    "death_knell": "bigger damage die against a wounded target",
    "devour": "heals the user when it knocks the target out",
    "dispel": "strips the target's beneficial effects",
    "weapon": "uses the dice, damage type and mastery of the weapon the user holds, if it holds one",
    "drain": "heals the user for half the damage",
    "dream_eat": "much stronger against a sleeping or dazed target",
    "explode": "the user faints afterwards",
    "eye_ray": "one random ray",
    "guard": "double battles: takes the attacks aimed at the partner until the user's next turn",
    "help": "double battles: the partner's next attack has advantage, or its next save technique +2 DC",
    "hibernate": "sleeps and heals",
    "lay_hands": "big heal and cures conditions",
    "mimic": "copies the foe's last technique",
    "mitosis": "temporary HP from its own HP",
    "petrify": "petrifies a target that is already restrained",
    "pilfer": "steals gold",
    "prismatic": "random damage type and condition",
    "purify": "cures the user's conditions",
    "pwstun": "stuns a badly wounded target, no save",
    "reckless": "the user is easier to hit until its next turn",
    "second_wind": "heals the user",
    "siphon": "drains a use from one of the foe's techniques",
    "sleep_pool": "puts the target to sleep if its HP is low enough",
    "soul_swap": "swaps HP percentages",
    "timeshift": "hastes and blurs the user",
    "undead_bane": "extra damage against Undead",
    "unholy_only": "the condition only lands on Undead and Fiends",
}


def _add(tid, d):
    check("techniques.toml", tid, d, ("name", "kind", "stat"), set(_FIELDS) - {"id"}, _TYPES)
    if d["kind"] not in KINDS:
        raise DataError("%s: unknown kind %r" % (where("techniques.toml", tid), d["kind"]))
    bad = [f for f in d.get("flags", ()) if f not in FLAGS]
    if bad:
        raise DataError("%s: unknown flag %s (known flags are listed in techniques.py)" % (
            where("techniques.toml", tid), ", ".join(repr(f) for f in bad)))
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
