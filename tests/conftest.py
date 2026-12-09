"""Shared fixtures. Saves go to a throwaway folder so tests never touch a real save."""
import os
import sys
import tempfile

os.environ["DEEPBOUND_SAVE_DIR"] = tempfile.mkdtemp(prefix="deepbound-test-")
os.environ["DEEPBOUND_BACKUP_DIR"] = tempfile.mkdtemp(prefix="deepbound-test-backups-")
os.environ["DEEPBOUND_MODS_DIR"] = tempfile.mkdtemp(prefix="deepbound-test-mods-")   # the base game only
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import pytest                                   # noqa: E402
from deepbound.bot import BotUI                 # noqa: E402
from deepbound.core import RNG, strip_markup    # noqa: E402


class RecordingUI(BotUI):
    """Headless UI that records battle and log text instead of drawing it."""

    def __init__(self):
        super().__init__(False)
        self.lines = []

    def battle_msg(self, b, t):
        self.lines.append(strip_markup(t))

    def battle_pause(self, b):
        pass

    def log(self, t):
        self.lines.append(strip_markup(t))

    def dialog(self, who, t):
        self.lines.append(strip_markup(t))

    def text(self):
        return "\n".join(self.lines)


@pytest.fixture
def game():
    from deepbound.game import Game
    RNG.seed(12345)
    ui = RecordingUI()
    g = Game(ui)
    ui.game = g
    g.new_game("Tester", "pseudodragon")
    return g


@pytest.fixture
def battle_for(game):
    """battle_for(party, foe, kind='wild') -> Battle ready to run, with a stocked inventory."""
    from deepbound.battle import Battle

    def make(party, foe, kind="wild", depth=10):
        game.player.party = list(party)
        game.player.add_item("clay_vessel", 20)
        game.start_run(depth)
        game.floor_no = depth
        game.floor.mods = []            # no random floor conditions in focused tests
        return Battle(game, [foe] if not isinstance(foe, list) else foe, kind=kind,
                      trainer=dict(name="Rival", reward=10) if kind == "trainer" else None)
    return make
