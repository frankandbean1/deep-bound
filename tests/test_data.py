"""Every species, technique, item and portrait refers only to things that exist."""
from deepbound import species as SP, techniques as TQ, items as IT
from deepbound.traits import ABILITIES, FIELD_SKILLS, TRAITS
from deepbound.conditions import CONDITIONS
from deepbound.core import RARITIES, CTYPES, DTYPES
from deepbound.art import ART


def test_species_references():
    for sid, s in SP.SPECIES.items():
        assert s["rarity"] in RARITIES, sid
        assert s["ctype"] in CTYPES, sid
        assert len(s["scores"]) == 6 and len(s["glyph"]) == 1, sid
        assert s["art"] in ART, sid
        for _, t in s["learnset"]:
            assert t in TQ.TECHS, (sid, t)
        assert any(lv <= 1 for lv, _ in s["learnset"]), sid
        for t in s["wild"]:
            assert t in TQ.TECHS, (sid, t)
        for a in s["abilities"] + [s["hidden"]]:
            assert a in ABILITIES, (sid, a)
        if s["field"]:
            assert s["field"] in FIELD_SKILLS, (sid, s["field"])
        for c in s["cimm"]:
            assert c in CONDITIONS, (sid, c)
        for d in s["res"] + s["vul"] + s["imm"]:
            assert d in DTYPES, (sid, d)
        if s["evo"]:
            assert s["evo"]["to"] in SP.SPECIES, sid
            if s["evo"].get("item"):
                assert IT.get(s["evo"]["item"])["kind"] == "catalyst", sid


def test_every_ascended_form_is_reachable_only_from_one_species():
    targets = [s["evo"]["to"] for s in SP.SPECIES.values() if s["evo"]]
    assert len(targets) == len(set(targets))


def test_guardians():
    for floor, sids in SP.BOSSES.items():
        assert len(sids) >= 2, floor
        for sid in sids:
            assert SP.SPECIES[sid]["boss"] and SP.SPECIES[sid]["floors"] is None
            mins = SP.SPECIES[sid]["minions"]
            assert len(mins) >= 2, sid          # one beside the guardian, at least one waiting
            for slot in mins:                   # (a slot may be a choice: "a|b")
                for m in slot.split("|"):
                    assert not SP.SPECIES[m]["boss"] and SP.SPECIES[m]["floors"], (sid, m)


def test_techniques_and_traits():
    for t in TQ.TECHS.values():
        if t.cond:
            assert t.cond in CONDITIONS, t.id
        if t.dtype:
            assert t.dtype in DTYPES, t.id
    for tid, tr in TRAITS.items():
        for d in tr.get("resist", []) + tr.get("vuln", []):
            assert d in DTYPES, tid


def test_art_fits_portrait_box():
    for key, lines in ART.items():
        for line in lines:
            assert len(line) <= 13, (key, line)


def test_sigils_cover_every_wild_legendary():
    legends = {sid for sid, s in SP.SPECIES.items() if s["rarity"] == "Legendary" and s["floors"]}
    assert {IT.get(i)["summons"] for i, _ in IT.SIGIL_STOCK} == legends


def test_every_ability_has_behaviour():
    from deepbound import abilities as AB
    for aid in ABILITIES:
        assert aid in AB.REGISTRY or aid in AB.HANDLED_BY_FLAGS, aid
    assert set(AB.REGISTRY) <= set(ABILITIES)


def test_loader_rejects_bad_entries():
    import pytest
    from deepbound.datafiles import check, DataError
    with pytest.raises(DataError, match=r"species.toml \[x\]: missing 'hd'"):
        check("species.toml", "x", {"name": "X"}, ("name", "hd"))
    with pytest.raises(DataError, match="unknown field 'colour'"):
        check("species.toml", "x", {"name": "X", "colour": "red"}, ("name",), ("color",))
    with pytest.raises(DataError, match="'ac' should be int"):
        check("species.toml", "x", {"ac": "12"}, (), ("ac",), {"ac": int})


def test_learnset_typo_is_reported():
    import pytest
    from deepbound.species import _parse_learnset
    from deepbound.datafiles import DataError
    with pytest.raises(DataError, match="bad learnset chunk 'bite'"):
        _parse_learnset("wolf", "1:quick_strike bite")


def test_unknown_technique_flag_is_rejected():
    import pytest
    from deepbound import techniques as TQ
    from deepbound.datafiles import DataError
    with pytest.raises(DataError, match="unknown flag 'aera'"):
        TQ._add("typo_tech", dict(name="Typo", kind="save", stat="INT", flags=["aera"]))
    assert "typo_tech" not in TQ.TECHS


def test_every_flag_is_used_by_the_engine():
    import glob
    import os
    from deepbound import techniques as TQ
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "deepbound")
    data = os.path.join(here, "techniques.py")         # (where the flags are defined, not used)
    code = "".join(open(p, encoding="utf-8").read() for p in glob.glob(os.path.join(here, "**", "*.py"), recursive=True)
                   if os.path.abspath(p) != os.path.abspath(data))
    assert [f for f in TQ.FLAGS if '"%s"' % f not in code] == []


def test_cross_file_validation_finds_nothing_in_the_base_game():
    from deepbound import validate
    assert validate.problems() == []
