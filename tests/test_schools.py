"""Schools of magic: casters are born to one their kind lists, learn its spells, and carry its name."""
from deepbound import species as SP
from deepbound.core import RNG
from deepbound.monster import Monster, generate
from deepbound.traits import SCHOOLS


def test_casters_are_born_to_a_school_of_their_kind():
    RNG.seed(1)
    seen = set()
    for _ in range(60):
        m = generate("mage_apprentice", 10)
        assert m.school in SP.get("mage_apprentice")["schools"]
        assert "%s Mage Apprentice" % SCHOOLS[m.school]["adj"] in m.kind_name
        seen.add(m.school)
    assert len(seen) >= 5                                    # (an assortment, not one school)
    assert generate("wolf", 5).school == "" and generate("wolf", 5).kind_name == "Wolf"


def test_a_school_adds_its_spells_as_the_caster_grows():
    m = generate("cultist", 1)
    m.school = "cult_flame"
    spells = [t for _, t in SCHOOLS["cult_flame"]["spells"]]
    assert all((lv, t) in m.learnset for lv, t in SCHOOLS["cult_flame"]["spells"])
    assert "produce_flame" in m.learnable_upto(1) and "fireball" not in m.learnable_upto(5)
    m.techs = []
    while m.level < 12:
        m.level_up()
    assert "fireball" in m.techs + m.pending_learn and set(spells) & set(m.techs)


def test_the_school_survives_saving_and_promotion():
    RNG.seed(2)
    m = generate("mage_apprentice", 12)
    school = m.school
    again = Monster.from_dict(m.to_dict())
    assert again.school == school
    m.evolve("mage")
    assert m.school == school                               # a Fire Mage Apprentice grows into a Fire Mage


def test_every_school_starts_with_an_at_will_spell():
    from deepbound import techniques as TQ
    for sid, sc in SCHOOLS.items():
        first = [t for lv, t in sc["spells"] if lv <= 1]
        assert any(TQ.get(t).uses == 0 and TQ.get(t).damaging for t in first), sid
