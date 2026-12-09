"""Save-file versions, and the steps that bring an old save up to date.

When the save format changes:
  1. bump VERSION,
  2. add a function decorated with @upgrade(<the old version>) that turns a save dict of that
     version into one of the next, and
  3. add a test with a save of the old shape to tests/test_saves.py.

Fields that are simply new can usually skip this: Player and Monster.from_dict keep their
constructor defaults for anything a save doesn't have. Write an upgrade when a field is renamed,
removed, or changes meaning.

Saves from before FRESH_START can't be brought up to date at all: their monsters were the original
bestiary, which the D&D creatures replaced. The game moves them to the backups folder (see
backup.retire_old_saves) and starts fresh.
"""
import shutil

VERSION = 3
FRESH_START = 3         # the D&D bestiary: older saves are backed up, not upgraded

UPGRADES = {}


class SaveError(Exception):
    pass


class RetiredSave(SaveError):
    """A save from before the fresh start."""


def is_retired(d):
    return isinstance(d, dict) and d.get("version", 1) < FRESH_START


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
        for k in ("mon", "pack", "captive", "leader", "dragon", "fiend", "impostor"):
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
    if v < FRESH_START:
        raise RetiredSave("this save is from before Deepbound's monsters became D&D creatures, so it can't be "
                          "played in this version (it is kept, not deleted)")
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
