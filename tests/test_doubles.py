"""Two-on-two battles: wild packs and double-battle rivals."""
from deepbound import dungeon as DG
from deepbound import techniques as TQ
from deepbound.battle import Battle, is_area, AREA_SPREAD
from deepbound.core import RNG
from deepbound.monster import generate


def plain(sid="shellback", level=10):
    m = generate(sid, level)
    m.traits, m.ability, m.gear = [], m.sp["abilities"][0], ""
    m.restore()
    return m


def double(battle_for, party, foes, kind="wild"):
    b = battle_for(party, foes[0], kind=kind)
    return Battle(b.game, foes, kind=kind, double=True,
                  trainer=dict(name="Rival", reward=10) if kind == "trainer" else None)


def test_two_on_each_side(battle_for):
    party, foes = [plain(), plain("ratling")], [plain("gloop"), plain("ratling")]
    b = double(battle_for, party, foes)
    assert b.double and [c.mon for c in b.allies] == party and [c.mon for c in b.foes] == foes
    assert {m.uid for m in party} <= b.participants
    # a lone healthy monster still fights, one against two
    party[1].hp = 0
    b = double(battle_for, party, [plain("gloop"), plain("ratling")])
    assert len(b.allies) == 1 and len(b.foes) == 2
    # a single foe can't make a double battle
    assert not Battle(b.game, [plain("gloop")], double=True).double


def test_singles_unaffected(battle_for):
    b = battle_for([plain(), plain("ratling")], [plain("gloop"), plain("ratling")], kind="trainer")
    assert not b.double and len(b.allies) == 1 and len(b.foes) == 1


def test_area_technique_hits_both_foes_for_less(battle_for):
    t = TQ.get("fireball")
    assert is_area(t) and not is_area(TQ.get("bite"))
    me = plain("emberkit", 15)
    a, c = plain("shellback", 15), plain("shellback", 15)
    b = double(battle_for, [me, plain()], [a, c])
    hits = []
    orig = b.do_save_tech

    def spy(user, target, tech):
        hits.append((target.mon, b.spread))
        return orig(user, target, tech)
    b.do_save_tech = spy
    b.use_tech(b.allies[0], b.foes[0], t)
    assert [m for m, _ in hits] == [a, c] and all(s == AREA_SPREAD for _, s in hits)
    assert b.spread == 1.0
    # one foe standing: the area technique is just a normal one
    hits.clear()
    c.hp = 0
    b.use_tech(b.allies[0], b.foes[0], t)
    assert [m for m, _ in hits] == [a] and hits[0][1] == 1.0


def test_binding_one_of_a_pack(battle_for, game):
    a, c = plain("ratling", 3), plain("gloop", 3)
    b = double(battle_for, [plain(), plain()], [a, c])
    RNG.seed(1)
    orig = b.bind_dc
    b.bind_dc = lambda v: (99, [("test", 99)])      # a sure thing
    b.summoner_action(("bind", "clay_vessel", 0))
    assert b.result is None and b.bound_all == [a] and not b.foes[0].alive and b.foes[1].alive
    assert b.foe is b.foes[1]                       # the summoner's focus moves on
    b.summoner_action(("bind", "clay_vessel", 1))
    assert b.result == "bound" and b.bound_all == [a, c]
    b.bind_dc = orig


def test_ally_faint_fills_the_slot_from_the_bench(battle_for):
    party = [plain(), plain(), plain()]
    b = double(battle_for, party, [plain("gloop"), plain("ratling")])
    party[1].hp = 0
    b.check_faints()
    assert b.result is None and b.allies[1].mon is party[2] and b.allies[0].mon is party[0]
    # nobody left on the bench: fight on with one
    party[2].hp = 0
    b.check_faints()
    assert b.result is None and b.allies[0].alive and not b.allies[1].alive
    party[0].hp = 0
    b.check_faints()
    assert b.result == "lose"


def test_rival_sends_reserves_into_the_gap(battle_for):
    team = [plain("gloop", 3), plain("ratling", 3), plain("ratling", 3)]
    b = double(battle_for, [plain(), plain()], team, kind="trainer")
    team[0].hp = 0
    b.check_faints()
    assert b.foes[0].mon is team[2] and b.result is None and b.reserve() == []
    team[1].hp = 0
    b.check_faints()
    assert b.result is None
    team[2].hp = 0
    b.check_faints()
    assert b.result == "win" and b.gold_won >= 10


def test_ai_targets_a_standing_foe(battle_for):
    b = double(battle_for, [plain(), plain()], [plain("gloop"), plain("ratling")])
    b.allies[0].mon.hp = 0
    b.allies[0].handled = True
    for _ in range(20):
        tid, tgt = b.ai_pick(b.foes[0])
        assert tgt is b.allies[1] or not TQ.get(tid).damaging


def test_one_summoner_action_per_round(battle_for, game):
    class Ctl:
        def __init__(self):
            self.calls = 0

        def choose_action(self, b):
            self.calls += 1
            return ("item", "honey_bait", None, 0)
    b = double(battle_for, [plain(), plain()], [plain("gloop"), plain("ratling")])
    game.player.add_item("honey_bait", 5)
    before = game.player.count("honey_bait")
    ctl = game.controller = Ctl()
    b.play_round()
    assert ctl.calls == 2 and game.player.count("honey_bait") == before - 1


def test_mutual_knockout_is_a_loss(battle_for):
    me, foe = plain(), plain("ratling")
    b = battle_for([me], foe)
    me.hp = foe.hp = 0
    b.check_faints()
    assert b.result == "lose"


def test_packs_spawn_and_save(game):
    game.start_run(8)
    f = game.floor
    f.mods = []
    RNG.seed(3)
    e = DG.monster_entity(plain("ratling", 8), 1, 1)
    packs = [DG.maybe_pack(f, DG.monster_entity(plain("ratling", 8), 1, 1)) for _ in range(200)]
    n = sum(1 for x in packs if x.data.get("pack") is not None)
    assert 10 < n < 60
    e.data["pack"] = plain("gloop", 8)
    e2 = DG.Entity.from_dict(e.to_dict())
    assert e2.data["pack"].sid == "gloop"
    shallow = DG.Floor(1)
    assert all(DG.maybe_pack(shallow, DG.monster_entity(plain(), 1, 1)).data.get("pack") is None
               for _ in range(50))


def test_pack_encounter_is_a_double_battle(game):
    from deepbound import battle as BT
    game.start_run(8)
    game.floor.mods = []
    game.player.party.append(plain())
    e = DG.monster_entity(plain("ratling", 3), 1, 1)
    e.data["pack"] = plain("ratling", 3)
    game.floor.entities.append(e)
    seen = []
    orig = BT.Battle.run

    def run(self):
        seen.append(self.double)
        return orig(self)
    BT.Battle.run = run
    try:
        game.encounter(e)
    finally:
        BT.Battle.run = orig
    assert seen == [True]


def test_giving_your_turn_to_the_summoner_still_ticks(battle_for, game):
    """A monster that gives its turn so you can act still burns and still recovers, as in singles."""
    class Ctl:
        def choose_action(self, b):
            return ("item", "honey_bait", None, 0) if b._ai == 0 else ("tech", "struggle", 0)
    mine = plain()
    b = double(battle_for, [mine, plain()], [plain("gloop"), plain("ratling")])
    game.player.add_item("honey_bait", 2)
    game.controller = Ctl()
    b.allies[0].st["burning"] = dict(t=3, dc=10, save="CON", val=None)
    b.round = 1
    b.play_round()
    from deepbound.core import strip_markup
    assert "%s burns!" % strip_markup(mine.label()) in game.ui.lines
