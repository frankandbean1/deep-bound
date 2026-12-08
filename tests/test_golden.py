"""Seeded battle logs must not change unless you mean them to.

If this fails after an intended rules change, look at what changed with
    python3 tools/golden.py diff
and, if it is all as intended, accept it with
    python3 tools/golden.py update
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import golden  # noqa: E402


def test_battle_logs_unchanged():
    cur, old = golden.current_digests(), golden.stored_digests()
    changed = sorted(k for k in cur.keys() | old.keys() if cur.get(k) != old.get(k))
    assert not changed, "%d seeded battles changed (run tools/golden.py diff): %s" % (
        len(changed), ", ".join(changed[:10]))
