"""Core constants, dice and helpers shared by every module."""
import random
import re

RNG = random.Random()

ABILS = ["STR", "DEX", "CON", "INT", "WIS", "CHA"]
ABIL_NAMES = {
    "STR": "Strength", "DEX": "Dexterity", "CON": "Constitution",
    "INT": "Intelligence", "WIS": "Wisdom", "CHA": "Charisma",
}

DTYPES = ["acid", "bludgeoning", "cold", "fire", "force", "lightning", "necrotic",
          "piercing", "poison", "psychic", "radiant", "slashing", "thunder"]
PHYSICAL = {"bludgeoning", "piercing", "slashing"}
DTYPE_COLOR = {
    "acid": "green", "bludgeoning": "white", "cold": "cyan", "fire": "red",
    "force": "magenta", "lightning": "yellow", "necrotic": "gray", "piercing": "white",
    "poison": "green", "psychic": "magenta", "radiant": "yellow", "slashing": "white",
    "thunder": "blue",
}

CTYPES = ["Beast", "Plant", "Ooze", "Fey", "Elemental", "Undead", "Construct",
          "Monstrosity", "Fiend", "Aberration", "Dragon", "Celestial", "Humanoid", "Giant"]

RARITIES = ["Common", "Uncommon", "Rare", "Very Rare", "Legendary"]
RARITY_COLOR = {"Common": "white", "Uncommon": "green", "Rare": "cyan",
                "Very Rare": "magenta", "Legendary": "red"}
RARITY_WEIGHT = {"Common": 100, "Uncommon": 38, "Rare": 11, "Very Rare": 2.5, "Legendary": 0.35}
RARITY_WILL = {"Common": 0, "Uncommon": 2, "Rare": 4, "Very Rare": 7, "Legendary": 11}
RARITY_XP = {"Common": 40, "Uncommon": 55, "Rare": 75, "Very Rare": 110, "Legendary": 180}
RARITY_GOLD = {"Common": 4, "Uncommon": 7, "Rare": 12, "Very Rare": 25, "Legendary": 60}

MAX_LEVEL = 20
PARTY_MAX = 6
GLEAM_ODDS = 160          # 1 in N wild monsters is Gleaming
MAX_FLOOR = 25


def mod(score):
    return (score - 10) // 2


def fmt_mod(m):
    return "+%d" % m if m >= 0 else str(m)


def roll(n, s):
    return sum(RNG.randint(1, s) for _ in range(max(0, n)))


_DICE_RE = re.compile(r"^(\d+)d(\d+)([+-]\d+)?$")


def parse_dice(expr):
    """'2d6+1' -> (2, 6, 1)."""
    m = _DICE_RE.match(expr.replace(" ", ""))
    if not m:
        return (0, 0, int(expr) if expr.lstrip("-").isdigit() else 0)
    return int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)


def roll_dice(expr, mult=1, crit=False):
    n, s, b = parse_dice(expr)
    n *= mult
    if crit:
        n *= 2
    return roll(n, s) + b


def avg_dice(expr, mult=1):
    n, s, b = parse_dice(expr)
    return n * mult * (s + 1) / 2 + b


def dice_text(expr, mult=1, bonus=0):
    n, s, b = parse_dice(expr)
    b += bonus
    t = "%dd%d" % (n * mult, s) if n else ""
    if b:
        t += ("+%d" % b if b > 0 else "%d" % b) if t else str(b)
    return t or "0"


def d20(adv=0):
    """Returns (kept roll, [all rolls]). adv>0 advantage, adv<0 disadvantage."""
    a = RNG.randint(1, 20)
    if adv == 0:
        return a, [a]
    b = RNG.randint(1, 20)
    return (max(a, b) if adv > 0 else min(a, b)), [a, b]


def chance(p):
    return RNG.random() < p


def weighted_choice(items):
    """items: list of (value, weight)."""
    total = sum(w for _, w in items)
    if total <= 0:
        return items[0][0] if items else None
    r = RNG.random() * total
    for v, w in items:
        r -= w
        if r <= 0:
            return v
    return items[-1][0]


MARK_RE = re.compile(r"\{(/|[a-z]+)\}")


def strip_markup(s):
    return MARK_RE.sub("", s)


def tier_for(level):
    """Damage dice multiplier, like 5e cantrip scaling (levels 1/5/11/17)."""
    if level >= 17:
        return 4
    if level >= 11:
        return 3
    if level >= 5:
        return 2
    return 1


def prof_for(level):
    return 2 + (level - 1) // 4


def xp_to_next(level):
    return 45 * level + 3 * level * level
