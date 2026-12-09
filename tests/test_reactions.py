"""Reactions: once a round, Shield (+5 AC) or a parry or deflection (+3 AC) can turn a hit into a miss."""
from deepbound import techniques as TQ
from deepbound.battle import Battle
from deepbound.monster import generate


def fight(game, defender):
    game.start_run(5)
    game.player.party = [generate("ogre", 10)]
    return Battle(game, [defender], kind="wild")


def test_shield_turns_a_near_miss_once_a_round(game):
    mage = generate("mage", 10)
    mage.techs = ["magic_missile", "shield"]
    mage.restore_uses()
    b = fight(game, mage)
    uses = mage.uses["shield"]
    assert b.react(b.foe, TQ.get("slam"), b.foe.ac() + 2, b.foe.ac()) == 5
    assert mage.uses["shield"] == uses - 1
    assert b.react(b.foe, TQ.get("slam"), b.foe.ac() + 2, b.foe.ac()) == 0      # one reaction a round
    b.reactions_reset()
    assert b.react(b.foe, TQ.get("slam"), b.foe.ac() + 9, b.foe.ac()) == 0      # too solid a hit to stop


def test_a_knight_parries_melee_but_not_spells(game):
    knight = generate("knight", 10)
    knight.techs = ["weapon_attack"]
    b = fight(game, knight)
    assert "parry" in knight.sp["reactions"]
    assert b.react(b.foe, TQ.get("fire_bolt"), b.foe.ac() + 1, b.foe.ac()) == 0
    assert b.react(b.foe, TQ.get("slam"), b.foe.ac() + 1, b.foe.ac()) == 3


def test_reactions_come_from_the_monster_manual():
    from deepbound import species as SP
    assert "parry" in SP.get("gladiator")["reactions"] and "deflect" in SP.get("githzerai_monk")["reactions"]
    assert not SP.get("wolf")["reactions"]
