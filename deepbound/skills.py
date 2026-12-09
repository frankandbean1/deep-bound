"""The binder's skill checks: Persuasion, Intimidation, Stealth and Insight.

A check is d20 + the binder's proficiency in the skill (from the path and background; +2, rising with
Binder Rank, and twice that if both give it) + the lead monster's modifier in the skill's ability: a
charming monster helps you talk, a stealthy one helps you creep. Checks are rolled where something is at
stake: haggling, parleying with a war band, sneaking up on a ritual or a sleeping dragon, seeing through a
prisoner who isn't what it seems.
"""
from .core import d20

SKILLS = {
    "persuasion": ("Persuasion", "CHA", "Talk your way to a better price, or a war band out of a fight."),
    "intimidation": ("Intimidation", "CHA", "Make captors give up a prisoner, or a war band give up its gold."),
    "stealth": ("Stealth", "DEX", "Creep up on a war band or a ritual and strike first, or into a dragon's hoard."),
    "insight": ("Insight", "WIS", "See through a lie: a prisoner who is not a prisoner, a hard bargain."),
    "medicine": ("Medicine", "WIS", "Save a dying monster after a battle, before its death saves run out."),
}


def proficiency(player):
    """The binder's proficiency bonus: +2, +3 from Binder Rank 5, +4 from 9, +5 from 13."""
    return 2 + max(0, player.rank() - 1) // 4


def proficient(player, skill):
    """0, 1 or 2 (expertise): how many of the path and background give this skill."""
    from .summoner import sources
    return sum(1 for s in sources(player) if skill in s.get("skills", []))


def helper(game, skill):
    """The monster lending its talent: the healthy party member with the best modifier."""
    stat = SKILLS[skill][1]
    able = [m for m in game.player.party if m.hp > 0]
    return max(able, key=lambda m: m.mod(stat)) if able else None


def bonus(game, skill):
    p = game.player
    m = helper(game, skill)
    return proficiency(p) * proficient(p, skill) + (m.mod(SKILLS[skill][1]) if m else 0)


def check(game, skill, dc):
    """Roll it. Returns (success, a short note for the log: "[Persuasion 14 +5 = 19 vs DC 15]")."""
    r = d20()[0]
    b = bonus(game, skill)
    ok = r + b >= dc
    note = "{gray}[%s %d %s %d = %d vs DC %d]{/}" % (SKILLS[skill][0], r, "-" if b < 0 else "+", abs(b), r + b, dc)
    return ok, note


def dc_for(game, base=10, extra=0):
    """A check's difficulty: a base, a point for every three floors, and whatever the moment adds."""
    return base + game.floor_no // 3 + extra


def label(game, skill):
    """ "Persuasion +5" for menus."""
    b = bonus(game, skill)
    return "%s %s%d" % (SKILLS[skill][0], "-" if b < 0 else "+", abs(b))
