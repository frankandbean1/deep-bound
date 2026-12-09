"""Build-crafting: essences and infusions, the tutor, technique growth, rites, boons and camp practice."""
from deepbound import crafting as CR, items as IT
from deepbound.battle import Battle
from deepbound.core import RNG
from deepbound.monster import Monster, generate


def test_essences_are_items_and_drop_by_type():
    assert IT.name("essence_fiend") == "Fiendish Ichor" and IT.get("essence_fiend")["kind"] == "essence"
    imp = generate("imp", 4)
    assert CR.essence_of(imp) == "fiend"
    assert CR.drops(imp, guardian=True) == [("essence_fiend", 2)]
    RNG.seed(1)
    got = sum(bool(CR.drops(imp)) for _ in range(400))
    assert 15 < got < 90                                      # (about one in ten)


def test_infusions_cost_essences_and_slots(game):
    p = game.player
    m = generate("ogre", 5)
    m.restore()
    p.party.append(m)
    p.gold = 1000
    ac = m.ac
    assert dict(CR.infusion_options(m, p))["iron_plating"] == "needs 4 Construct Cog"
    p.add_item("essence_construct", 12)
    assert CR.infuse(game, m, "iron_plating")
    assert m.ac == ac + 1 and p.count("essence_construct") == 8 and p.gold == 900
    assert dict(CR.infusion_options(m, p))["clockwork_precision"] == "no free slot"      # (one slot at level 5)
    m.level = 10
    assert dict(CR.infusion_options(m, p))["clockwork_precision"] is None
    assert Monster.from_dict(m.to_dict()).infusions == ["iron_plating"]
    CR.unweave(game, m, "iron_plating")
    assert m.ac == ac


def test_riders_and_resists_from_infusions():
    m = generate("ogre", 10)
    m.infusions = ["infernal_brand", "grave_chill"]
    assert "fire" in m.riders() and {"necrotic", "cold"} <= m.resists


def test_the_tutor_teaches_common_moves_a_little_late():
    m = generate("dire_wolf", 3)
    opts = CR.tutor_options(m)
    assert all(lv <= 2 for _, lv in opts)
    assert all(t not in m.techs for t, _ in opts)
    m.level = 12
    assert len(CR.tutor_options(m)) >= len(opts)


def test_techniques_grow_with_use():
    m = generate("ogre", 10)
    t = m.techs[0]
    base = m.max_uses(t)
    grew = [CR.used(m, t) for _ in range(CR.MASTERED)]
    assert grew.count("Practised") == 1 and grew.count("Mastered") == 1
    assert CR.tech_rank(m, t) == 2
    from deepbound import techniques as TQ
    assert m.max_uses(t) == (base + 1 if TQ.get(t).uses else 0)


def test_rites_remove_flaws_and_retrain_scores():
    m = generate("ogre", 12)
    m.traits = ["clumsy", "mighty"]
    assert CR.flaws(m) == ["clumsy"]
    assert all(t not in m.traits and t != "risen" for t in CR.three_traits(m))
    m.asi = {a: 0 for a in m.asi}
    m.asi["STR"] = 4
    assert CR.retrain_asi(m) == 2 and m.pending_asi >= 2 and sum(m.asi.values()) == 0


def test_boons_last_one_trip(game):
    p = game.player
    hit = p.perk("mon_hit")
    p.flags["boons"] = ["whetted"]
    assert p.perk("mon_hit") == hit + 1
    game.start_run(1)
    assert not CR.boons(p)
    b = CR.offer_boon(game, "Test")
    assert b in CR.boons(p)
    game.return_to_town()
    assert not CR.boons(p)


def test_camp_practice_skips_healing(game):
    p = game.player
    game.start_run(1)
    m = p.party[0]
    m.hp = 1
    game.ui.choose = lambda title, options, desc=None, cancel=True: 1 if title == "Make camp" else 0
    game.ui.choose_monster = lambda title, mons, cancel=True, compare=None: 0
    game.ui.choose_tech = lambda title, opts, m, prices=None: None
    game.REST_WANDERER = 0                                    # (nothing finds the camp)
    assert game.short_rest() is True
    assert m.hp == 1                                          # (practising, not healing)


def test_a_fireball_and_infusion_battle_runs(game):
    game.start_run(5)
    ogre = generate("ogre", 10)
    ogre.infusions = ["crackling_blows", "titans_frame"]
    game.player.party = [ogre]
    b = Battle(game, [generate("goblin_warrior", 3)], kind="wild")
    assert b.run() in ("win", "lose", "bound", "fled", "foe_fled")
