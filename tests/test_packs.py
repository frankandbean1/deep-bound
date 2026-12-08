"""Data packs: extra TOML in the mods folder adds to and changes the game's data."""
import os
import shutil
import subprocess
import sys

import pytest

from deepbound import datafiles as DF

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EXAMPLE = os.path.join(ROOT, "examples", "mods", "frostbite")


def write(folder, name, text):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "w") as fh:
        fh.write(text)


def run(mods, code):
    """Run `code` in a fresh Python whose mods folder is `mods`; return (exit code, output)."""
    env = dict(os.environ, DEEPBOUND_MODS_DIR=str(mods), PYTHONPATH=ROOT)
    p = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, cwd=ROOT,
                       timeout=120)
    return p.returncode, p.stdout + p.stderr


def test_packs_merge_into_the_data(tmp_path):
    write(str(tmp_path / "a"), "species.toml", '[ratling]\nhd = 12\nevo = { level = 9 }\n'
                                                '[newt]\nname = "Newt"\n')
    write(str(tmp_path / "b"), "species.toml", '[ratling]\nac = 20\n')
    write(str(tmp_path / "_off"), "species.toml", '[ratling]\nac = 1\n')
    write(str(tmp_path / "c"), "pack.toml", 'name = "Off"\nenabled = false\n')
    write(str(tmp_path / "c"), "species.toml", '[ratling]\nac = 2\n')
    packs = DF.discover(str(tmp_path))
    assert [p["id"] for p in packs] == ["a", "b"]
    base = DF.load("species.toml", packs=[])["ratling"]
    d = DF.load("species.toml", packs=packs)
    r = d["ratling"]
    assert r["hd"] == 12 and r["ac"] == 20 and r["name"] == base["name"]
    assert r["evo"] == dict(base["evo"], level=9)            # tables merge, field by field
    assert d["newt"] == {"name": "Newt"}
    assert DF.where("species.toml", "newt") == "mods/a/species.toml [newt]"


def test_pack_mistakes_are_named(tmp_path):
    write(str(tmp_path / "typo"), "specie.toml", "")
    with pytest.raises(DF.DataError, match="mods/typo/specie.toml: not a data file"):
        DF.discover(str(tmp_path))
    shutil.rmtree(str(tmp_path / "typo"))
    write(str(tmp_path / "meta"), "pack.toml", 'name = "X"\ncolour = "red"\n')
    with pytest.raises(DF.DataError, match="mods/meta/pack.toml .*unknown field 'colour'"):
        DF.discover(str(tmp_path))
    shutil.rmtree(str(tmp_path / "meta"))
    write(str(tmp_path / "broken"), "items.toml", "[x\n")
    packs = DF.discover(str(tmp_path))
    with pytest.raises(DF.DataError, match="mods/broken/items.toml"):
        DF.load("items.toml", packs=packs)


def test_the_example_pack_plays(tmp_path):
    shutil.copytree(EXAMPLE, str(tmp_path / "frostbite"))
    code, out = run(tmp_path, """
import sys
sys.argv = ["x"]
from deepbound.main import check_data
assert check_data()
from deepbound import species as SP, items as IT, dungeon as DG, datafiles as DF
from deepbound.monster import generate
assert [p["name"] for p in DF.PACKS] == ["Frostbite"]
m = generate("rimeferret", 12)
assert "rime_bite" in m.techs and m.evo_ready() == "glacierstoat"
assert "rimeferret" in dict(DG.spawn_table(4))
assert "rime_vessel" in IT.VESSEL_STOCK and "frost_charm" in IT.GEAR_STOCK
print("ok")
""")
    assert code == 0 and "ok" in out, out


def test_a_broken_pack_stops_the_game_with_a_message(tmp_path):
    shutil.copytree(EXAMPLE, str(tmp_path / "frostbite"))
    path = str(tmp_path / "frostbite" / "species.toml")
    with open(path) as fh:
        text = fh.read()
    with open(path, "w") as fh:
        fh.write(text.replace("1:rime_bite,quick_strike 5", "1:rime_bitt,quick_strike 5"))
    code, out = run(tmp_path, "import sys; sys.argv = ['x']\nfrom deepbound.main import main\nmain()")
    assert code == 1
    assert "mods/frostbite/species.toml [rimeferret]: learns unknown technique 'rime_bitt'" in out
    assert "move its folder out of mods/" in out
    with open(path, "w") as fh:
        fh.write(text.replace("hd = 8", "hd = 8\nspeed = 3"))
    code, out = run(tmp_path, "import sys; sys.argv = ['x']\nfrom deepbound.main import main\nmain()")
    assert code == 1 and "mods/frostbite/species.toml [rimeferret]: unknown field 'speed'" in out


def test_a_save_that_needs_a_missing_pack_says_so(game):
    from deepbound import saves
    from deepbound.game import Game
    import json
    d = json.loads(json.dumps(game.save_dict()))
    d["packs"] = ["frostbite"]
    d["player"]["party"][0]["sid"] = "rimeferret"
    d["player"]["inv"]["rime_vessel"] = 2
    with pytest.raises(saves.SaveError) as e:
        Game(game.ui).load_dict(d)
    for part in ("species rimeferret", "item rime_vessel", "data packs: frostbite"):
        assert part in str(e.value)
    assert saves.missing_content(game.save_dict()) == []
