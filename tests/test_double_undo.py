"""Double battles: the second monster can go back and let you re-choose the first monster's move."""
from deepbound.battle import Battle
from deepbound.monster import generate


def test_back_re_chooses_the_first_monster(game):
    game.player.party = [generate("ogre", 10), generate("ogre", 10)]
    game.start_run(10)
    game.floor.mods = []
    b = Battle(game, [generate("goblin_warrior", 2), generate("goblin_warrior", 2)], kind="wild", double=True)
    asked, undo = [], []
    script = iter([("item", "healing_draught", 0), ("back",), ("tech", "slam"), ("tech", "slam")])

    def choose(battle):
        asked.append(battle._ai)
        undo.append(battle.undo_name)
        return next(script)
    game.controller.choose_action = choose
    game.player.add_item("healing_draught", 1)
    have = game.player.count("healing_draught")
    b.play_round()
    assert asked == [0, 1, 0, 1]
    assert undo[0] == "" and undo[1] == b.allies[0].name
    assert game.player.count("healing_draught") == have       # (the undone item was never used)
