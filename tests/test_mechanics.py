"""Focused checks of battle rules, abilities and binding."""
from deepbound.monster import generate
from deepbound import techniques as TQ
from deepbound.core import RNG


def test_bind_odds_match_simulation(battle_for, game):
    RNG.seed(7)
    for foe_sid, hp_frac, vessel in [("wolf", 0.6, "clay_vessel"), ("lich", 0.1, "astral_vessel")]:
        foe = generate(foe_sid, 12)
        foe.hp = max(1, int(foe.max_hp * hp_frac))
        b = battle_for([generate("pseudodragon", 12)], foe)
        game.player.add_item(vessel, 3000)
        odds, lr = b.bind_odds(vessel), b.foe.legres
        hits = 0
        for _ in range(2000):
            b.result, b.foe.legres = None, lr
            b.attempt_bind(vessel)
            hits += b.result == "bound"
        assert abs(hits / 2000 - odds) < 0.04, (foe_sid, odds, hits / 2000)


def test_sovereign_blocks_binding_above_half(battle_for, game):
    foe = generate("balor", 12)
    foe.ability = "sovereign"
    b = battle_for([generate("giant_frog", 12)], foe)
    n = game.player.count("clay_vessel")
    b.attempt_bind("clay_vessel")
    assert game.player.count("clay_vessel") == n and b.result is None
    assert b.bind_odds("clay_vessel") == 0.0


def test_salvager_returns_failed_vessel(battle_for, game):
    RNG.seed(1)
    snail = generate("giant_frog", 12)
    snail.ability = "salvager"
    b = battle_for([snail], generate("lich", 12))
    n = game.player.count("clay_vessel")
    b.attempt_bind("clay_vessel")
    if b.result != "bound":
        assert game.player.count("clay_vessel") == n


def test_spell_mirror_reflects_first_ranged_spell(battle_for, game):
    glass = generate("mage_apprentice", 10)
    glass.ability = "spell_mirror"
    b = battle_for([generate("pseudodragon", 10)], glass)
    b.use_tech(b.ally, b.foe, TQ.get("fire_bolt"))
    assert "flings the Fire Bolt back" in game.ui.text()
    assert b.foe.mirror_used


def test_martyr_gifts_its_replacement(battle_for, game):
    RNG.seed(3)
    for _ in range(30):
        game.ui.lines.clear()
        pop = generate("knight", 10)
        pop.ability, pop.hp = "martyr", 1
        b = battle_for([pop, generate("myconid_sprout", 10)], generate("shadow_dragon", 12))
        b.run()
        if "faints" in game.ui.text() and pop.name in game.ui.text():
            break
    assert "martyr's gift" in game.ui.text()


def test_adaptive_hide_resists_repeat_damage_type(battle_for):
    ooze = generate("wererat", 10)
    ooze.ability = "adaptive"
    b = battle_for([generate("pseudodragon", 10)], ooze)
    first = b.deal_damage(None, b.foe, 10, "fire")
    second = b.deal_damage(None, b.foe, 10, "fire")
    assert first == 10 and second == 5


def test_frenzy_escalates_late_damage(battle_for):
    b = battle_for([generate("pseudodragon", 10)], generate("animated_armor", 10))
    b.round = 1
    early = b.deal_damage(None, b.foe, 10, "force")
    b.foe.mon.hp = b.foe.mon.max_hp
    b.round = b.FRENZY_ROUND + 3
    late = b.deal_damage(None, b.foe, 10, "force")
    assert early == 10 and late == 16


def test_guardian_trimmed_to_four_techniques_when_bound(game):
    from deepbound.dungeon import make_guardian
    boss = make_guardian("g_drow_priestess", 20)
    assert len(boss.techs) > 4
    game.on_bind(boss)
    assert len(boss.techs) <= 4 and not boss.elite
