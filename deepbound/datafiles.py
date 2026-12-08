"""Loads the game's content from the TOML files in deepbound/data/, plus any data packs.

Every loader checks its entries as it reads them, so a typo in a data file stops the game at
start-up with the file, the entry and the field, instead of surfacing mid-run. Checks that
need several files at once (a species learning a technique that doesn't exist, say) are in
validate.py, run at start-up when data packs are loaded and by the test suite.

Data packs
----------
A data pack is a folder in the mods folder (~/.deepbound/mods, or $DEEPBOUND_MODS_DIR) holding any
of the game's data files: species.toml, techniques.toml, items.toml, traits.toml, summoner.toml,
and optionally a pack.toml (name, description, author, version, enabled). Its entries are merged
into the game's: a new id adds an entry; an existing id changes only the fields the pack gives
(tables merge, anything else is replaced). Packs load in folder-name order; a folder whose name
starts with "_" or "." is skipped, as is one whose pack.toml says enabled = false.
"""
import os
import tomllib

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
DATA_FILES = ("species.toml", "techniques.toml", "items.toml", "traits.toml", "summoner.toml")


class DataError(ValueError):
    pass


def mods_dir():
    save = os.environ.get("DEEPBOUND_SAVE_DIR") or os.path.join(os.path.expanduser("~"), ".deepbound")
    return os.environ.get("DEEPBOUND_MODS_DIR") or os.path.join(save, "mods")


def _read(path, label):
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        raise DataError("%s: %s" % (label, e)) from None


_META = dict(name=str, description=str, author=str, version=str, enabled=bool)


def discover(folder=None):
    """The data packs in `folder` (default: the mods folder), in load order."""
    folder = folder or mods_dir()
    if not os.path.isdir(folder):
        return []
    packs = []
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if name.startswith((".", "_")) or not os.path.isdir(path):
            continue
        meta = dict(id=name, name=name, description="", author="", version="", dir=path, files=[])
        for f in sorted(os.listdir(path)):
            label = "mods/%s/%s" % (name, f)
            if f == "pack.toml":
                d = _read(os.path.join(path, f), label)
                check(label, "pack", d, (), tuple(_META), _META)
                meta.update(d)
            elif f in DATA_FILES:
                meta["files"].append(f)
            elif f.endswith(".toml"):
                raise DataError("%s: not a data file this game reads (it reads %s and pack.toml)"
                                % (label, ", ".join(DATA_FILES)))
        if meta.get("enabled", True):
            packs.append(meta)
    return packs


PACKS = None        # the packs in use, found the first time data is loaded
ORIGIN = {}         # (data file, entry id) -> the pack file that added or changed it


def _merge(base, extra, fname, label, prefix=""):
    for k, v in extra.items():
        if prefix.count(".") < 1:
            ORIGIN[(fname, prefix + k)] = label
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v, fname, label, prefix + k + ".")
        else:
            base[k] = v


def active():
    """The data packs in use."""
    global PACKS
    if PACKS is None:
        PACKS = []              # (stays empty if discovery fails, so the error is reported once)
        PACKS = discover()
    return PACKS


def load(name, packs=None):
    """A data file, with every data pack's version of it merged in."""
    d = _read(os.path.join(DATA_DIR, name), name)
    for pk in active() if packs is None else packs:
        if name in pk["files"]:
            label = "mods/%s/%s" % (pk["id"], name)
            _merge(d, _read(os.path.join(pk["dir"], name), label), name, label)
    return d


def where(fname, entry_id):
    """How to name an entry in an error message: the pack file it came from, if it came from one."""
    return "%s [%s]" % (ORIGIN.get((fname, entry_id), fname), entry_id)


def check(fname, entry_id, entry, required=(), optional=(), types=None):
    """Raise DataError if the entry is missing a required field, has a field that is neither
    required nor optional, or has a field of the wrong type. types maps field -> type or tuple
    of types."""
    at = where(fname, entry_id)
    if not isinstance(entry, dict):
        raise DataError("%s: expected a table" % at)
    for k in required:
        if k not in entry:
            raise DataError("%s: missing '%s'" % (at, k))
    allowed = set(required) | set(optional)
    for k, v in entry.items():
        if k not in allowed:
            raise DataError("%s: unknown field '%s'" % (at, k))
        if types and k in types and not isinstance(v, types[k]):
            want = types[k]
            want = " or ".join(t.__name__ for t in want) if isinstance(want, tuple) else want.__name__
            raise DataError("%s: '%s' should be %s, not %r" % (at, k, want, v))
