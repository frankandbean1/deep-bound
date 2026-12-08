"""Turn-based battle engine: d20 attacks vs AC, saving throws, damage types, conditions, binding.

The engine is split by topic; Battle (engine.py) puts the parts together:

  combatant.py   Combatant: one monster on the field
  targeting.py   which techniques aim at foes, partners or both
  flow.py        messages and the main loop
  summoner.py    summoner actions          binding.py   vessels and seals
  turns.py       start and end of turns    techniques.py  every technique
  effects.py     saves, conditions, damage rewards.py   fainting, XP, gold
  ai.py          how monsters choose
"""
from .combatant import Combatant
from .common import HARD_CONDS, dmg_word
from .engine import Battle
from .targeting import AREA_SPREAD, PARTNER_ONLY, SELF_SPECIAL, SUPPORT, is_area, partner_only, targets_ally, targets_foe

__all__ = ["Battle", "Combatant", "HARD_CONDS", "dmg_word", "AREA_SPREAD", "PARTNER_ONLY", "SELF_SPECIAL", "SUPPORT",
           "is_area", "partner_only", "targets_ally", "targets_foe"]
