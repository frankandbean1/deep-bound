"""Short rests: twice a floor, monsters spend Hit Dice to heal; the dice come back in town."""
from deepbound import dungeon as DG
from deepbound.core import RNG
from deepbound.monster import Monster, generate


def camp(game, monkeypatch, wanderer=False):
    import deepbound.core as C
    monkeypatch.setattr(C, "chance", lambda p: wanderer)
    game.start_run(4)
    game.floor.entities = [e for e in game.floor.entities if e.kind not in ("monster", "boss")]
    m = generate("ogre", 8)
    game.player.party = [m]
    m.hp = m.max_hp // 3
    return m


def test_a_short_rest_spends_hit_dice_twice_a_floor(game, monkeypatch):
    m = camp(game, monkeypatch)
    hp, left = m.hp, m.hit_dice_left
    assert left == m.level and game.can_rest() is None
    assert game.short_rest()
    assert m.hp > hp and m.hit_dice_left < left
    m.hp = m.max_hp // 3
    assert game.can_rest() is None and game.short_rest()      # a second rest on the same floor
    m.hp = m.max_hp // 3
    assert game.can_rest() and not game.short_rest()           # but not a third
    m.hd_spent = 0                                             # (dice to spare for the next floor)
    game.go_to_floor(5)
    m.hp = 1
    game.floor.entities = [e for e in game.floor.entities if e.kind not in ("monster", "boss")]
    assert game.can_rest() is None                             # a new floor, a new rest
    m.restore()
    assert m.hit_dice_left == m.level                          # a long rest (in town) brings the dice back


def test_no_rest_with_monsters_in_sight(game, monkeypatch):
    m = camp(game, monkeypatch)
    game.floor.entities.append(DG.monster_entity(generate("wolf", 3), game.pos[0] + 1, game.pos[1]))
    assert "sight" in game.can_rest() and not game.short_rest() and m.hp < m.max_hp


def test_something_may_find_the_camp(game, monkeypatch):
    camp(game, monkeypatch, wanderer=True)
    fights = []
    game.encounter = lambda e: fights.append(e.mon.sid)
    assert game.short_rest() and len(fights) == 1


def test_hit_dice_are_saved():
    RNG.seed(1)
    m = generate("wolf", 6)
    m.hp = 1
    m.spend_hit_die()
    assert Monster.from_dict(m.to_dict()).hd_spent == 1


def test_even_a_low_level_monster_has_two_hit_dice():
    assert generate("rat", 1).hit_dice == 2 and generate("ogre", 9).hit_dice == 9
