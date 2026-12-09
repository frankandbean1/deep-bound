"""Backing up saves and bringing them back (title screen: Back up or import saves).

A backup is a copy of one save slot, written to a "Deepbound backups" folder in your user folder (easy
to find, unlike the hidden folder the game saves in), named after the binder and the date. Importing
looks for backups there and in your Downloads folder, checks the file is a Deepbound save this game can
read, and copies it into the slot you choose. To move a binder to another computer, copy the backup file
across and import it there.
"""
import datetime
import json
import os
import re

from . import saves


def backup_dir():
    return os.environ.get("DEEPBOUND_BACKUP_DIR") or os.path.join(os.path.expanduser("~"), "Deepbound backups")


def search_dirs():
    """Where import looks: the backups folder, then Downloads."""
    out = [backup_dir()]
    if not os.environ.get("DEEPBOUND_BACKUP_DIR"):
        out.append(os.path.join(os.path.expanduser("~"), "Downloads"))
    return out


def _safe(text):
    return re.sub(r"[^\w\- ]+", "", text).strip()[:30] or "Binder"


def export(slot):
    """Copy save slot `slot` into the backups folder. Returns the new file's path."""
    from . import game as G
    with open(G.slot_path(slot)) as fh:
        d = json.load(fh)
    name = _safe(d.get("player", {}).get("name", "Binder"))
    os.makedirs(backup_dir(), exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H%M")
    path = os.path.join(backup_dir(), "Deepbound - %s - %s.json" % (name, stamp))
    n = 2
    while os.path.exists(path):
        path = os.path.join(backup_dir(), "Deepbound - %s - %s (%d).json" % (name, stamp, n))
        n += 1
    with open(path, "w") as fh:
        json.dump(d, fh)
    return path


def read(path):
    """The save in a file, brought up to date and checked. Raises saves.SaveError (or ValueError) with a
    reason if it isn't a Deepbound save this game can load."""
    try:
        with open(path) as fh:
            d = json.load(fh)
    except (OSError, ValueError) as e:
        raise saves.SaveError("that file can't be read as a save (%s)" % e.__class__.__name__)
    if not isinstance(d, dict) or not isinstance(d.get("player"), dict) or "mode" not in d:
        raise saves.SaveError("that file isn't a Deepbound save")
    d = saves.migrate(d)
    saves.check_content(d)
    return d


def describe(d):
    p = d["player"]
    return "%s, deepest floor %d, %d trips" % (p.get("name", "?"), p.get("deepest", 0), p.get("runs", 0))


def candidates():
    """Backup files that look like Deepbound saves: [(path, one-line label)], newest first."""
    found = []
    for folder in search_dirs():
        try:
            names = os.listdir(folder)
        except OSError:
            continue
        for n in names:
            if not n.lower().endswith(".json") or ("deepbound" not in n.lower() and folder != backup_dir()):
                continue
            path = os.path.join(folder, n)
            try:
                d = read(path)
            except (saves.SaveError, ValueError, KeyError, TypeError):
                continue
            where = "" if folder == backup_dir() else "  {gray}(Downloads){/}"
            found.append((os.path.getmtime(path), path, "%s%s" % (describe(d), where)))
    found.sort(reverse=True)
    return [(path, label) for _, path, label in found]


def import_file(path, slot):
    """Check the save in `path` and write it into save slot `slot`."""
    from . import game as G
    d = read(path)
    os.makedirs(G.SAVE_DIR, exist_ok=True)
    dest = G.slot_path(slot)
    tmp = dest + ".import.tmp"
    with open(tmp, "w") as fh:
        json.dump(d, fh)
    os.replace(tmp, dest)
    return d


OLD_SAVES = "Before the D&D update"


def retire_old_saves():
    """The fresh start: move saves from before the D&D bestiary (and their upgrade backups, and replays
    recorded with the old monsters) into "<backups>/Before the D&D update", so nothing is lost and the
    slots are free. Returns [(binder name, new path)] for the saves moved; [] if there were none."""
    import glob
    import shutil
    from . import game as G, replay as RP
    dest = os.path.join(backup_dir(), OLD_SAVES)
    moved = []

    def move(src, name):
        os.makedirs(dest, exist_ok=True)
        path = os.path.join(dest, name)
        stem, ext = os.path.splitext(name)
        n = 2
        while os.path.exists(path):
            path = os.path.join(dest, "%s (%d)%s" % (stem, n, ext))
            n += 1
        shutil.move(src, path)
        return path
    for slot in range(1, G.SLOTS + 1):
        src = G.slot_path(slot)
        try:
            with open(src) as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            continue
        if not saves.is_retired(d):
            continue
        name = d.get("player", {}).get("name", "Binder") if isinstance(d.get("player"), dict) else "Binder"
        moved.append((name, move(src, "Deepbound - %s - slot %d.json" % (_safe(name), slot))))
        for bak in glob.glob(glob.escape(src) + ".v*.bak"):
            move(bak, "%s - slot %d - %s" % (_safe(name), slot, os.path.basename(bak)))
    rdir = RP.replay_dir()
    try:
        names = sorted(os.listdir(rdir))
    except OSError:
        names = []
    for n in names:
        path = os.path.join(rdir, n)
        try:
            with open(path) as fh:
                old = json.load(fh).get("version", 1) < RP.VERSION
        except (OSError, ValueError, AttributeError):
            continue
        if old:
            os.makedirs(os.path.join(dest, "replays"), exist_ok=True)
            move(path, os.path.join("replays", n))
    return moved
