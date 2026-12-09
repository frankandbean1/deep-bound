"""The forge: one-of-a-kind gear with a rarity, rolled properties and a name."""
from deepbound import forge as FG, items as IT, techniques as TQ
from deepbound.core import RNG, ABILS
from deepbound.game import Game
from deepbound.monster import generate


def plain(sid, level=8):
    m = generate(sid, level)
    m.traits, m.feats, m.people = [], [], ""
    m.apt = {a: 0 for a in ABILS}
    m.restore()
    return m


def test_rarity_sets_magic_and_properties():
    RNG.seed(3)
    for r in FG.RARITIES:
        i = FG.forge(kind="weapon", rarity=r, owner="Gorolf", depth=15)
        it = IT.get(i)
        assert it["rarity"] == r and it["plus"] == FG.PLUS[r] and len(it["magic"]) == FG.NPROPS[r]
        assert IT.name(i).startswith(("Gorolf's",)) or it["proper"]
        assert it["kind"] == "weapon" and IT.wearable(i) and it["dice"]
    lg = IT.get(FG.forge(kind="gear", rarity="Legendary", depth=20))
    assert lg["proper"] and lg["name"].startswith(lg["proper"]) and len(lg["magic"]) == 3
    assert IT.get(FG.forge(kind="gear", rarity="Common"))["rarity"] == "Uncommon"   # no plain magic trinkets


def test_taken_arms_carry_the_foes_name():
    i = FG.claim("halberd", "Jimmy")
    assert IT.name(i) == "Jimmy's Halberd" and IT.get(i)["rarity"] == "Common"
    j = FG.forge(base="longsword", rarity="Rare")
    assert FG.claim(j, "Brask") == j and IT.name(j).startswith("Brask' ") is False
    assert IT.name(j).startswith("Brask's ")
    assert IT.get("@ffffff")["name"] == "Tarnished Trinket"           # a lost piece never crashes


def test_worn_magic_changes_stats():
    RNG.seed(1)
    m = plain("guard")
    hp, crit = m.max_hp, m.crit_min
    i = FG.forge(base="spear", rarity="Rare")
    it = FG.FORGED[i]
    it.update(magic=["keen", "fortified"], crit=1, hp_pct=15)
    m.weapon = i
    assert m.crit_min == crit - 1 and m.max_hp > hp
    assert m.armed(TQ.get("weapon_attack")).bonus == 1


def test_guardians_and_deep_foes_carry_magic():
    RNG.seed(5)
    from deepbound import dungeon as DG
    g = DG.make_guardian("g_goblin_boss", 5)
    assert FG.is_forged(g.weapon) and IT.get(g.weapon)["rarity"] == "Uncommon"
    assert IT.name(g.weapon).startswith(g.name)
    magic = 0
    for _ in range(200):
        m = plain("knight", 14)
        FG.kit_out(m, 14)
        magic += FG.is_forged(m.weapon)
    assert 30 < magic < 120


def test_forged_gear_survives_saving(game):
    p = game.player
    keep = FG.forge(kind="gear", rarity="Very Rare", depth=12)
    p.add_item(keep)
    gone = FG.forge(kind="gear", rarity="Rare", depth=12)          # made but never kept
    m = plain("guard")
    m.weapon = FG.claim("spear", "Gorolf")
    p.party.append(m)
    d = game.save_dict()
    assert keep in d["forged"] and m.weapon in d["forged"] and gone not in d["forged"]
    name = IT.name(keep)
    del FG.FORGED[keep]
    g2 = Game(game.ui)
    g2.load_dict(d)
    assert IT.name(keep) == name and g2.player.count(keep) == 1
    assert IT.name(g2.player.party[-1].weapon) == "Gorolf's Spear"
    nxt = FG.forge(kind="gear", rarity="Rare")
    assert nxt not in d["forged"]                                  # new ids never collide with saved ones


def test_beaten_foes_drop_named_arms(battle_for):
    RNG.seed(2)
    foe = plain("guard", 3)
    foe.given = "Jimmy"
    b = battle_for([plain("ogre", 12)], foe)
    b.DROP_CHANCE = dict.fromkeys(b.DROP_CHANCE, 1.0)
    foe.hp = 0
    b.foe_fainted()
    names = [IT.name(i) for i in b.game.player.inv if FG.is_forged(i)]
    assert any(n.startswith("Jimmy's ") for n in names)


def test_great_treasures_almost_always_drop(battle_for):
    from deepbound.battle import Battle
    assert Battle.DROP_CHANCE["Very Rare"] >= 0.9 and Battle.DROP_CHANCE["Artifact"] == 1.0
    assert 0.2 <= Battle.DROP_CHANCE[None] <= 0.4                     # plain kit: uncommon, not rare
    RNG.seed(4)
    got = 0
    for _ in range(40):
        foe = plain("guard", 3)
        foe.weapon = FG.forge(kind="weapon", rarity="Legendary", depth=20)
        b = battle_for([plain("ogre", 12)], foe)
        foe.hp = 0
        b.foe_fainted()
        got += not foe.weapon
    assert got >= 34
