"""Raising the dead (Nuzlocke rules): a humanoid in the graveyard can come back as undead.

Mortimer the necromancer, in town, raises any dead humanoid for gold; an Animate Dead scroll raises one that
fell on this trip, on the spot. The undead form follows how strong it was in life (a zombie or skeleton up
to a death knight aspirant). It keeps its name, people, aptitudes, personality (and identity) and level, half its bond, and
a scar: the Risen trait. It also resents being raised: until it trusts you (Familiar) it may turn on you and
slip away, like a humanoid bound by force.
"""
from . import species as SP
from .core import RNG
from .monster import Monster, generate

# (highest challenge rating, undead forms): the first band its living kind's rating fits
FORMS = [(0.5, ("zombie", "skeleton")), (1, ("ghoul",)), (2, ("ghast",)), (4, ("wight",)), (6, ("revenant",)),
         (10, ("graveyard_revenant",)), (99, ("death_knight_aspirant",))]


def raisable(m):
    """Only people (humanoids) can be raised; guardians can't."""
    return m.sp["ctype"] == "Humanoid" and not m.sp["boss"]


def form_for(m):
    cr = m.sp.get("cr") or 0
    for top, forms in FORMS:
        if cr <= top:
            ok = [f for f in forms if f in SP.SPECIES]
            if ok:
                return RNG.choice(ok)
    return "zombie"


def cost(m):
    """What Mortimer asks."""
    return 60 * m.level + 100


def raise_dead(game, rec):
    """Raise the graveyard record rec. Returns the risen monster (in the party, or the Menagerie)."""
    p = game.player
    old = Monster.from_dict(rec["mon"])
    m = generate(form_for(old), old.level, gleaming=old.gleaming)
    m.nick, m.given, m.surname, m.people = old.nick, old.given, old.surname, old.people
    m.apt, m.asi, m.uid = dict(old.apt), dict(old.asi), old.uid      # (the same uid keeps its personality)
    m.bond, m.kills, m.caught_floor = old.bond // 2, old.kills, old.caught_floor
    m.traits = [t for t in old.traits if t != "risen"][:2] + ["risen"]
    m.resentful, m.escape_warned, m.wage = True, False, 0
    m.restore()
    if rec in p.graveyard:
        p.graveyard.remove(rec)
    (p.party if len(p.party) < 6 else p.vault).append(m)
    p.dex(m.sid).update(seen=True, bound=True)
    p.stats["raised"] = p.stats.get("raised", 0) + 1
    return m


def raisable_records(game, this_trip=False):
    p = game.player
    return [r for r in p.graveyard if raisable(Monster.from_dict(r["mon"])) and
            (not this_trip or r.get("trip") == p.runs)]
