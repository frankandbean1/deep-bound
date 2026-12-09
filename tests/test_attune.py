"""Attunement: a monster attunes to one Very Rare or better piece; the others work as plain arms."""
from deepbound import forge as FG, items as IT, techniques as TQ
from deepbound.core import RNG, ABILS
from deepbound.monster import Monster, generate


def plain(sid, level=12):
    m = generate(sid, level)
    m.traits, m.feats, m.people = [], [], ""
    m.apt = {a: 0 for a in ABILS}
    m.restore()
    return m


def test_only_very_rare_and_up_need_attunement():
    RNG.seed(2)
    assert not IT.needs_attunement(FG.forge(base="longsword", rarity="Rare"))
    assert IT.needs_attunement(FG.forge(base="longsword", rarity="Very Rare"))
    assert IT.needs_attunement(FG.forge(kind="gear", rarity="Legendary"))
    assert not IT.needs_attunement("longsword") and not IT.needs_attunement("")
    assert "Needs attunement" in IT.get(FG.forge(base="plate", rarity="Very Rare"))["desc"]


def test_an_unattuned_piece_works_as_plain_arms():
    RNG.seed(3)
    m = plain("knight")
    m.weapon, m.armor = "longsword", "plate"
    ac, hit = m.ac, m.armed(TQ.get("weapon_attack")).bonus
    sword, plate = FG.forge(base="longsword", rarity="Legendary"), FG.forge(base="plate", rarity="Very Rare")
    m.weapon, m.armor, m.attuned = sword, plate, sword
    assert m.armed(TQ.get("weapon_attack")).bonus == hit + 3      # attuned: +3
    assert m.ac == ac                                             # not attuned: plain plate
    m.attuned = plate
    assert m.armed(TQ.get("weapon_attack")).bonus == hit and m.ac == ac + 2
    assert [i for _, i in m.unattuned()] == [sword]


def test_equipping_attunes_and_asks_before_switching(game):
    RNG.seed(4)
    m = game.player.party[0] = plain("knight")
    p = game.player
    sword, plate = FG.forge(base="longsword", rarity="Legendary"), FG.forge(base="plate", rarity="Very Rare")
    p.add_item(sword)
    p.add_item(plate)
    game.equip(m, sword)
    assert m.attuned == sword
    asked = []
    game.ui.confirm = lambda text: asked.append(text) or False   # keep the sword
    game.equip(m, plate)
    assert asked and m.attuned == sword and "plain plate" in game.ui.text()
    game.attune(m, plate, ask=False)                              # (the gear screen's Attune)
    assert m.attuned == plate
    game.unequip(m, "armor")                                      # the bond passes to the sword
    assert m.attuned == sword


def test_foes_and_new_members_attune_their_best_piece(game):
    RNG.seed(5)
    m = plain("knight")
    m.weapon = FG.forge(base="longsword", rarity="Very Rare")
    m.armor = FG.forge(base="plate", rarity="Legendary")
    game.player.add_monster(m)
    assert m.attuned == m.armor
    g = __import__("deepbound.dungeon", fromlist=["x"]).make_guardian("g_goblin_boss", 20)
    assert g.attuned == g.weapon and IT.get(g.weapon)["rarity"] == "Very Rare"


def test_old_saves_attune_their_best_piece():
    RNG.seed(6)
    m = plain("knight")
    m.weapon = FG.forge(base="longsword", rarity="Very Rare")
    d = m.to_dict()
    assert d["attuned"] == ""
    del d["attuned"]
    assert Monster.from_dict(d).attuned == m.weapon
