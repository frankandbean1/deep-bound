"""The customizable summoner: paths, backgrounds, talents and powers."""
import pytest
from deepbound import summoner as S, items as IT, species as SP
from deepbound.core import RNG, CTYPES
from deepbound.game import Game
from deepbound.monster import generate


def plain(sid="shellback", level=10):
    m = generate(sid, level)
    m.traits, m.ability, m.gear = [], m.sp["abilities"][0], ""
    m.restore()
    return m


def test_data_references():
    for table in (S.PATHS, S.BACKGROUNDS, S.TALENTS):
        for d in table.values():
            for iid in d.get("kit", {}):
                assert iid in IT.ITEMS
            for ct in d.get("bind_dc_vs", {}):
                assert ct in CTYPES
    assert {d["power"] for d in S.PATHS.values()} == set(S.POWERS)


def test_origin_kits(game):
    gold, vessels = game.player.gold, game.player.count("silver_vessel")
    game.set_origin("sealwright", "merchant")
    assert game.player.count("silver_vessel") == vessels + 3 and game.player.gold == gold + 200
    g2 = Game(game.ui)
    g2.new_game("X", "pebblet", path="delver", background="trapper")
    assert g2.player.count("recall_scroll") == 1 and g2.player.count("binding_net") == 2


def test_perks_add_up(game):
    p = game.player
    p.path, p.background, p.talents = "sealwright", "trapper", ["steady_hand", "haggler"]
    assert p.perk("bind_dc") == 3
    assert p.bind_dc_vs("Beast") == 2 and p.bind_dc_vs("Undead") == 0
    assert p.perk("price_pct") == -10 and p.power()[0] == "binding_glyph"


def test_binding_dc_includes_perks(battle_for, game):
    b = battle_for([plain("ratling")], plain("ratling"))
    base, _ = b.bind_dc("clay_vessel")
    game.player.path, game.player.background = "sealwright", "trapper"
    dc, parts = b.bind_dc("clay_vessel")
    assert dc == base + 4 and any("path" in n for n, _ in parts)


def test_ally_boosts_only_help_your_side(battle_for, game):
    from deepbound import techniques as TQ
    game.player.path, game.player.talents = "battlemage", ["ward_caller", "inspiring_presence"]
    mine, theirs = plain(), plain()
    b = battle_for([mine], theirs)
    bite = TQ.get("bite")
    assert b.ally.ac() == mine.ac + 1 and b.foe.ac() == theirs.ac
    boosted = b.attack_bonus(b.ally, bite)
    saved, b.ally.boost = b.ally.boost, {}
    assert boosted == b.attack_bonus(b.ally, bite) + 1
    b.ally.boost = saved
    assert b.ally.boost == dict(hit=1, ac=1, saves=1) and b.foe.boost == {}


@pytest.mark.parametrize("path", sorted(S.PATHS))
def test_powers(battle_for, game, path):
    RNG.seed(4)
    game.player.path = path
    mine, foe = plain(), plain("ratling", 3)
    mine.hp = 5
    b = battle_for([mine], foe)
    assert b.power_left == 1
    hp0 = foe.hp
    b.use_power()
    assert b.power_left == 0
    if path == "beastwarden":
        assert mine.hp > 5
    if path == "battlemage":
        assert foe.hp < hp0
    if path == "sealwright":
        assert b.glyph == 2
    b.use_power()                       # nothing left: no effect, no crash
    assert b.power_left == 0


def test_second_wind_gives_another_use(battle_for, game):
    game.player.path, game.player.talents = "battlemage", ["second_wind"]
    b = battle_for([plain()], plain("ratling"))
    assert b.power_left == 2


def test_talents_follow_rank_and_retrain(game):
    p = game.player
    p.path = "delver"
    assert p.pending_talents() == 0
    for sid in list(SP.SPECIES)[:7]:
        p.dex(sid)["bound"] = True
    assert p.rank() == 3 and p.pending_talents() == 2
    game.check_talents()
    assert len(p.talents) == 2 and len(set(p.talents)) == 2 and p.pending_talents() == 0
    game.save()
    g2 = Game(game.ui)
    g2.load()
    assert g2.player.talents == p.talents and g2.player.path == "delver"


def test_economy_perks(game):
    p = game.player
    m = p.party[0]
    m.hp = 1
    game.apply_item(m, "healing_draught")
    plain_heal = m.hp - 1
    p.background = "herbalist"
    m.hp = 1
    game.apply_item(m, "healing_draught")
    assert m.hp - 1 == min(m.max_hp - 1, int(plain_heal * 1.25))
    g0 = game.gold_mult()
    p.path = "delver"
    assert abs(game.gold_mult() - g0 - 0.25) < 1e-9
    r0 = game.light_radius()
    p.talents = ["keen_eye"]
    assert game.light_radius() == r0 + 1


def test_bonds_and_bench_xp(game):
    p = game.player
    m = plain()
    game.bond_gain(m, 2)
    p.path = "beastwarden"
    game.bond_gain(m, 2)
    assert m.bond == 2 + 3
    assert not p.has_perk("bench_xp")
    p.talents = ["mentor"]
    assert p.has_perk("bench_xp")


class Scripted:
    """Wraps a game's UI so choose() and confirm() follow a script, recording each menu."""

    def __init__(self, game, picks, yes=True):
        self.ui, self.picks, self.menus = game.ui, list(picks), []
        self._choose, self._confirm = self.ui.choose, self.ui.confirm
        self.ui.choose = self.choose
        self.ui.confirm = lambda text: yes

    def choose(self, title, options, desc=None, cancel=True, **kw):
        self.menus.append((title, options))
        if self.picks:
            return self.picks.pop(0)
        return self._choose(title, options, desc, cancel)


def test_shop_prices_follow_perks(game):
    from deepbound import town
    stock = [("healing_draught", 100)]
    s = Scripted(game, [None])
    town.shop(game, "Shop", stock)
    assert "100g" in s.menus[-1][1][0]
    game.player.background, game.player.talents = "merchant", ["haggler"]
    town.shop(game, "Shop", stock)
    assert "80g" in s.menus[-1][1][0]


def test_thessaly_retrain(game):
    p = game.player
    p.path, p.talents, p.gold = "delver", ["haggler"], 1000
    for sid in list(SP.SPECIES)[:4]:
        p.dex(sid)["bound"] = True
    assert p.talent_slots() == 1
    Scripted(game, [5, 6])               # Rite of Unlearning, then leave
    game.town.npc_thessaly(None)
    assert p.gold == 900 and len(p.talents) == 1


def test_old_save_without_path(game):
    import json
    from deepbound import game as G
    game.save()
    with open(G.SAVE_PATH) as fh:
        d = json.load(fh)
    for k in ("path", "background", "talents"):
        d["player"].pop(k, None)
    with open(G.SAVE_PATH, "w") as fh:
        json.dump(d, fh)
    g2 = Game(game.ui)
    g2.load()
    p = g2.player
    assert p.path == "" and p.talents == [] and p.pending_talents() == 0 and p.power() is None
    assert p.perk("bind_dc") == 0
    g2.set_origin("sealwright", "scholar")
    assert p.power()[0] == "binding_glyph" and p.count("lure_incense") >= 1


# ---------------------------------------------------------------- path talents, trade-offs and capstones
def bind_species(p, n):
    for sid in list(SP.SPECIES)[:n]:
        p.dex(sid)["bound"] = True


def test_talent_offers_follow_path_and_rank(game):
    p = game.player
    p.path = "sealwright"
    bind_species(p, 3)                              # rank 2
    offers = S.offered(p)
    assert offers and all(not S.TALENTS[t].get("path") and S.TALENTS[t].get("rank", 1) <= 2 for t in offers)
    bind_species(p, 27)                             # rank 10
    offers = S.offered(p)
    assert "chalk_mastery" in offers and "patient_circles" in offers and "glass_cannon" in offers
    assert not {"pack_leader", "overchannel", "mapmaker"} & set(offers)
    assert not any(S.TALENTS[t].get("capstone") for t in offers)
    assert S.tags("glass_cannon") == ["trade-off"] and S.tags("chalk_mastery") == ["Sealwright only"]


def test_capstone_comes_with_rank_ten(game):
    p = game.player
    p.path = "battlemage"
    bind_species(p, 24)
    assert p.rank() == 9 and S.capstone(p) is None and p.perk("crit_range") == 0
    bind_species(p, 27)
    assert S.capstone(p) == "arcane_conduit" and p.perk("crit_range") == 1
    game.check_talents()
    assert p.flags["capstone"] == "arcane_conduit"
    assert "arcane_conduit" not in p.talents and len(p.talents) == p.talent_slots()
    assert set(S.CAPSTONES) == set(S.PATHS)


def test_power_boost(battle_for, game):
    p = game.player
    p.path, p.talents = "sealwright", ["chalk_mastery"]
    b = battle_for([plain()], plain("ratling", 3))
    b.use_power()
    assert b.glyph == 3
    p.path, p.talents = "beastwarden", ["pack_leader"]
    a, c = plain(), plain("ratling")
    from deepbound.battle import Battle
    b0 = battle_for([a, c], plain("gloop"))         # (a new floor heals a Beastwarden's party a little)
    a.hp, c.hp = 1, 1
    b = Battle(b0.game, [plain("gloop"), plain("gloop")], double=True)
    b.use_power()
    assert a.hp == 1 + a.max_hp * 35 // 100 and c.hp == 1 + c.max_hp * 35 // 100


def test_trade_off_costs_apply(game):
    p = game.player
    p.talents = ["glass_cannon", "dark_binder"]
    assert p.perk("mon_hit") == 2 and p.perk("mon_ac") == -2 and p.perk("bind_dc") == 2
    game.start_run(1)
    assert game.light_radius() >= 2


def test_capstone_effects(battle_for, game):
    p = game.player
    bind_species(p, 27)
    # Old Hand: fleeing always works
    p.path = "delver"
    b = battle_for([plain()], plain("ratling"))
    b.attempt_flee()
    assert b.result == "fled"
    # Last Stand: the first monster that would faint holds on, once per battle
    p.path = "beastwarden"
    mine, other = plain(), plain("ratling")
    b = battle_for([mine, other], plain("gloop"))
    b.deal_damage(b.foe, b.ally, mine.hp + 50, "force")
    assert mine.hp == 1
    b.deal_damage(b.foe, b.ally, 50, "force")
    assert mine.hp == 0
    # Unbreakable Seal: a natural 20 no longer shatters the vessel, so binding odds improve
    p.path = "sealwright"
    foe = plain("ratling", 3)
    b = battle_for([plain()], foe)
    with_cap = b.bind_odds("clay_vessel")
    p.path = "delver"
    without = b.bind_odds("clay_vessel")
    assert with_cap > without
    # Patient Circles: binding DC against a badly wounded monster
    p.path, p.talents = "sealwright", ["patient_circles"]
    dc_full = b.bind_dc("clay_vessel")[0]
    foe.hp = max(1, foe.max_hp // 5)
    parts = dict(b.bind_dc("clay_vessel")[1])
    p.talents = []
    assert parts["your path and talents"] == b.player.perk("bind_dc") + 3
    assert b.bind_dc("clay_vessel")[0] > dc_full


def test_unbreakable_seal_odds_match_the_dice(battle_for, game):
    p = game.player
    bind_species(p, 27)
    p.path = "sealwright"
    foe = plain("ratling", 3)
    foe.hp = foe.max_hp
    b = battle_for([plain()], foe)
    odds = b.bind_odds("clay_vessel")
    RNG.seed(77)
    wins, n = 0, 1500
    for _ in range(n):
        foe.hp = foe.max_hp
        bb = battle_for([plain()], foe)
        bb.ui.battle_msg = lambda *a: None
        bb.attempt_bind("clay_vessel")
        wins += bool(bb.bound)
        p.add_item("clay_vessel")
    assert abs(wins / n - odds) < 0.05
