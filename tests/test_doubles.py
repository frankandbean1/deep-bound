"""Two-on-two battles: wild packs and double-battle rivals."""
from deepbound import dungeon as DG
from deepbound import techniques as TQ
from deepbound.battle import Battle, is_area, AREA_SPREAD
from deepbound.core import RNG
from deepbound.monster import generate


def plain(sid="animated_armor", level=10):
    m = generate(sid, level)
    m.traits, m.ability, m.gear = [], m.sp["abilities"][0], ""
    m.restore()
    return m


def double(battle_for, party, foes, kind="wild"):
    b = battle_for(party, foes[0], kind=kind)
    return Battle(b.game, foes, kind=kind, double=True,
                  trainer=dict(name="Rival", reward=10) if kind == "trainer" else None)


def test_two_on_each_side(battle_for):
    party, foes = [plain(), plain("wolf")], [plain("gray_ooze"), plain("wolf")]
    b = double(battle_for, party, foes)
    assert b.double and [c.mon for c in b.allies] == party and [c.mon for c in b.foes] == foes
    assert {m.uid for m in party} <= b.participants
    # a lone healthy monster still fights, one against two
    party[1].hp = 0
    b = double(battle_for, party, [plain("gray_ooze"), plain("wolf")])
    assert len(b.allies) == 1 and len(b.foes) == 2
    # a single foe can't make a double battle
    assert not Battle(b.game, [plain("gray_ooze")], double=True).double


def test_singles_unaffected(battle_for):
    b = battle_for([plain(), plain("wolf")], [plain("gray_ooze"), plain("wolf")], kind="trainer")
    assert not b.double and len(b.allies) == 1 and len(b.foes) == 1


def test_area_technique_hits_both_foes_for_less(battle_for):
    t = TQ.get("fireball")
    assert is_area(t) and not is_area(TQ.get("bite"))
    me = plain("pseudodragon", 15)
    a, c = plain("animated_armor", 15), plain("animated_armor", 15)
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
    a, c = plain("wolf", 3), plain("gray_ooze", 3)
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
    b = double(battle_for, party, [plain("gray_ooze"), plain("wolf")])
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
    team = [plain("gray_ooze", 3), plain("wolf", 3), plain("wolf", 3)]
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
    b = double(battle_for, [plain(), plain()], [plain("gray_ooze"), plain("wolf")])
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
    b = double(battle_for, [plain(), plain()], [plain("gray_ooze"), plain("wolf")])
    game.player.add_item("honey_bait", 5)
    before = game.player.count("honey_bait")
    ctl = game.controller = Ctl()
    b.play_round()
    assert ctl.calls == 2 and game.player.count("honey_bait") == before - 1


def test_mutual_knockout_is_a_loss(battle_for):
    me, foe = plain(), plain("wolf")
    b = battle_for([me], foe)
    me.hp = foe.hp = 0
    b.check_faints()
    assert b.result == "lose"


def test_packs_spawn_and_save(game):
    game.start_run(8)
    f = game.floor
    f.mods = []
    RNG.seed(3)
    e = DG.monster_entity(plain("wolf", 8), 1, 1)
    packs = [DG.maybe_pack(f, DG.monster_entity(plain("wolf", 8), 1, 1)) for _ in range(200)]
    n = sum(1 for x in packs if x.data.get("pack") is not None)
    assert 25 < n < 80          # (about one in four on floor 8)
    e.data["pack"] = plain("gray_ooze", 8)
    e2 = DG.Entity.from_dict(e.to_dict())
    assert e2.data["pack"].sid == "gray_ooze"
    shallow = DG.Floor(1)
    assert all(DG.maybe_pack(shallow, DG.monster_entity(plain(), 1, 1)).data.get("pack") is None
               for _ in range(50))


def test_pack_encounter_is_a_double_battle(game):
    from deepbound import battle as BT
    game.start_run(8)
    game.floor.mods = []
    game.player.party.append(plain())
    e = DG.monster_entity(plain("wolf", 3), 1, 1)
    e.data["pack"] = plain("wolf", 3)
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
    b = double(battle_for, [mine, plain()], [plain("gray_ooze"), plain("wolf")])
    game.player.add_item("honey_bait", 2)
    game.controller = Ctl()
    b.allies[0].st["burning"] = dict(t=3, dc=10, save="CON", val=None)
    b.round = 1
    b.play_round()
    from deepbound.core import strip_markup
    assert "%s burns!" % strip_markup(mine.label()) in game.ui.lines


# ---------------------------------------------------------------- support techniques
def test_help_and_guard_only_beside_a_partner(battle_for):
    b = double(battle_for, [plain(), plain("wolf")], [plain("gray_ooze"), plain("wolf")])
    assert {"help", "guard"} <= set(b.tech_options(b.allies[0]))
    b.allies[1].mon.hp = 0
    assert not {"help", "guard"} & set(b.tech_options(b.allies[0]))
    single = battle_for([plain(), plain("wolf")], plain("gray_ooze"))
    assert not {"help", "guard"} & set(single.tech_options(single.allies[0]))


def test_help_gives_advantage_once(battle_for):
    b = double(battle_for, [plain(), plain("wolf")], [plain("gray_ooze"), plain("wolf")])
    me, pa = b.allies
    bite = TQ.get("bite")
    assert b.attack_adv(pa, b.foes[0], bite) == 0
    b.use_tech(me, pa, TQ.get("help"))
    assert pa.has("helped") and b.attack_adv(pa, b.foes[0], bite) == 1
    dc = b.dc_for(pa.mon, TQ.get("fireball"))
    assert dc == b.dc_for(me.mon, TQ.get("fireball")) - me.mon.mod("INT") + pa.mon.mod("INT") + 2
    b.use_tech(pa, b.foes[0], bite)
    assert not pa.has("helped")


def test_guard_takes_single_target_attacks_not_area(battle_for):
    me, pa = plain("animated_armor", 12), plain("wolf", 12)
    a, c = plain("pseudodragon", 12), plain("gray_ooze", 12)
    b = double(battle_for, [me, pa], [a, c])
    g, w = b.allies
    ac0 = g.ac()
    b.use_tech(g, w, TQ.get("guard"))
    assert g.has("guarding") and g.ac() == ac0 + 2
    hit = []
    orig = b.do_attack
    b.do_attack = lambda user, target, tech: hit.append(target) or orig(user, target, tech)
    b.use_tech(b.foes[0], w, TQ.get("bite"))
    assert hit == [g]
    saved = []
    orig_save = b.do_save_tech
    b.do_save_tech = lambda user, target, tech: saved.append(target) or orig_save(user, target, tech)
    b.use_tech(b.foes[0], w, TQ.get("fireball"))
    assert w in saved                              # an area technique still catches the guarded monster
    # the guard ends at the start of the guard's next turn
    b.take_turn(g, b.foes[0], None)
    assert not g.has("guarding")
    hit.clear()
    b.use_tech(b.foes[0], w, TQ.get("bite"))
    assert hit == [w]


def test_heals_can_target_the_partner(battle_for):
    me, pa = plain("myconid_sprout", 10), plain("wolf", 10)
    b = double(battle_for, [me, pa], [plain("gray_ooze"), plain("wolf")])
    h, w = b.allies
    w.mon.hp = 3
    h.mon.hp = h.mon.max_hp
    b.use_tech(h, w, TQ.get("cure_wounds"))
    assert w.mon.hp > 3
    # if the partner has fallen, the heal lands on the user instead
    w.mon.hp, h.mon.hp = 0, 5
    b.use_tech(h, w, TQ.get("cure_wounds"))
    assert h.mon.hp > 5 and w.mon.hp == 0


def test_ai_heals_and_guards_a_wounded_partner(battle_for):
    healer, hurt = plain("myconid_sprout", 10), plain("wolf", 10)
    healer.techs = ["cure_wounds"]
    b = double(battle_for, [plain(), plain()], [healer, hurt])
    f, w = b.foes
    w.mon.hp = max(1, w.mon.max_hp // 5)
    picks = [b.ai_pick(f) for _ in range(20)]
    assert any(t in ("cure_wounds", "guard") and tgt is w for t, tgt in picks)
    assert all(tgt is w for t, tgt in picks if t in ("cure_wounds", "guard", "help"))


def test_pack_tactics_partner_advantage(battle_for):
    wolf, mate = plain("wolf"), plain("wolf")
    wolf.ability = "pack_tactics"
    b = double(battle_for, [wolf, mate], [plain("gray_ooze"), plain("gray_ooze")])
    w, m = b.allies
    tgt = b.foes[0]
    bite = TQ.get("bite")
    assert b.attack_adv(w, tgt, bite) == 0
    b.deal_damage(m, tgt, 1, "piercing")
    assert b.attack_adv(w, tgt, bite) == 1 and b.attack_adv(w, b.foes[1], bite) == 0


# ---------------------------------------------------------------- guardians and their minions
def guardian_fight(battle_for, party):
    from deepbound.dungeon import make_guardian, guardian_foes
    boss = make_guardian("g_minotaur", 10, gleam_odds=10 ** 9)
    b = battle_for(party, boss, kind="boss", depth=10)
    return Battle(b.game, guardian_foes(boss, 10), kind="boss", double=True), boss


def test_guardian_fights_beside_a_minion_and_calls_more(battle_for):
    b, boss = guardian_fight(battle_for, [plain(), plain("wolf")])
    assert b.double and b.foes[0].mon is boss and len(b.reserve()) == 1
    minion = b.foes[1].mon
    assert minion.level == boss.level - 2 and not minion.elite
    minion.hp = 0
    b.check_faints()
    assert b.foes[1].mon is b.foe_list[2] and b.result is None
    assert any("calls" in l and "to its side" in l for l in b.log)


def test_minions_scatter_when_the_guardian_falls(battle_for):
    b, boss = guardian_fight(battle_for, [plain(), plain("wolf")])
    boss.hp = 0
    b.check_faints()
    assert b.result == "win" and not b.reserve()
    assert any("flees into the dark" in l for l in b.log)
    # minions don't earn the guardian's double XP
    assert b.is_guardian(boss) and not b.is_guardian(b.foe_list[1])


def test_guardian_win_through_the_game(game):
    from deepbound.dungeon import Entity, make_guardian
    game.start_run(10)
    game.floor_no = 10
    boss = make_guardian("g_minotaur", 10, gleam_odds=10 ** 9)
    boss.hp = 1
    e = Entity("boss", game.pos[0] + 1, game.pos[1], boss.glyph, "red", dict(mon=boss))
    game.floor.entities.append(e)
    game.floor.boss_alive = True
    seen = []
    orig = Battle.run

    def run(b):
        seen.append(b)
        return orig(b)
    Battle.run = run
    try:
        game.encounter(e)
    finally:
        Battle.run = orig
    b = seen[0]
    assert b.kind == "boss" and b.double and len(b.foe_list) == 3
    if b.result == "win":
        assert not game.floor.boss_alive and 10 in game.player.bosses
