"""More creature features: signature abilities, traits, feats and field skills."""
from deepbound import abilities as AB, crafting as CR, species as SP
from deepbound.battle import Battle
from deepbound.core import RNG
from deepbound.monster import generate
from deepbound.traits import FEATS, FIELD_SKILLS, TRAITS


def battle(game, mine, foe):
    game.player.party = [mine]
    game.start_run(10)
    game.floor.mods = []
    return Battle(game, [foe], kind="wild")


def test_new_features_exist_and_are_used():
    for a in ("shapechanger", "swallow", "petrifying_gaze", "two_heads", "martial_advantage", "relentless",
              "grappler", "mind_shield", "true_sight", "unbound", "chameleon_skin", "soul_eater"):
        assert a in AB.REGISTRY
    assert SP.get("basilisk")["abilities"][0] == "petrifying_gaze"
    assert SP.get("ettin")["abilities"][0] == "two_heads"
    assert SP.get("doppelganger")["hidden"] == "shapechanger"
    assert {"iron_jawed", "stoneborn", "half_blind"} <= set(TRAITS)
    assert {"grappler", "steeled_mind", "mobile"} <= set(FEATS)
    assert {"lookout", "mender", "essence_hunter", "pack_mule", "omen_reader"} <= set(FIELD_SKILLS)
    assert SP.get("deep_rothe")["field"] == "pack_mule"


def test_shapechanger_sheds_conditions_once(game):
    me = generate("ogre", 10)
    me.ability = "shapechanger"
    b = battle(game, me, generate("goblin_warrior", 2))
    c = b.ally
    c.st["poisoned"] = dict(t=3)
    me.hp = me.max_hp // 3
    AB.of(me).wounded(b, c)
    assert "poisoned" not in c.st and c.temp_hp > 0 and "shapechanger" in c.used
    c.st["poisoned"] = dict(t=3)
    AB.of(me).wounded(b, c)
    assert "poisoned" in c.st


def test_relentless_and_feat_hooks(game):
    me = generate("ogre", 10)
    me.ability = "relentless"
    b = battle(game, me, generate("goblin_warrior", 2))
    me.hp = 0
    AB.of(me).survive(b, b.ally, 5, "slashing")
    assert me.hp == 1
    knight = generate("knight", 10)
    knight.feats = ["steeled_mind"]
    assert "charmed" in AB.of(knight).cond_immune


def test_essence_hunter_doubles_the_odds():
    imp = generate("imp", 4)
    RNG.seed(3)
    base = sum(bool(CR.drops(imp)) for _ in range(2000))
    RNG.seed(3)
    more = sum(bool(CR.drops(imp, mult=2.0)) for _ in range(2000))
    assert more > base * 1.5


def test_pack_mule_brings_half_the_purse_home(game):
    game.start_run(3)
    game.player.party = [generate("deep_rothe", 4)]                # (its field skill: Pack Mule)
    game.player.run_gold = 200
    gold = game.player.gold
    game.wipe()
    assert game.player.gold >= gold + 100
