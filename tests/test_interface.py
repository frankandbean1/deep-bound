"""Heal the party with the fewest draughts; gear comparison; bestiary lore and filters."""
from deepbound.core import RNG
from deepbound.monster import generate
from test_replay import headless


def test_heal_the_party_uses_the_fewest_draughts(game):
    p = game.player
    a, b = generate("ogre", 10), generate("guard", 10)
    p.party = [a, b]
    p.inv = {"healing_draught": 5, "greater_draught": 2}
    a.hp = a.max_hp - 45                 # one Greater covers it (not three Healing)
    b.hp = b.max_hp - 15                 # one Healing covers it
    done = dict((m.uid, used) for m, used in game.heal_party())
    assert done[a.uid] == ["greater_draught"] and done[b.uid] == ["healing_draught"]
    assert a.hp == a.max_hp and b.hp == b.max_hp
    b.hp = b.max_hp - 3                  # a scratch: not worth a draught
    assert game.heal_party() == []


def test_gear_comparison_reads_the_difference(game):
    ui = headless()
    ui.game = game
    RNG.seed(1)
    m = generate("guard", 8)
    m.armor = "chain_mail"                              # (AC 16, then plate's 18)
    assert "+2 AC" in ui.gear_compare(m, "plate")
    assert "damage" in ui.gear_compare(m, "longsword")


def test_the_bestiary_fills_in_as_you_fight(game):
    ui = headless()
    ui.game = game
    d = game.player.dex("knight")
    d.update(seen=True, defeated=0)
    text = "\n".join(ui.species_lines("knight"))
    assert "Defences" not in text and "Beat one" in text
    d["defeated"] = 1
    assert "Defences" in "\n".join(ui.species_lines("knight"))
    d["defeated"] = 3
    text = "\n".join(ui.species_lines("knight"))
    assert "Habitat" in text and "Nature" not in text
    d["bound"] = True
    text = "\n".join(ui.species_lines("knight"))
    assert "Nature" in text and "Ascends into" in text


def test_bestiary_filters(game):
    ui = headless()
    ui.game = game
    game.player.dex("wolf").update(seen=True)
    picks = iter([1])                                       # "Seen but not bound"
    ui.choose = lambda *a, **k: next(picks)
    label, test = ui.bestiary_filter()
    assert test("wolf") and not test("knight")
    picks = iter([3, 0])                                    # by type: the first type, alphabetically
    label, test = ui.bestiary_filter()
    assert label == "Aberration" and test("beholder") and not test("wolf")
