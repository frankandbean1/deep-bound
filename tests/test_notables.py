"""Notables: ordinary armed humanoids now and then carry rare arms you can see, with the makings of a great one."""
from deepbound import dungeon as DG, items as IT
from deepbound.core import RNG
from deepbound.monster import Monster, generate


def test_a_notable_carries_rare_arms_and_has_promise():
    RNG.seed(2)
    m = generate("bandit", 6)
    m.restore()
    assert DG.notable_eligible(m)
    lv, pot = m.level, m.potential
    iid = DG.make_notable(m, 12)
    assert IT.get(iid)["rarity"] in ("Rare", "Very Rare") and DG.notable_item(m) == iid
    assert m.level == lv + 1 and min(m.apt.values()) >= 1
    assert pot is None or m.potential == min(5, pot + 1)
    assert Monster.from_dict(m.to_dict()).notable


def test_notables_are_ordinary_kin_only():
    assert not DG.notable_eligible(generate("dire_wolf", 6))          # (no hands)
    assert DG.notable_item(generate("bandit", 6)) is None


def test_notables_turn_up_now_and_then():
    RNG.seed(5)
    hits = 0
    for _ in range(3000):
        m = generate("bandit", 6)
        if DG.notable_eligible(m) and RNG.random() < DG.NOTABLE_CHANCE:
            hits += 1
    assert 30 < hits < 130


def test_strays_come_from_far_deeper():
    from deepbound import species as SP
    RNG.seed(9)
    m = DG.roll_stray(4)
    assert m.stray and m.rarity in ("Rare", "Very Rare") and SP.get(m.sid)["floors"][0] >= 7
    assert m.level <= DG.wild_level(4, "Rare") + 2


def test_slavers_and_rifts(game):
    from deepbound import events as EV
    RNG.seed(11)
    game.start_run(12)
    e = DG.make_slavers(12, game.pos[0], game.pos[1])
    assert e.data["captive"].sid in DG.event_pool("captive")
    game.floor.entities.append(e)
    game.player.gold = 10000
    choices = iter([1])                                     # buy the captive
    game.ui.choose = lambda *a, **k: next(choices, None)
    game.ui.confirm = lambda text: True
    n = len(game.player.party) + len(game.player.vault)
    EV.npc(game, e)
    assert len(game.player.party) + len(game.player.vault) == n + 1 and e not in game.floor.entities
    r = DG.make_rift(12, game.pos[0], game.pos[1])
    assert r.data["mon"].sid in DG.event_pool("rift")
