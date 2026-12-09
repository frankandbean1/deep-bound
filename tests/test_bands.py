"""War bands: a leader and followers who fight as one team."""
import pytest

from deepbound import species as SP, dungeon as DG
from deepbound.battle import Battle
from deepbound.core import RNG
from deepbound.monster import generate


@pytest.fixture
def band_kinds():
    base = dict(SP.load("species.toml")["ratling"])
    base.pop("evo", None)
    SP._add("t_boss", dict(base, name="Goblin Boss", cr=1, names="goblin"))
    SP._add("t_grunt", dict(base, name="Goblin Warrior", cr="1/4", names="goblin"))
    real = dict(DG.BANDS)
    DG.BANDS.clear()
    DG.BANDS["t_gang"] = dict(name="Goblin gang", leader="t_boss", followers=["t_grunt", "t_grunt", "t_grunt"],
                              floors=[2, 6], weight=10, pick=2)
    yield
    DG.BANDS.clear()
    DG.BANDS.update(real)
    for sid in ("t_boss", "t_grunt"):
        SP.SPECIES.pop(sid)
        SP.ORDER.remove(sid)


def test_real_bands_roam_their_floors():
    assert DG.band_table(5) and not DG.band_table(30)
    for bid, b in DG.BANDS.items():
        assert not SP_get(b["leader"])["boss"], bid


def SP_get(sid):
    return SP.get(sid)


def test_roll_band(band_kinds):
    RNG.seed(3)
    assert DG.roll_band(9) is None
    lead, fol = DG.roll_band(4)
    assert lead.sid == "t_boss" and [m.sid for m in fol] == ["t_grunt", "t_grunt"]
    assert lead.level > max(m.level for m in fol) - 1 and lead.given


def test_band_fights_as_a_team_and_breaks(band_kinds, battle_for):
    RNG.seed(5)
    lead = generate("t_boss", 3)
    fol = [generate("t_grunt", 2) for _ in range(3)]
    b = battle_for([generate("ratling", 12), generate("ratling", 12)], [lead] + fol)
    b = Battle(b.game, [lead] + fol, kind="wild", double=True, band=True)
    assert b.band and b.is_chief(lead) and len(b.reserve()) == 2
    res = b.run()
    assert res in ("win", "bound", "foe_fled", "fled")
    text = "\n".join(b.log)
    assert "war band" in text
    if lead.hp <= 0 and any(m.hp > 0 for m in fol):
        assert "flees" in text or "scatters" in text


def test_band_entities_survive_saving(band_kinds):
    lead, fol = generate("t_boss", 3), [generate("t_grunt", 2)]
    e = DG.monster_entity(lead, 3, 4)
    e.data["band"] = fol
    again = DG.Entity.from_dict(e.to_dict())
    assert again.mon.given == lead.given and again.data["band"][0].given == fol[0].given


def test_meeting_a_band_on_the_map(band_kinds, game):
    RNG.seed(8)
    p = game.player
    p.party = [generate("ratling", 14), generate("ratling", 14)]
    game.start_run(4)
    lead, fol = DG.roll_band(4)
    e = DG.monster_entity(lead, *game.pos)
    e.data["band"] = fol
    game.floor.entities.append(e)
    game.encounter(e)
    assert "war band" in game.ui.text()
    assert e not in game.floor.entities or e.data.get("cooldown")
