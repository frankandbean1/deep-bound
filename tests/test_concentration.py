"""Concentration: a held spell ends when its caster fails a CON save, falls, or casts another."""
from deepbound import techniques as TQ
from deepbound.battle import Battle
from deepbound.monster import generate


def setup(game):
    game.start_run(5)
    caster = generate("mage", 10)
    game.player.party = [caster]
    foe = generate("ogre", 10)
    b = Battle(game, [foe], kind="wild")
    return b, b.ally, b.foe


def cast_hold(b, user, target):
    before = b.conc_snapshot(TQ.get("hold"))
    b.apply_cond(target, "paralyzed", 2, 15, "WIS")
    b.conc_start(user, TQ.get("hold"), before)


def test_a_held_foe_is_released_when_the_caster_loses_focus(game, monkeypatch):
    b, me, foe = setup(game)
    cast_hold(b, me, foe)
    assert foe.has("paralyzed") and me.mon.uid in b.conc
    monkeypatch.setattr(b, "saving_throw", lambda *a, **k: True)
    b.deal_damage(foe, me, 6, "bludgeoning")
    assert foe.has("paralyzed")                              # it kept its focus
    monkeypatch.setattr(b, "saving_throw", lambda *a, **k: False)
    b.deal_damage(foe, me, 6, "bludgeoning")
    assert not foe.has("paralyzed") and me.mon.uid not in b.conc
    assert any("loses concentration" in l for l in b.log)


def test_one_spell_at_a_time(game):
    b, me, foe = setup(game)
    cast_hold(b, me, foe)
    before = b.conc_snapshot(TQ.get("slow_spell"))
    b.apply_cond(foe, "slowed", 2, 15, "WIS")
    b.conc_start(me, TQ.get("slow_spell"), before)
    assert foe.has("slowed") and not foe.has("paralyzed")    # the new spell ended the old one


def test_a_caster_that_leaves_drops_its_spell(game):
    b, me, foe = setup(game)
    cast_hold(b, me, foe)
    me.mon.hp = 0
    b.conc_tidy()
    assert not foe.has("paralyzed") and not b.conc


def test_the_spells_that_need_concentration():
    for tid in ("hold", "hypnotic_pattern", "bless", "haste", "blur", "web", "voodoo_link"):
        assert "concentration" in TQ.get(tid).flags, tid
    assert "concentration" not in TQ.get("fireball").flags
