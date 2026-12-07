"""Loads the game's content from the TOML files in deepbound/data/.

Every loader checks its entries as it reads them, so a typo in a data file stops the game at
start-up with the file, the entry and the field, instead of surfacing mid-run. Checks that
need several files at once (a species learning a technique that doesn't exist, say) are in
tests/test_data.py.
"""
import os
import tomllib

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


class DataError(ValueError):
    pass


def load(name):
    path = os.path.join(DATA_DIR, name)
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        raise DataError("%s: %s" % (name, e)) from None


def check(fname, entry_id, entry, required=(), optional=(), types=None):
    """Raise DataError if the entry is missing a required field, has a field that is neither
    required nor optional, or has a field of the wrong type. types maps field -> type or tuple
    of types."""
    where = "%s [%s]" % (fname, entry_id)
    if not isinstance(entry, dict):
        raise DataError("%s: expected a table" % where)
    for k in required:
        if k not in entry:
            raise DataError("%s: missing '%s'" % (where, k))
    allowed = set(required) | set(optional)
    for k, v in entry.items():
        if k not in allowed:
            raise DataError("%s: unknown field '%s'" % (where, k))
        if types and k in types and not isinstance(v, types[k]):
            want = types[k]
            want = " or ".join(t.__name__ for t in want) if isinstance(want, tuple) else want.__name__
            raise DataError("%s: '%s' should be %s, not %r" % (where, k, want, v))
