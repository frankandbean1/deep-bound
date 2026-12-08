"""Curses front-end: map view, battle screen, menus, sheets.

CursesUI is assembled from one part per area of the game:

  base.py       drawing primitives, menus, dialogs, text helpers
  field.py      the town and dungeon map, sidebar, main loop, look mode
  screens.py    inventory, party, gear, Menagerie, monster sheets, bestiary, summoner sheet
  battle_ui.py  the battle screen and battle menus
  title.py      title screen, character creation, the top-level loop
  text.py       help and intro text
"""
from .base import BaseUI
from .field import FieldMixin
from .screens import ScreensMixin
from .battle_ui import BattleMixin
from .title import TitleMixin


class CursesUI(TitleMixin, BattleMixin, ScreensMixin, FieldMixin, BaseUI):
    pass


__all__ = ["CursesUI"]
