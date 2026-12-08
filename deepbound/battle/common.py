"""Small helpers shared by the battle modules."""
from ..core import DTYPE_COLOR, RARITY_COLOR
from ..conditions import INCAP


HARD_CONDS = INCAP | {"restrained", "charmed", "frightened", "blinded", "confused"}


def dmg_word(dtype):
    return "{%s}%s{/}" % (DTYPE_COLOR.get(dtype, "white"), dtype)


def _rc(rarity):
    return RARITY_COLOR[rarity]


def _seals(fails, succ):
    return "{green}%s{/}{gray}%s{/}{red}%s{/}" % ("#" * fails, "." * (4 - fails - succ), "x" * succ)
