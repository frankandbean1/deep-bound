"""The Broken Shield: hiring, wages, morale, oaths, resentful binds and escapes."""
from deepbound import hiring as HR
from deepbound.core import RNG
from deepbound.monster import generate, Monster


def yes(game):
    game.ui.confirm = lambda text: True


def test_board_is_steady_and_leaves_the_dice_alone(game):
    game.player.deepest = 6
    RNG.seed(5)
    before = RNG.random()
    RNG.seed(5)
    a = HR.board(game)
    assert RNG.random() == before                        # rolling the board doesn't move the game's dice
    b = HR.board(game)
    assert [m.uid for m in a] == [m.uid for m in b] and len(a) == HR.BOARD_SIZE
    assert all(HR.hireable(m) for m in a)
    assert not HR.hireable_sid("ratling") and HR.hireable_sid("guard") and HR.hireable_sid("goblin_warrior")


def test_hire_pay_and_desert(game):
    p = game.player
    p.deepest, p.gold = 6, 5000
    m = HR.hire(game, 0)
    assert isinstance(m, Monster) and m.wage and m.morale == HR.MORALE_START and m in p.party + p.vault
    own = list(m.own_arms)
    gold = p.gold
    HR.settle(game, "safe")
    assert p.gold == gold - m.wage and not m.warned
    # broke: unpaid wages cost morale, then a warning, then it walks
    p.gold = 0
    m.morale = 2
    p.add_item("iron_collar")
    game.equip(m, "iron_collar")
    HR.settle(game, "safe")
    assert m.morale == 0 and m.warned and m in p.party + p.vault
    HR.settle(game, "safe")
    assert m not in p.party + p.vault
    assert "walks out" in game.ui.text()
    assert p.count("iron_collar") == 1                   # your gear stays behind
    for iid in own:
        assert p.count(iid) == 0                         # its own arms go with it


def test_paid_hirelings_cheer_up_and_swear(game):
    p = game.player
    p.deepest, p.gold = 6, 5000
    yes(game)
    m = HR.hire(game, 0)
    m.morale = 1
    assert HR.pay_bonus(game) and m.morale == 2
    m.bond = 999
    HR.settle(game, "safe")
    assert m.sworn and m.morale == HR.MORALE_MAX
    p.gold = 0
    for _ in range(4):
        HR.settle(game, "wipe")
    assert m in p.party + p.vault                        # the sworn never leave
    again = Monster.from_dict(m.to_dict())
    assert again.sworn and again.wage == m.wage


def test_resentful_binds_warn_then_may_escape(game, monkeypatch):
    p = game.player
    g = generate("bandit", 5)
    p.party.append(g)
    game.on_bind(g)
    assert g.resentful
    HR.settle(game, "safe")
    assert g in p.party and g.escape_warned            # never on its first trip back
    monkeypatch.setattr(HR, "ESCAPE_CHANCE", 1.0)
    HR.settle(game, "safe")
    assert g not in p.party and "slipped away" in game.ui.text()


def test_trust_or_a_geas_ends_resentment(game):
    p = game.player
    a, b = generate("bandit", 5), generate("cultist", 5)
    p.party += [a, b]
    for m in (a, b):
        game.on_bind(m)
    a.bond = 20                                          # Familiar
    p.add_item("geas_scroll")
    assert game.use_field_item("geas_scroll", b)
    assert b.geas and not b.resentful
    HR.settle(game, "safe")
    assert not a.resentful and a in p.party and b in p.party
    before = b.bond
    game.bond_gain(b, 4)
    assert b.bond - before < 4                           # a Geas slows the bond
    assert generate("ratling", 5).resentful is False
    r = generate("ratling", 5)
    p.party.append(r)
    game.on_bind(r)
    assert not r.resentful                               # beasts don't resent you


def test_a_broken_band_offers_a_sword(game, battle_for):
    from deepbound.battle import Battle
    yes(game)
    p = game.player
    p.gold = 5000
    lead, fol = generate("bandit_captain", 6), [generate("bandit", 5), generate("bandit", 5)]
    battle_for([generate("ratling", 12)], [lead] + fol)
    b = Battle(game, [lead] + fol, kind="wild", double=True, band=True)
    lead.hp = 0
    b.scatter()
    got = HR.band_offer(game, b)
    assert got is not None and got.wage and got in p.party + p.vault


def test_hiring_status_on_the_sheet(game):
    p = game.player
    p.deepest, p.gold = 6, 5000
    m = HR.hire(game, 0)
    assert "Hired sword" in HR.status_line(m)
    r = generate("bandit", 3)
    r.resentful = True
    assert "Resentful" in HR.status_line(r)
    assert HR.status_line(generate("ratling", 3)) is None
