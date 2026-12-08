"""Shortcuts that cut repetition: beaten guardians attune their waystone, and floors you've been past
show the way down."""
from deepbound import travel as TR


def test_beating_a_guardian_attunes_its_waystone(game):
    p = game.player
    game.start_run(5)
    assert 5 not in p.waystones
    boss = next(e for e in game.floor.entities if e.kind == "boss")
    game.boss_down(boss.mon, bound=False)
    assert p.waystones == [5]
    assert "start runs from floor 6" in game.ui.text()


def test_the_last_guardian_attunes_nothing(game):
    p = game.player
    game.start_run(25)
    game.ui.victory = lambda *a: None
    boss = next(e for e in game.floor.entities if e.kind == "boss")
    game.boss_down(boss.mon, bound=False)
    assert p.waystones == []


def test_a_floor_you_have_been_past_shows_the_stairs(game):
    p = game.player
    game.start_run(3)
    assert "way down is marked" not in game.ui.text()
    p.deepest = 6
    game.go_to_floor(4)
    sx, sy = game.floor.stairs
    assert game.floor.explored[sy][sx]
    path = TR.stairs_path(game)                  # > walks the whole way
    assert path and path[-1] == (sx, sy)
    assert "way down is marked" in game.ui.text()
