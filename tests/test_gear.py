"""Monster gear: stats, special effects, equipping and saving."""
from collections import deque
from deepbound import items as IT, abilities as AB
from deepbound.core import RNG
from deepbound.game import Game
from deepbound.monster import generate

STAT_FIELDS = ("mods", "ac", "hit", "dmg", "init", "saves", "hp_pct", "xp", "crit", "resist", "vuln",
               "cond_immune", "flags", "rider")


def plain(sid="shellback", level=10):
    m = generate(sid, level)
    m.traits, m.ability = [], m.sp["abilities"][0]
    m.restore()
    return m


def test_every_gear_does_something():
    for iid in IT.GEAR:
        d = IT.get(iid)
        assert iid in AB.GEAR or any(k in d for k in STAT_FIELDS), iid
        assert d["use"] == "field" and d["desc"].startswith("Gear: "), iid
    assert set(AB.GEAR) <= set(IT.GEAR)


def test_stat_gear_changes_stats():
    m = plain()
    base = dict(ac=m.ac, hp=m.max_hp, str=m.score("STR"), init=m.init_bonus, crit=m.crit_min)
    m.gear = "iron_collar"
    assert m.ac == base["ac"] + 1
    m.gear = "vital_band"
    assert m.max_hp > base["hp"]
    m.gear = "ogre_iron_bracers"
    assert m.score("STR") == base["str"] + 2
    m.gear = "harefoot_anklet"
    assert m.init_bonus == base["init"] + 4
    m.gear = "keen_lens"
    assert m.crit_min == base["crit"] - 1
    m.gear = "salamander_scale"
    assert "fire" in m.resists
    m.gear = "clarity_charm"
    assert {"charmed", "frightened"} <= m.cond_immunes
    m.gear = "scholars_bell"
    assert abs(m.xp_mult - 1.3) < 1e-9
    m.gear = "luckstone"
    assert m.has("lucky")
    m.gear = "emberbrand"
    assert m.riders() == ["fire"]
    for t in m.techs:
        m.gear = ""
        n = m.max_uses(t)
        m.gear = "focus_crystal"
        assert m.max_uses(t) == (n + 1 if n else 0)


def test_equip_swaps_and_survives_save(game):
    p = game.player
    m = p.party[0]
    p.add_item("iron_collar")
    p.add_item("luckstone")
    assert game.equip(m, "iron_collar") and m.gear == "iron_collar" and not p.count("iron_collar")
    assert game.equip(m, "luckstone") and p.count("iron_collar") == 1
    assert not game.equip(m, "mending_ring")             # not in the pack
    game.save()
    g2 = Game(game.ui)
    g2.load()
    assert g2.player.party[0].gear == "luckstone"
    assert g2.unequip(g2.player.party[0]) and g2.player.count("luckstone") == 1


def test_periapt_survives_one_knockout(battle_for):
    m = plain()
    m.gear = "periapt_of_closure"
    b = battle_for([plain("ratling")], m)
    b.deal_damage(None, b.foe, 9999, "force")
    assert b.foe.mon.hp == 1 and b.foe.alive
    b.deal_damage(None, b.foe, 9999, "force")
    assert b.foe.mon.hp == 0


def test_periapt_after_relentless_ability(battle_for):
    m = plain("bonewyrm")
    m.ability, m.gear = "reassemble", "periapt_of_closure"
    b = battle_for([plain("ratling")], m)
    b.deal_damage(None, b.foe, 9999, "force")
    assert not b.foe.periapt_used                        # the ability saved it first
    b.deal_damage(None, b.foe, 9999, "force")
    assert b.foe.periapt_used and b.foe.mon.hp == 1


def test_displacer_cloak(battle_for):
    from deepbound import techniques as TQ
    m = plain()
    m.gear = "displacer_cloak"
    b = battle_for([plain("ratling")], m)
    bite = TQ.get("bite")
    assert b.attack_adv(b.ally, b.foe, bite) == -1
    b.deal_damage(None, b.foe, 1, "force")
    assert b.attack_adv(b.ally, b.foe, bite) == 0
    b.start_of_turn(b.foe)
    assert b.attack_adv(b.ally, b.foe, bite) == -1
    seer = plain("ratling")
    seer.ability = "echolocation"
    b2 = battle_for([seer], m)
    assert b2.attack_adv(b2.ally, b2.foe, bite) == 0


def test_mending_ring_and_berserker_torc(battle_for):
    RNG.seed(5)
    m = plain()
    m.gear = "mending_ring"
    m.hp = 1
    b = battle_for([plain("ratling")], m)
    b.start_of_turn(b.foe)
    assert m.hp > 1
    t = plain()
    t.gear = "berserker_torc"
    hook = AB.of(t)
    b = battle_for([t], plain("ratling"))
    assert hook.extra_damage(b, b.ally, b.foe, 2, False, "slashing") == []
    t.hp = 1
    assert len(hook.extra_damage(b, b.ally, b.foe, 2, False, "slashing")) == 1


def test_guardian_drops_gear(game):
    game.start_run(5)
    game.go_to_floor(5)
    before = sum(game.player.count(i) for i in IT.GEAR)
    game.boss_down(None, bound=False)
    assert sum(game.player.count(i) for i in IT.GEAR) == before + 1


def test_every_townsperson_is_reachable(game):
    t = game.town
    seen, q = {t.spawn}, deque([t.spawn])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in seen and t.walkable(*n) and t.npc_at(*n) is None:
                seen.add(n)
                q.append(n)
    for npc in t.npcs:
        assert any((npc.x + dx, npc.y + dy) in seen for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))), npc.name


# ---------------------------------------------------------------- reinforced gear
def test_reinforced_gear_is_its_own_item():
    import pytest
    one, two = IT.get("iron_collar+1"), IT.get("iron_collar+2")
    assert one["ac"] == 2 and two["ac"] == 3 and two["name"] == "Iron Collar +2"
    assert IT.base("iron_collar+2") == "iron_collar" and IT.split("iron_collar+2") == ("iron_collar", 2)
    assert IT.reinforced_id("iron_collar") == "iron_collar+1" and IT.reinforced_id("iron_collar+2") is None
    assert IT.get("scholars_bell+1")["xp"] == 1.4
    assert IT.get("salamander_scale+1")["saves"] == 1 and IT.get("salamander_scale+1")["resist"] == ["fire"]
    for bad in ("iron_collar+3", "healing_draught+1", "nonsense+1"):
        with pytest.raises(KeyError):
            IT.get(bad)


def test_reinforced_gear_works_on_a_monster(game):
    m = plain()
    ac0 = m.ac
    game.player.add_item("iron_collar+2")
    assert game.equip(m, "iron_collar+2") and m.ac == ac0 + 3
    game.player.party = [m]
    game.save()
    from deepbound.game import Game
    g2 = Game(game.ui)
    g2.load()
    assert g2.player.party[0].gear == "iron_collar+2" and g2.player.party[0].ac == ac0 + 3


def test_special_gear_keeps_its_effect_when_reinforced():
    special = sorted(AB.GEAR)[0]
    m = plain()
    m.gear = special
    plain_hook = AB.of(m)
    m.gear = special + "+1"
    assert AB.of(m) is not AB.of(plain())
    assert type(AB.of(m)) is type(plain_hook)


def test_garrick_reinforces(game):
    from deepbound import town as TOWN
    p = game.player
    m = plain()
    p.party = [m]
    m.gear = "whetstone_charm"
    p.gold, p.run_gold, p.waystones = 1000, 0, []
    assert "waystone" in TOWN.reinforce(game, m, "whetstone_charm")     # +1 needs the floor 5 waystone
    p.waystones = [5]
    assert TOWN.reinforce(game, m, "whetstone_charm") is None
    assert m.gear == "whetstone_charm+1" and p.gold == 1000 - IT.get("whetstone_charm")["price"]
    assert "waystone" in TOWN.reinforce(game, m, "whetstone_charm+1")   # +2 needs floor 15
    p.waystones = [5, 15]
    p.add_item("iron_collar")
    assert TOWN.reinforce(game, None, "iron_collar") is None
    assert p.count("iron_collar") == 0 and p.count("iron_collar+1") == 1
    p.gold = 0
    assert "afford" in TOWN.reinforce(game, None, "iron_collar+1")
    assert ("iron_collar+1" in [i for _, i in TOWN.reinforceable(game)])
