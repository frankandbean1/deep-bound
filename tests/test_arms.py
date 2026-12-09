"""Arms: weapons, shields and armour for creatures with hands."""
import pytest

from deepbound import species as SP, items as IT, techniques as TQ
from deepbound.core import ABILS, RNG
from deepbound.monster import generate, Monster


@pytest.fixture
def kinds():
    """A guard-like role (full kit, comes with a spear, chain shirt and shield) and a plain beast."""
    base = dict(SP.load("species.toml")["wolf"])
    base.pop("evo", None)
    SP._add("t_guard", dict(base, cr="1/8", kit="full", arms=["spear", "chain_shirt", "shield"],
                            learnset="1:weapon_attack", scores=[13, 12, 12, 10, 11, 10], ac=11))
    SP._add("t_beast", dict(base, cr="1/4"))
    yield
    for sid in ("t_guard", "t_beast"):
        SP.SPECIES.pop(sid)
        SP.ORDER.remove(sid)


def plain(sid, level=5):
    m = generate(sid, level)
    m.apt = {a: 0 for a in ABILS}
    m.asi = {a: 0 for a in ABILS}
    m.traits, m.feats, m.people = [], [], ""
    m.ability = m.sp["abilities"][0]
    m.restore()
    return m


def test_arms_data_is_sound():
    assert {"longsword", "plate", "shield", "arcane_wand"} <= set(IT.ARMS)
    for iid in IT.ARMS:
        d = IT.get(iid)
        assert d["use"] == "field" and IT.wearable(iid), iid
        assert IT.get(iid + "+3")["plus"] == 3
    assert IT.reinforced_id("longsword") is None            # magic arms are found, not reinforced
    with pytest.raises(KeyError):
        IT.get("longsword+4")


def test_comes_armed_and_armour_sets_ac(kinds):
    g = plain("t_guard")
    assert (g.weapon, g.armor, g.offhand) == ("spear", "chain_shirt", "shield")
    assert g.ac == 13 + min(2, g.mod("DEX")) + 2
    g.offhand = ""
    assert g.ac == 13 + min(2, g.mod("DEX"))
    g.armor = "plate"
    assert g.ac == 18 and g.slowed_by_armor
    init = g.init_bonus
    g.asi["STR"] = 4                                        # strong enough for plate
    assert not g.slowed_by_armor and g.init_bonus == init + 2
    g.armor = "plate+2"
    assert g.ac == 20


def test_weapon_techniques_use_the_weapon(kinds):
    g = plain("t_guard")
    t = g.armed(TQ.get("weapon_attack"))
    assert (t.dice, t.dtype, t.mastery, t.melee, t.bonus) == ("1d6", "piercing", "sap", True, 0)
    g.weapon = "longbow+1"
    t = g.armed(TQ.get("weapon_attack"))
    assert (t.dice, t.stat, t.melee, t.bonus) == ("1d8", "DEX", False, 1)
    g.weapon = "rapier"
    g.asi["DEX"] = 8
    assert g.armed(TQ.get("weapon_attack")).stat == "DEX"   # finesse: the better of STR and DEX
    g.weapon = ""
    assert g.armed(TQ.get("weapon_attack")).dice == "1d4"  # bare-handed
    assert g.armed(TQ.get("bite")) is TQ.get("bite")       # other techniques are untouched


def test_focus_sharpens_spells(kinds, battle_for):
    g = plain("t_guard")
    b = battle_for([g], plain("t_beast"))
    t = TQ.get("fire_bolt") if "fire_bolt" in TQ.TECHS else next(x for x in TQ.TECHS.values() if x.stat == "INT")
    dc = b.dc_for(g, t)
    g.weapon = "arcane_wand+2"
    assert g.focus == 3 and b.dc_for(g, t) == dc + 3


def test_who_can_wear_what(kinds, game):
    p = game.player
    beast, guard = plain("t_beast"), plain("t_guard")
    p.party = [guard, beast]
    p.add_item("longsword")
    assert not beast.can_wear("longsword") and beast.can_wear("iron_collar")
    assert not game.equip(beast, "longsword") and p.count("longsword") == 1
    assert game.equip(guard, "greatsword") is False         # not in the pack
    p.add_item("greatsword")
    assert game.equip(guard, "greatsword")
    assert guard.offhand == "" and p.count("shield") == 1 and p.count("spear") == 1   # both hands now
    assert not game.equip(guard, "shield")                  # not with a two-handed weapon
    game.unequip_all(guard)
    assert guard.worn() == [] and p.count("greatsword") == 1 and p.count("chain_shirt") == 1


def test_masteries_in_battle(kinds, battle_for):
    RNG.seed(4)
    g, foe = plain("t_guard", 10), plain("t_beast", 1)
    foe.hp = 999
    b = battle_for([g], foe)
    t = g.armed(TQ.get("weapon_attack"))
    for _ in range(30):
        b.do_attack(b.ally, b.foe, t)
        if b.foe.has("distracted"):
            break
    assert b.foe.has("distracted")                          # Sap
    g.weapon = "greatsword"
    g.asi["STR"] = 6
    t = g.armed(TQ.get("weapon_attack"))
    b.foe.mon.hp = 999
    hp = b.foe.mon.hp
    for _ in range(40):
        b.foe.st["dodging"] = dict(t=99)                    # force misses some of the time
        b.do_attack(b.ally, b.foe, t)
    assert "Graze" in "\n".join(b.log) and b.foe.mon.hp < hp


def test_beaten_foes_drop_their_arms(kinds, battle_for):
    RNG.seed(1)
    g = plain("t_guard", 8)
    foe = plain("t_guard", 3)
    b = battle_for([plain("t_beast", 10)], foe)
    b.DROP_CHANCE = dict.fromkeys(b.DROP_CHANCE, 1.0)
    from deepbound import forge as FG
    n = len([i for i in b.game.player.inv if FG.is_forged(i)])
    worn = len(foe.worn())
    foe.hp = 0
    b.foe_fainted()
    got = [i for i in b.game.player.inv if FG.is_forged(i)]
    assert len(got) == n + worn                             # each piece rolls; named for its owner
    assert foe.worn() == []
    assert g.worn()


def test_arms_survive_saving(kinds):
    g = plain("t_guard")
    g.weapon = "longsword+1"
    again = Monster.from_dict(g.to_dict())
    assert again.worn() == g.worn()
