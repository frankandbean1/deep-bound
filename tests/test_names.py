"""Peoples and names for humanoids and other creatures that would have names."""
import pytest

from deepbound import species as SP, names as NM, abilities as AB
from deepbound.core import RNG
from deepbound.monster import generate, Monster
from deepbound.traits import PEOPLES


@pytest.fixture
def roles():
    """A humanoid role (any people, knightly titles) and a goblin-named kind, built on the ratling."""
    base = dict(SP.load("species.toml")["ratling"])
    base.pop("evo", None)
    SP._add("t_knight", dict(base, cr=3, peoples=True, titles=["Sir", "Dame"]))
    SP._add("t_goblin", dict(base, cr="1/4", names="goblin"))
    yield
    for sid in ("t_knight", "t_goblin"):
        SP.SPECIES.pop(sid)
        SP.ORDER.remove(sid)


def test_every_culture_makes_short_names():
    RNG.seed(1)
    for c in NM.CULTURES:
        for _ in range(200):
            given, surname = NM.name_for(c)
            assert 2 <= len(given) <= NM.MAX_GIVEN and given[0].isupper(), (c, given)
    assert all(d["names"] in NM.CULTURES for d in PEOPLES.values())


def test_roles_get_a_people_and_a_titled_name(roles):
    RNG.seed(2)
    k = generate("t_knight", 8)
    assert k.people in PEOPLES and k.given.split()[0] in ("Sir", "Dame")
    assert k.name == k.given and k.kind_name == "%s %s" % (PEOPLES[k.people]["adj"], "Ratling")
    assert "(%s)" % k.kind_name in k.full_label()
    g = generate("t_goblin", 3)
    assert g.people == "" and g.given and g.kind_name == "Ratling"
    r = generate("ratling", 3)                       # the original bestiary stays nameless
    assert r.people == "" and r.given == "" and r.name == "Ratling" and r.full_label() == r.label()
    g.nick = "Bitey"
    assert g.name == "Bitey"


def test_peoples_follow_the_floor(roles):
    RNG.seed(3)
    deep = [generate("t_knight", 15, floor=18).people for _ in range(300)]
    high = [generate("t_knight", 3, floor=3).people for _ in range(300)]
    assert deep.count("drow") > high.count("drow") * 2
    assert high.count("human") > deep.count("human")


def test_people_traits_apply(roles):
    k = generate("t_knight", 8)
    k.people, k.traits, k.feats = "dwarf", [], []
    assert "poison" in k.resists
    hp = k.max_hp
    k.people = "human"
    assert k.max_hp < hp
    k.people = "orc"
    assert AB.of(k) is not AB.REGISTRY.get(k.ability, AB.NONE)     # Relentless Endurance joins in
    k.people = "halfling"
    assert k.has("lucky")


def test_names_survive_saving(roles):
    k = generate("t_knight", 8)
    again = Monster.from_dict(k.to_dict())
    assert (again.people, again.given, again.surname) == (k.people, k.given, k.surname)
