"""Save-file versions, and the steps that bring an old save up to date.

When the save format changes:
  1. bump VERSION,
  2. add a function decorated with @upgrade(<the old version>) that turns a save dict of that
     version into one of the next, and
  3. add a test with a save of the old shape to tests/test_saves.py.

Fields that are simply new can usually skip this: Player and Monster.from_dict keep their
constructor defaults for anything a save doesn't have. Write an upgrade when a field is renamed,
removed, or changes meaning.
"""
import shutil

VERSION = 2

UPGRADES = {}


class SaveError(Exception):
    pass


def upgrade(from_version):
    def reg(fn):
        UPGRADES[from_version] = fn
        return fn
    return reg


def migrate(d, path=None):
    """Bring a loaded save dict up to VERSION. The first time a save is upgraded, the file at `path` is
    copied to <path>.v<old version>.bak, in case anything goes wrong."""
    v = d.get("version", 1)
    if v > VERSION:
        raise SaveError("this save is from a newer version of Deepbound (save format %d, this game reads up to %d)"
                        % (v, VERSION))
    if v < VERSION and path:
        shutil.copyfile(path, "%s.v%d.bak" % (path, v))
    while v < VERSION:
        d = UPGRADES[v](d)
        v += 1
        d["version"] = v
    return d


@upgrade(1)
def _hazard_tiles(d):
    """Version 1 covers every save before versions were checked. Floors from before hazard terrain
    have no layout, and drew harmless decoration as "~", which now means impassable water or lava."""
    f = d.get("floor")
    if f and "layout" not in f:
        f["tiles"] = [row.replace("~", "'") for row in f["tiles"]]
        f["layout"] = "halls"
        f.setdefault("mods", [])
    return d
