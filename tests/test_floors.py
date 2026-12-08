"""Floor layouts, hazards and floor conditions."""
import pytest
from deepbound import dungeon as DG, layouts as LO
from deepbound.core import RNG
from deepbound.game import Game


def make_floor(game, depth, layout=None, mods=None, hazard=None, monkeypatch=None):
    if layout:
        monkeypatch.setattr(LO, "choose_layout", lambda d, boss=False: layout)
    if mods is not None:
        monkeypatch.setattr(LO, "roll_conditions", lambda d, boss=False: list(mods))
    if hazard is not None:
        monkeypatch.setattr(DG, "chance", (lambda p: True) if hazard else DG.chance)
    game.start_run(1)
    game.go_to_floor(depth)
    return game.floor


@pytest.mark.parametrize("layout", sorted(LO.LAYOUTS))
def test_layouts_are_sound(game, monkeypatch, layout):
    monkeypatch.setattr(LO, "choose_layout", lambda d, boss=False: layout)
    for seed in range(12):
        RNG.seed(seed)
        game.start_run(1)
        game.go_to_floor(2 + seed * 2)
        f = game.floor
        assert f.layout == layout
        assert f.walkable(*f.start) and f.walkable(*f.stairs) and f.start != f.stairs
        reach = LO.reachable(f, f.start)
        assert tuple(f.stairs) in reach
        open_tiles = {(x, y) for y in range(DG.H) for x in range(DG.W) if f.walkable(x, y)}
        assert open_tiles == reach, "an open pocket can't be reached"
        for r in f.rooms:
            assert LO.anchor(f, r) in reach
        for e in f.entities:
            assert f.walkable(e.x, e.y), (e.kind, e.x, e.y)
        assert all(len(row) == DG.W for row in f.tiles) and len(f.tiles) == DG.H


def test_hazards_appear_and_never_cut_the_floor(game):
    found = 0
    for seed in range(40):
        RNG.seed(seed)
        game.start_run(1)
        game.go_to_floor(3 + seed % 20)
        f = game.floor
        if any(LO.HAZARD in row for row in f.tiles):
            found += 1
            assert tuple(f.stairs) in LO.reachable(f, f.start)
    assert found >= 5


def test_guardian_floors_have_no_conditions_or_hazards(game):
    for seed in range(10):
        RNG.seed(seed)
        game.start_run(1)
        for depth in (5, 10, 15, 20, 25):
            game.go_to_floor(depth)
            assert game.floor.mods == [] and game.floor.layout in ("halls", "pillared")
            assert not any(LO.HAZARD in row for row in game.floor.tiles)


def count(f, kind):
    return sum(1 for e in f.entities if e.kind == kind)


def test_conditions_change_the_floor(game, monkeypatch):
    RNG.seed(3)
    plain = [make_floor(game, 8, "halls", [], monkeypatch=monkeypatch) for _ in range(10)]
    RNG.seed(3)
    teeming = [make_floor(game, 8, "halls", ["teeming"], monkeypatch=monkeypatch) for _ in range(10)]
    RNG.seed(3)
    hoard = [make_floor(game, 8, "halls", ["hoard"], monkeypatch=monkeypatch) for _ in range(10)]
    RNG.seed(3)
    sanctuary = [make_floor(game, 8, "halls", ["sanctuary"], monkeypatch=monkeypatch) for _ in range(10)]
    RNG.seed(3)
    migration = [make_floor(game, 8, "halls", ["migration"], monkeypatch=monkeypatch) for _ in range(10)]

    def avg(floors, fn):
        return sum(fn(f) for f in floors) / len(floors)
    assert avg(teeming, lambda f: count(f, "monster")) > avg(plain, lambda f: count(f, "monster")) * 1.3
    assert avg(hoard, lambda f: count(f, "chest")) > avg(plain, lambda f: count(f, "chest")) + 1.5
    assert all(count(f, "fountain") and count(f, "shrine") for f in sanctuary)

    def lv(f):
        mons = [e.mon.level for e in f.entities if e.kind == "monster"]
        return sum(mons) / len(mons)
    assert avg(migration, lv) > avg(plain, lv) + 1.5


def test_condition_effects_in_play(game, monkeypatch):
    from deepbound.battle import Battle
    from deepbound.monster import generate
    f = make_floor(game, 8, "halls", [], monkeypatch=monkeypatch)
    base_light, base_gleam = game.light_radius(), game.gleam_odds()
    f.mods = ["lightless", "gleaming_vein", "blood_moon"]
    assert game.light_radius() == base_light - 2
    assert game.gleam_odds() == base_gleam // 3
    game.player.party = [generate("emberkit", 8)]
    assert Battle(game, [generate("ratling", 8)]).FRENZY_ROUND == 6
    f.mods = []
    assert Battle(game, [generate("ratling", 8)]).FRENZY_ROUND == 10


def test_floor_survives_save_and_old_saves_load(game, monkeypatch):
    f = make_floor(game, 9, "caverns", ["restless"], hazard=True, monkeypatch=monkeypatch)
    game.save()
    g2 = Game(game.ui)
    g2.load()
    assert g2.floor.layout == "caverns" and g2.floor.mods == ["restless"]
    assert g2.floor.tiles == f.tiles
    d = f.to_dict()
    del d["layout"], d["mods"]                      # a save from before floor variety
    d["tiles"][f.start[1]] = d["tiles"][f.start[1]][:f.start[0]] + "~" + d["tiles"][f.start[1]][f.start[0] + 1:]
    from deepbound import saves
    old = DG.Floor.from_dict(saves.migrate(dict(version=1, floor=d))["floor"])
    assert old.layout == "halls" and old.mods == [] and old.walkable(*f.start)
