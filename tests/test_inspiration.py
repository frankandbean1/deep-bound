"""Heroic Inspiration: acting true to its personality earns a monster one reroll."""
from deepbound.battle import Battle
from deepbound.monster import generate


def test_acting_in_character_inspires_once(game):
    m = game.player.party[0]
    game.inspire(m)
    assert m.inspired and "inspired" in game.ui.text()
    n = len(game.ui.lines)
    game.inspire(m)                                     # (one at a time)
    assert len(game.ui.lines) == n


def test_a_failed_save_is_rerolled_once(game, monkeypatch):
    game.start_run(5)
    ogre = generate("ogre", 10)
    game.player.party = [ogre]
    b = Battle(game, [generate("goblin_warrior", 3)], kind="wild")
    ogre.inspired = True
    rolls = iter([(2, [2]), (19, [19]), (2, [2]), (2, [2])])
    monkeypatch.setattr(type(b), "roll_d20", lambda self, m, adv: next(rolls))
    assert b.saving_throw(b.ally, "DEX", 15) is True          # 2 fails, inspired 19 passes
    assert not ogre.inspired
    assert b.saving_throw(b.ally, "DEX", 15) is False         # spent: no second reroll
    assert "inspiration" in game.ui.text()


def test_foes_never_use_it(game):
    game.start_run(5)
    game.player.party = [generate("ogre", 10)]
    foe = generate("goblin_warrior", 3)
    foe.inspired = True
    b = Battle(game, [foe], kind="wild")
    assert not b.spend_inspiration(b.foe) and foe.inspired


def test_saved_with_the_monster():
    from deepbound.monster import Monster
    m = generate("ogre", 3)
    m.inspired = True
    assert Monster.from_dict(m.to_dict()).inspired
