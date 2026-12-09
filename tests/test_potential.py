"""Potential: how far a kind of creature can grow (stars from challenge rating)."""
import pytest

from deepbound import species as SP
from deepbound.core import ABILS
from deepbound.monster import generate, POT_PEAK


@pytest.fixture
def kinds():
    """Test species built on the wolf: a humble one (CR 1/8), a mythic one (CR 12), a heroic one (CR 3), and
    one with no challenge rating at all (as a mod's own creature might be), which grows the old way."""
    base = dict(SP.load("species.toml")["wolf"])
    base.pop("evo", None)
    made = []
    for sid, cr in (("t_humble", "1/8"), ("t_mythic", 12), ("t_heroic", 3), ("t_plain", None)):
        d = dict(base, cr=cr)
        if cr is None:
            d.pop("cr"); d.pop("potential", None)
        SP._add(sid, d)
        made.append(sid)
    yield made
    for sid in made:
        SP.SPECIES.pop(sid, None)
        SP.ORDER.remove(sid)


def plain(sid, level):
    m = generate(sid, level)
    m.apt = {a: 0 for a in ABILS}      # grade C: no peak shift
    m.traits = []
    m.restore()
    return m


def test_cr_sets_potential(kinds):
    assert SP.potential_for_cr(0) == 1 and SP.potential_for_cr(0.25) == 1
    assert SP.potential_for_cr(0.5) == 2 and SP.potential_for_cr(1) == 2
    assert SP.potential_for_cr(4) == 3 and SP.potential_for_cr(5) == 4 and SP.potential_for_cr(10) == 5
    assert SP.get("t_humble")["potential"] == 1 and SP.get("t_mythic")["potential"] == 5
    assert SP.get("t_plain")["potential"] is None       # no challenge rating: no potential


def test_no_challenge_rating_grows_the_old_way(kinds):
    m = plain("t_plain", 10)
    assert m.potential is None and m.peak == 20
    assert m.max_hp == max(14, round((m.sp["hd"] + m.mod("CON")) * 6))


def test_humble_peaks_and_slows(kinds):
    h, my = plain("t_humble", 1), plain("t_mythic", 1)
    assert h.peak == POT_PEAK[1] and my.peak == 20
    def hp_at(sid, lv):
        m = plain(sid, 1)
        m.level = lv                      # same scores at every level, so only growth differs
        return m.max_hp
    gains = [hp_at("t_humble", lv + 1) - hp_at("t_humble", lv) for lv in range(1, 20)]
    before, after = sum(gains[:7]) / 7, sum(gains[10:]) / len(gains[10:])
    assert after < before * 0.7                             # past its peak it grows at about half speed
    assert hp_at("t_mythic", 20) > hp_at("t_humble", 20) * 1.2
    assert plain("t_mythic", 20).max_hp > plain("t_humble", 20).max_hp * 1.3
    assert plain("t_humble", 20).max_hp > plain("t_humble", 8).max_hp   # but never stops growing


def test_good_rolls_push_the_peak_back(kinds):
    m = plain("t_humble", 5)
    m.apt = {a: 3 for a in ABILS}                           # grade S
    assert m.peak == POT_PEAK[1] + 3


def test_humble_levels_faster_mythic_slower(kinds):
    h, c, my = plain("t_humble", 5), plain("t_heroic", 5), plain("t_mythic", 5)
    assert h.xp_needed() < c.xp_needed() < my.xp_needed()
    assert len(h.asi_levels()) < len(my.asi_levels())
    assert plain("t_humble", 20).pending_asi == 0 and sum(plain("t_humble", 20).asi.values()) == 4


def test_mighty_creatures_resist_binding_and_weak_vessels(kinds, battle_for):
    h, my = plain("t_humble", 8), plain("t_mythic", 8)
    assert my.will >= h.will + 6
    b = battle_for([plain("t_heroic", 8)], my)
    assert b.vessel_too_weak("clay_vessel") and not b.vessel_too_weak("astral_vessel")
    assert b.bind_odds("clay_vessel") == 0
    b.game.player.add_item("clay_vessel", 1)
    n = b.game.player.count("clay_vessel")
    b.attempt_bind("clay_vessel")
    assert b.game.player.count("clay_vessel") == n and b.bound is None   # not thrown, not used up
    b2 = battle_for([plain("t_heroic", 8)], plain("wolf", 8))
    assert not b2.vessel_too_weak("cracked_vessel")         # the original bestiary fits any vessel


def test_breakthrough_at_peak_with_loyal_bond(kinds, game):
    m = plain("t_humble", 12)
    game.player.party = [m]
    m.bond = 0
    assert not m.breakthrough_ready()
    m.bond = 999
    assert m.breakthrough_ready()
    hp, asi = m.max_hp, sum(m.asi.values())
    game.growth(m)
    assert m.potential == 2 and m.breakthrough == 1 and not m.breakthrough_ready()
    assert m.max_hp > hp and sum(m.asi.values()) == asi + 2    # the extra ability boost it was owed
    assert "breaks through" in game.ui.text()
    again = type(m).from_dict(m.to_dict())
    assert again.potential == 2


def test_weaker_kinds_earn_more_feats(kinds):
    assert len(plain("t_humble", 1).feat_levels()) > len(plain("t_heroic", 1).feat_levels())
    assert plain("t_mythic", 1).feat_levels() == () and plain("t_plain", 1).feat_levels() == ()
    assert len(generate("t_humble", 20).feats) == 3          # wild ones arrive with theirs picked
    assert generate("t_plain", 20).feats == []


def test_feats_change_stats(kinds):
    m = plain("t_humble", 10)
    m.feats = []
    hp, init, crit, con_save = m.max_hp, m.init_bonus, m.crit_min, m.save_bonus("CON")
    m.feats = ["tough"]
    assert m.max_hp == hp + 20
    m.feats = ["crusher"]
    assert m.crit_min == crit - 1
    m.feats = ["resilient"]
    assert m.save_bonus("CON") >= con_save + m.prof
    from deepbound import abilities as AB
    m.feats = ["alert"]
    assert m.init_bonus == init + 5 and AB.of(m).spots_ambush
    m.ability = "keen_senses"
    assert "alert" not in m.feat_options()                   # nothing to gain from its own ability


def test_feat_choice_on_level_up_and_save(kinds, game):
    m = plain("t_humble", 5)
    m.feats = []
    game.player.party = [m]
    m.gain_xp(m.xp_needed())
    assert m.level == 6 and m.pending_feat == 1
    game.growth(m)
    assert len(m.feats) == 1 and m.pending_feat == 0
    assert "gained a feat" in game.ui.text()
    assert type(m).from_dict(m.to_dict()).feats == m.feats
