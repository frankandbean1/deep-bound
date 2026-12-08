"""Game state: runs, exploration, events, growth, quests, saving.

Game is put together from one mixin per part (setup, helpers, runs, movement, interactions,
battles, growth, useitems). The save-folder settings stay here, so tools and tests can change
them on deepbound.game."""
import json
import os

from .. import saves
from ..player import Player

SAVE_DIR = os.environ.get("DEEPBOUND_SAVE_DIR", os.path.join(os.path.expanduser("~"), ".deepbound"))
SAVE_PATH = os.path.join(SAVE_DIR, "save.json")
DANGER_HP = 0.35            # the team counts as badly hurt under this share of its health (see team_danger)
SLOTS = 3                   # save slots: 1 is save.json (as it always was), the others save2.json, save3.json


def slot_path(n):
    return SAVE_PATH if n == 1 else os.path.join(SAVE_DIR, "save%d.json" % n)


def slot_summary(n):
    """One line about the game saved in slot n, or None if the slot is empty."""
    path = slot_path(n)
    if not os.path.exists(path):
        return None
    try:
        with open(path) as fh:
            d = json.load(fh)
        p = Player.from_dict(saves.migrate(d)["player"])
    except Exception:
        return "{red}(can't be read){/}"
    where = "in the Undervault, floor %d" % d.get("floor_no", 0) if d.get("mode") == "dungeon" else "in Lanternfall"
    return "%s, Binder Rank %d, deepest floor %d, %s%s" % (
        p.name, p.rank(), p.deepest, where, "  {yellow}(won){/}" if p.flags.get("victory") else "")


from .setup import SetupMixin  # noqa: E402
from .helpers import HelpersMixin  # noqa: E402
from .runs import RunsMixin  # noqa: E402
from .movement import MovementMixin  # noqa: E402
from .interactions import InteractionsMixin  # noqa: E402
from .battles import BattlesMixin  # noqa: E402
from .growth import GrowthMixin  # noqa: E402
from .useitems import ItemsMixin  # noqa: E402


class Game(SetupMixin, HelpersMixin, RunsMixin, MovementMixin, InteractionsMixin, BattlesMixin, GrowthMixin, ItemsMixin):
    def __init__(self, ui, controller=None):
        self.ui = ui
        self.controller = controller or ui
        self.player = None
        self.mode = "town"
        self.floor = None
        self.floor_no = 0
        self.pos = (0, 0)
        self.run = {}
        self.town = None
        self.over = False
        self.replaying = False      # watching a replay: never saves
        self.slot = 1
