"""The binder's skill checks: Persuasion, Intimidation, Stealth and Insight."""
from deepbound import dungeon as DG, events as EV, hiring as HR, skills as SK
from deepbound.core import RNG
from deepbound.monster import generate


def rig(monkeypatch, ok):
    """Every check passes (or fails)."""
    monkeypatch.setattr(SK, "check", lambda game, skill, dc: (ok, "[rigged]"))


def test_skill_bonus_is_proficiency_plus_the_best_helper(game):
    p = game.player
    p.path, p.background = "delver", "trapper"                # both give Stealth: expertise
    game.player.party = [generate("wolf", 5)]
    m = p.party[0]
    assert SK.proficient(p, "stealth") == 2 and SK.proficient(p, "persuasion") == 0
    assert SK.bonus(game, "stealth") == 2 * SK.proficiency(p) + m.mod("DEX")
    assert SK.bonus(game, "insight") == m.mod("WIS")
    ok, note = SK.check(game, "insight", 1)
    assert ok and "Insight" in note and "vs DC 1" in note


def band_entity(game, depth=8):
    RNG.seed(5)
    lead, band, name = DG.roll_band(depth)
    e = DG.monster_entity(lead, game.pos[0] + 1, game.pos[1])
    e.data.update(band=band, band_name=name)
    game.floor.entities.append(e)
    return e


def test_a_war_band_can_be_talked_down_or_scared_off(game, monkeypatch):
    game.start_run(8)
    rig(monkeypatch, True)
    e = band_entity(game)
    game.ui.choose = lambda *a, **k: 1                         # talk them down
    game.encounter(e)
    assert e not in game.floor.entities
    e = band_entity(game)
    gold = game.player.run_gold
    game.ui.choose = lambda *a, **k: 2                         # threaten them
    game.encounter(e)
    assert e not in game.floor.entities and game.player.run_gold > gold


def test_creeping_up_gives_the_first_strike(game, monkeypatch):
    game.start_run(8)
    rig(monkeypatch, True)
    e = band_entity(game)
    seen = []
    game.fight = lambda b, ent=None: seen.append(b.first_strike) or "win"
    game.ui.choose = lambda *a, **k: 3
    game.encounter(e)
    assert seen == [True]
    rig(monkeypatch, False)
    e2 = band_entity(game)
    game.ui.choose = lambda *a, **k: 2                         # a failed threat: they strike first
    game.encounter(e2)
    assert seen[-1] == "foe"
    game.encounter(e2)                                         # one try at words per band
    assert seen[-1] is False


def test_haggling_with_brask(game, monkeypatch):
    game.player.deepest = 6
    offers = HR.board(game)
    full = HR.fee_for(offers[0])
    rig(monkeypatch, True)
    HR.haggle(game, 0)
    assert HR.fee_for(HR.board(game)[0]) == int(full * 0.75)
    assert HR.wage_for(HR.board(game)[0]) == HR.wage_for(offers[0])     # (the wage isn't haggled)


def test_an_impostor_prisoner_is_seen_through_or_strikes_first(game, monkeypatch):
    game.start_run(10)
    imp = generate("doppelganger", 8)
    seen = []
    game.fight = lambda b, ent=None: seen.append((b.foe_list[0], b.first_strike)) or "win"
    rig(monkeypatch, True)
    EV.unmask(game, imp, generate("guard", 5))
    rig(monkeypatch, False)
    EV.unmask(game, imp, generate("guard", 5))
    assert seen == [(imp, False), (imp, "foe")]


def test_impostors_turn_up_among_prisoners_and_survive_saving(game):
    RNG.seed(1)
    found = [e for e in (DG.make_prisoners(12, 1, 1) for _ in range(60)) if e and e.data.get("impostor")]
    assert found
    e2 = DG.Entity.from_dict(found[0].to_dict())
    assert e2.data["impostor"].sid == found[0].data["impostor"].sid
