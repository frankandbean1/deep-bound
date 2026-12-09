"""The curses screens draw without errors (on a fake screen), for every kind of battle."""
import re

import pytest

from deepbound.battle import Battle
from deepbound.core import strip_markup
from deepbound.monster import generate
from test_replay import headless


@pytest.mark.parametrize("plain", [False, True])
def test_every_kind_of_battle_draws(game, plain):
    ui = headless()
    ui.settings["plain_lines"] = plain
    ui.set_lines()
    drawn = []
    put = ui.put
    ui.put = lambda y, x, text, *a, **k: (drawn.append(text), put(y, x, text, *a, **k))
    ui.game = game
    game.ui = game.controller = ui
    p = game.player
    p.party = [generate("pseudodragon", 8), generate("myconid_sprout", 8)]
    game.start_run(3)
    trainer = dict(name="Corvin", reward=50)
    for kind in ("wild", "trainer", "boss"):
        for double in (False, True):
            foes = [generate("wolf", 6), generate("gray_ooze", 6)]
            b = Battle(game, foes, kind=kind, double=double, trainer=trainer if kind == "trainer" else None)
            ui.battle = b
            b.msg("Something happens.")
            drawn.clear()
            ui.draw_battle(b)
            screen = "".join(drawn)
            for m in (foes[0], p.party[0]):             # both sides are named, with their level
                assert "%s  Lv %d" % (re.sub(r"\{/?[a-z]*\}", "", m.label()), m.level) in screen, (kind, double)
            foes[0].hp = 0                      # a fainted team member shows as x
            ui.draw_battle(b)


def test_the_victory_screen_names_the_guardian_beaten(game):
    from deepbound import species as SP
    from deepbound.dungeon import make_guardian
    ui = headless()
    ui.game = game
    game.ui = game.controller = ui
    shown = []
    ui.dialog = lambda title, text, *a, **k: shown.append((title, text))
    game.start_run(1)
    game.go_to_floor(25)
    for sid in SP.BOSSES[25]:
        shown.clear()
        game.boss_down(make_guardian(sid, 25), bound=False)
        assert shown[-1][0] == "VICTORY" and SP.get(sid)["name"] in shown[-1][1]


def battle_ui(game, keys):
    ui = headless(iter(keys).__next__)
    ui.game = game
    game.ui = game.controller = ui
    p = game.player
    p.party = [generate("pseudodragon", 8), generate("myconid_sprout", 8)]
    game.start_run(3)
    b = Battle(game, [generate("wolf", 3)], kind="wild")
    game.battle_spot = (game.pos[0] + 1, game.pos[1])
    ui.battle_start(b)
    return ui, b


def test_tab_shows_the_map_mid_battle_and_goes_back(game):
    ui, b = battle_ui(game, ["\t", "x", "c", "1", "1"])         # Tab, any key, c (log style), Fight, technique
    maps = []
    draw_main = ui.draw_main
    ui.draw_main = lambda: (maps.append(ui.battle), draw_main())
    compact = ui.settings["compact"]
    act = ui.choose_action(b)
    assert act[0] == "tech"
    assert None in maps                         # the map was drawn, as the map (not under the battle)
    assert ui.battle is b                       # and the battle came back
    assert ui.settings["compact"] != compact    # c switched the log style from the menu


def test_the_end_of_battle_card_sums_up_what_happened(game):
    ui, b = battle_ui(game, [])
    foe = b.foe.mon
    b.result, b.defeated, b.gold_won = "win", [foe], 17
    b.log += ["Pseudodragon gains {cyan}30 XP{/}.", "Myconid Sprout gains {cyan}15 XP{/}.", "Pseudodragon gains {cyan}5 XP{/}.",
              "{yellow}Pseudodragon grew to level 9!{/}"]
    game.player.party[1].hp = 0
    text = "\n".join(ui.battle_results(b))
    assert "Defeated" in text and "Wolf" in text and "17" in text
    assert "Pseudodragon {cyan}+35{/}" in text and "Myconid Sprout {cyan}+15{/}" in text
    assert "grew to level 9" in text and "Fainted" in text


def test_the_map_log_dims_what_came_before_your_last_move(game):
    ui = headless()
    ui.game = game
    drawn = []
    ui.put_mk = lambda y, x, text, *a, **k: drawn.append(text)
    ui.log("an old message")
    ui.msg_mark = ui.msg_count
    ui.log("a {yellow}new{/} message")
    ui.draw_log(0, 20, 100, 6)
    assert "{gray}an old message{/}" in drawn
    assert "a {yellow}new{/} message" in drawn


def test_list_screens_pick_by_key_click_or_escape(game):
    from deepbound.monster import generate as gen
    mons = [gen("pseudodragon", 5), gen("myconid_sprout", 5), gen("gargoyle", 5)]
    ui = headless(iter(["\x1b"]).__next__)
    ui.game = game
    assert ui.choose_monster("Pick", mons) is None                  # Esc backs out
    ui = headless(iter(["\x1b", "\x1b", "2"]).__next__)
    ui.game = game
    assert ui.choose_monster("Pick", mons, cancel=False) == 1        # ...unless it can't be cancelled
    ui = headless(iter(["s", "s", "\n"]).__next__)
    ui.game = game
    assert ui.choose_monster("Pick", mons) == 2                       # arrows (s = down) and Enter


def test_screens_draw_cards_for_monsters_items_and_shops(game):
    from deepbound import town
    ui = headless(iter(["\x1b"] * 10).__next__)
    ui.game = game
    game.ui = game.controller = ui
    drawn = []
    put_mk = ui.put_mk
    ui.put_mk = lambda y, x, text, *a, **k: (drawn.append(text), put_mk(y, x, text, *a, **k))[1]
    game.player.add_item("healing_draught", 3)
    ui.party_screen()
    assert any("Techniques" in t for t in drawn) and any("Bond" in t for t in drawn)
    drawn.clear()
    ui.inventory_screen()
    assert any("Healing Draught" in t for t in drawn)
    drawn.clear()
    town.shop(game, "Bram's Provisions", [("healing_draught", 25)], sell=True)
    assert any("25g each" in strip_markup(t) for t in drawn) and any("You have" in t for t in drawn)
    drawn.clear()
    ui.show_monster(game.player.party[0])
    assert any("Ability scores" in t for t in drawn) and any("Defences" in t for t in drawn)


def test_the_map_draws_stone_walls_or_plain_ones(game):
    game.start_run(1)
    for plain, wall in ((False, "▓"), (True, "#")):
        ui = headless()
        ui.game = game
        game.ui = ui
        ui.settings["plain_lines"] = plain
        ui.set_lines()
        drawn = []
        put = ui.put
        ui.put = lambda y, x, text, *a, **k: (drawn.append(text), put(y, x, text, *a, **k))[1]
        ui.draw_floor(0, 1, 80, 30)
        assert wall in drawn and (plain or "#" not in drawn)
        f = game.floor
        wx, wy = next((x, y) for y in range(len(f.tiles)) for x in range(len(f.tiles[0]))
                      if f.tiles[y][x] == "#" and f.explored[y][x] and (x, y) in f.visible)
        assert ui.map_char(wx, wy) == wall and ui.map_char(*game.pos) == "@"


def test_the_remaining_screens_draw_as_lists_with_details(game):
    from deepbound import quests as QS
    ui = headless(iter(["\x1b"] * 20).__next__)
    ui.game = game
    game.ui = game.controller = ui
    p = game.player
    p.quests = [QS.make_quest(game)]
    drawn = []
    put_mk = ui.put_mk
    ui.put_mk = lambda y, x, text, *a, **k: (drawn.append(strip_markup(text)), put_mk(y, x, text, *a, **k))[1]
    for screen, expect in ((ui.bestiary_screen, "Bestiary"), (ui.summoner_screen, "Collection"),
                           (ui.menagerie, "Menagerie"), (ui.options_screen, "Battle log: "),
                           (ui.quest_screen, "Reward")):
        drawn.clear()
        screen()
        assert any(expect in t for t in drawn), (screen.__name__, expect)


def test_battle_speed_has_three_settings_and_the_old_fast_switch_carries_over(tmp_path, monkeypatch):
    import json
    from deepbound import game as G, settings as SETTINGS
    monkeypatch.setattr(G, "SAVE_DIR", str(tmp_path))
    with open(tmp_path / "settings.json", "w") as fh:
        json.dump({"fast": True}, fh)
    assert SETTINGS.load()["speed"] == "fast"
    with open(tmp_path / "settings.json", "w") as fh:
        json.dump({"speed": "nonsense"}, fh)
    assert SETTINGS.load()["speed"] == "normal"
    ui = headless()
    ui.settings = dict(SETTINGS.DEFAULTS)
    seen = [ui.cycle_speed() for _ in range(3)]
    assert seen == ["fast", "slow", "normal"] and ui.fast is False


def test_the_menagerie_tabs_move_monsters_and_items(game):
    from deepbound.monster import generate as gen
    p = game.player
    p.party = [gen("pseudodragon", 5), gen("myconid_sprout", 5)]
    stored = gen("gargoyle", 5)
    p.vault = [stored]
    p.inv = {"healing_draught": 3}
    p.stash = {}
    #   Storage tab, pick it, "Bring into the party"; Items tab, store the draughts; leave
    keys = iter(["right", "\n", "1", "right", "\n", "\x1b"])
    ui = headless(keys.__next__)
    ui.game = game
    game.ui = game.controller = ui
    ui.menagerie()
    assert stored in p.party and not p.vault
    assert p.stash == {"healing_draught": 3} and not p.count("healing_draught")


def test_health_bars_slide_to_the_new_value(game):
    ui, b = battle_ui(game, [])
    foe = b.foe.mon
    ui.shown_hp[id(foe)] = foe.hp
    seen = []
    draw = ui.draw_battle
    ui.draw_battle = lambda bb: (seen.append(ui.shown(foe)), draw(bb))
    foe.hp = max(0, foe.hp - 10)
    ui.slide_hp(b)
    assert len(seen) >= 3 and seen == sorted(seen, reverse=True) and seen[-1] == foe.hp
    assert ui.shown(foe) == foe.hp


def test_known_foes_show_how_each_technique_fares(game):
    """Know your enemy: once you've beaten or bound one, the technique list marks x2 / 1/2 / 0 against it."""
    ui = headless()
    ui.game = game
    game.ui = game.controller = ui
    mage = generate("mage", 10)
    mage.techs = ["fire_bolt", "magic_missile"]
    game.player.party = [mage]
    game.start_run(5)
    foe = generate("mummy", 6)                          # weak to fire, immune to poison
    b = Battle(game, [foe], kind="wild")
    assert strip_markup(ui.matchup_tag(b, "fire_bolt")).strip() == ""      # not known yet
    game.player.dex("mummy")["defeated"] = 1
    assert game.player.knows("mummy")
    assert strip_markup(ui.matchup_tag(b, "fire_bolt")).strip() == "x2"
    assert strip_markup(ui.matchup_tag(b, "poison_spray")).strip() == "0"
    assert strip_markup(ui.matchup_tag(b, "magic_missile")).strip() == ""
    assert "vulnerable to fire" in ui.matchup(b, "fire_bolt")
