"""The open-rules credits: the SRD 5.2 attribution is shown in the game, and CREDITS.md names every creature."""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))

from deepbound.ui.text import CREDITS_TEXT          # noqa: E402

ATTRIBUTION = ('This work includes material from the System Reference Document 5.2 ("SRD 5.2") by Wizards of '
               'the Coast LLC')


def test_the_game_and_credits_file_carry_the_attribution():
    md = open(os.path.join(ROOT, "CREDITS.md"), encoding="utf-8").read()
    for text in (" ".join(CREDITS_TEXT.split()), " ".join(md.split())):
        assert ATTRIBUTION in text
        assert "creativecommons.org/licenses/by/4.0" in text and "Fan Content Policy" in text


def test_every_creature_is_credited_to_its_book():
    import roster
    block, unknown = roster.credits_block()
    assert unknown == []
    md = open(os.path.join(ROOT, "CREDITS.md"), encoding="utf-8").read()
    assert block in md, "run tools/roster.py to refresh the lists in CREDITS.md"
