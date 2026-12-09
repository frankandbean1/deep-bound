"""The compact battle log and the settings file."""
import json
import os

from deepbound import battlelog as BL, settings as S
from deepbound.core import strip_markup


def c(line):
    out = BL.compact(line)
    return None if out is None else strip_markup(out)


def test_attack_rolls_lose_their_arithmetic():
    assert c("  {gray}[d20 15 +7 = 22 vs AC 16]{/} Hit!") is None
    assert c("  {gray}[d20 (dis) 5/9 +7 = 12 vs AC 16]{/} Miss!") == "  Miss!"
    assert c("  {gray}[d20 1 +5 = 6 vs AC 17]{/} Miss! {gray}(natural 1){/}") == "  Miss! (natural 1)"
    assert c("  {gray}[d20 20 +5 = 25 vs AC 17]{/} {yellow}CRITICAL HIT!{/}") == "  CRITICAL HIT!"
    assert c("  {gray}[d20 3 +5 = 8 vs AC 17]{/} Hit! {cyan}(it blinks in from nowhere){/}") == \
        "  Hit! (it blinks in from nowhere)"


def test_saves_read_as_words():
    assert c("  {green}Gray Ooze{/} {gray}[DEX save: 18 +2 = 20 vs DC 17]{/} {green}Success!{/}") == "  Gray Ooze saves."
    assert c("  {green}Gray Ooze{/} {gray}[CON save dis: 3/9 +2 = 5 vs DC 17]{/} {red}Failed!{/}") == \
        "  Gray Ooze fails its save."
    assert c("  {red}Boss{/} {gray}[CON save 18 vs DC 21]{/} fails... {magenta}but uses Legendary Resistance!{/} (0 left)") \
        == "  Boss fails... but uses Legendary Resistance! (0 left)"


def test_binding_keeps_the_story_drops_the_numbers():
    assert c("{gray}(base +8, binder rank +1, wounds +6){/}") is None
    assert c("  Seal: {green}Gray Ooze{/} weakens! (5 +7 = 12 vs DC 15)  {green}#{/}{gray}...{/}") == "  Seal: Gray Ooze weakens!  #..."
    assert c("  Seal: (12 -1 = 11) ...but {red}Boss{/} {magenta}refuses with Legendary Resistance!{/} (1 left)") == \
        "  Seal: Boss refuses with Legendary Resistance! (1 left)"
    # the throw line keeps its DC: that is the number the player plans around
    assert "DC 15" in c("You hurl a {cyan}Clay Vessel{/} and chalk the binding circle! {yellow}Binding DC 15{/}")


def test_other_lines_pass_through_and_full_mode_is_untouched():
    lines = ["Gray Ooze uses Tackle!", "  {gray}[d20 15 +7 = 22 vs AC 16]{/} Hit!", "  Wolf takes 5 bludgeoning damage."]
    assert BL.render(lines, False) == lines
    assert BL.render(lines, True) == [lines[0], lines[2]]


def test_settings_round_trip(tmp_path, monkeypatch):
    from deepbound import game
    monkeypatch.setattr(game, "SAVE_DIR", str(tmp_path))
    assert S.load() == S.DEFAULTS
    S.save(dict(S.DEFAULTS, compact=True))
    assert S.load()["compact"] is True
    with open(os.path.join(str(tmp_path), "settings.json"), "w") as fh:
        json.dump({"compact": 1, "bogus": 3}, fh)
    assert S.load() == dict(S.DEFAULTS, compact=True)
    with open(os.path.join(str(tmp_path), "settings.json"), "w") as fh:
        fh.write("not json")
    assert S.load() == S.DEFAULTS
