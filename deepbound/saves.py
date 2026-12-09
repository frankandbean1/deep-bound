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


def missing_content(d):
    """Species, techniques and items the save uses that this game doesn't have (a data pack it was
    played with is no longer installed)."""
    from . import species as SP, techniques as TQ, items as IT
    miss = set()

    def item(iid):
        try:
            IT.get(iid)
        except KeyError:
            miss.add("item " + iid)

    def mon(m):
        if not isinstance(m, dict):
            return
        if m.get("sid") not in SP.SPECIES:
            miss.add("species %s" % m.get("sid"))
        for t in m.get("techs", []):
            if t not in TQ.TECHS:
                miss.add("technique " + t)
        for slot in ("gear", "weapon", "offhand", "armor"):
            if m.get(slot):
                item(m[slot])
    p = d.get("player", {})
    for k in ("party", "vault", "lost"):
        for m in p.get(k, []):
            mon(m)
    for k in ("inv", "stash"):
        for iid in p.get(k, {}):
            item(iid)
    for e in (d.get("floor") or {}).get("entities", []):
        data = e.get("data", {})
        for k in ("mon", "pack", "captive", "leader", "dragon", "fiend"):
            mon(data.get(k))
        for m in data.get("band", []):
            mon(m)
        for iid in data.get("goods", []):
            item(iid)
        for m in data.get("team", []):
            mon(m)
        if data.get("item"):
            item(data["item"])
    return sorted(miss)


def check_content(d):
    miss = missing_content(d)
    if miss:
        packs = d.get("packs") or []
        raise SaveError("this save uses %s, which this game doesn't have.%s" % (
            ", ".join(miss[:6]) + (" and %d more" % (len(miss) - 6) if len(miss) > 6 else ""),
            " It was played with these data packs: %s." % ", ".join(packs) if packs else ""))


def upgrade(from_version):
    def reg(fn):
        UPGRADES[from_version] = fn
        return fn
    return reg


def migrate(d, path=None):
    """Bring a loaded save dict up to VERSION. The first time a save is upgraded, the file at `path` is
    copied to <path>.v<old version>.bak, in case anything goes wrong. (It's deleted the next time the save
    loads already up to date: see drop_upgrade_backups.)"""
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


def drop_upgrade_backups(path):
    """Delete <path>.vN.bak copies made when the save was upgraded: it has since been saved in the current
    format and loaded fine, so they're no longer needed."""
    import glob
    import os
    for bak in glob.glob(glob.escape(path) + ".v*.bak"):
        try:
            os.remove(bak)
        except OSError:
            pass
