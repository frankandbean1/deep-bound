"""Run replays.

A replay holds the saved game as it stood when a run began, the random number generator's state at
that moment, the run's starting choices, and every key pressed until the run ended. Playing it back
loads that game into a throwaway copy (which never saves), restores the random state, starts the same
run and feeds the keys back in, so every roll comes out the same.

Two things are not plain keys:
  - Auto-explore and travel-to-stairs stop when any key is pressed, which depends on timing. The
    recording keeps the step they stopped at instead ("~stop:N").
  - Save and quit in the middle of a run is left out. The save keeps the random state and the keys so
    far, so the recording carries on when the game is continued.

When a run ends, its state (floor, position, gold, party) is stored with the recording, and playback
checks that it reaches the same state.
"""
import datetime
import json
import os
import time

from .core import RNG

VERSION = 2              # 2: the D&D bestiary (older replays can't play back; see backup.py)
KEEP = 20                # replays kept on disk; older ones are deleted


class ReplayOver(BaseException):
    """Raised by the UI when a replay runs out of keys or the viewer stops it. A BaseException, so
    no `except Exception` in the game swallows it."""


def replay_dir():
    from . import game
    return os.path.join(game.SAVE_DIR, "replays")


# ---------------------------------------------------------------- random state as JSON
def rng_state():
    v, internal, gauss = RNG.getstate()
    return [v, list(internal), gauss]


def set_rng(s):
    RNG.setstate((s[0], tuple(s[1]), s[2]))


# ---------------------------------------------------------------- recording
def begin(game, args):
    """A new recording for a run about to start. Call before the run touches the random state."""
    if game.replaying or not getattr(game.ui, "records_keys", False):
        return None
    snap = json.loads(json.dumps(game.save_dict()))     # a copy: the live game keeps changing
    snap["run"] = {}
    snap.pop("rng", None)
    settings = dict(getattr(game.ui, "settings", None) or {})
    return dict(version=VERSION, game=snap, rng=rng_state(), args=args, settings=settings, keys=[],
                started=time.strftime("%Y-%m-%d %H:%M"), name=game.player.name)


def recording(game):
    if game is None or game.replaying or not game.run:
        return None
    return game.run.get("replay")


def record(game, k):
    rec = recording(game)
    if rec is not None:
        rec["keys"].append(k)


def unrecord_since(game, n):
    """Drop keys recorded after the first n (used for save-and-quit)."""
    rec = recording(game)
    if rec is not None:
        del rec["keys"][n:]


def key_count(game):
    rec = recording(game)
    return len(rec["keys"]) if rec is not None else 0


def fingerprint(game):
    p = game.player
    fp = dict(floor=game.floor_no, pos=list(game.pos), gold=p.gold, run_gold=p.run_gold,
              party=[[m.sid, m.level, m.xp, m.hp] for m in p.party], inv=sorted(p.inv.items()))
    return json.loads(json.dumps(fp))


def finish(game, outcome):
    """The run is over: write the recording out, or, when watching one, check it came out the same."""
    rec = game.run.pop("replay", None) if game.run else None
    if game.replaying:
        game.replay_result = fingerprint(game) == game.replay_expect
        return None
    if rec is None:
        return None
    rec["end"] = fingerprint(game)
    rec["outcome"] = dict(result=outcome, floor=game.floor_no, start=rec["args"].get("start_floor", 1),
                          daily=rec["args"].get("daily"), challenges=rec["args"].get("challenges", []))
    try:
        d = replay_dir()
        os.makedirs(d, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")     # sorts oldest to newest
        path = os.path.join(d, "%s-run%d.json" % (stamp, game.player.runs))
        with open(path, "w") as fh:
            json.dump(rec, fh)
        prune(d)
        return path
    except OSError:
        return None


def prune(d, keep=KEEP):
    files = sorted(f for f in os.listdir(d) if f.endswith(".json"))
    for f in files[:-keep] if len(files) > keep else []:
        try:
            os.remove(os.path.join(d, f))
        except OSError:
            pass


# ---------------------------------------------------------------- playback
def listing():
    """[(path, label)] for the saved replays, newest first."""
    d = replay_dir()
    try:
        files = sorted((f for f in os.listdir(d) if f.endswith(".json")), reverse=True)
    except OSError:
        return []
    out = []
    for f in files:
        path = os.path.join(d, f)
        try:
            with open(path) as fh:
                rec = json.load(fh)
        except (OSError, ValueError):
            continue
        if not isinstance(rec, dict) or rec.get("version", 1) != VERSION:
            continue                    # (recorded by another version: its dice wouldn't play back the same)
        out.append((path, label(rec)))
    return out


def label(rec):
    o = rec.get("outcome", {})
    how = {"safe": "came home from floor %d", "wipe": "fell on floor %d"}.get(o.get("result"), "ended on floor %d")
    what = ("Daily Delve %s" % o["daily"]) if o.get("daily") else "from floor %d" % o.get("start", 1)
    return "%s  %s  %s, %s (%d keys)" % (rec.get("started", "?"), rec.get("name", "?"), what,
                                          how % o.get("floor", 0), len(rec.get("keys", [])))


def load(path):
    with open(path) as fh:
        rec = json.load(fh)
    if rec.get("version", 1) > VERSION:
        raise ValueError("this replay is from a newer version of Deepbound")
    if rec.get("version", 1) < VERSION:
        raise ValueError("this replay is from before Deepbound's monsters became D&D creatures")
    return rec


def prepare(game, rec):
    """Load a recording's starting point into `game` (a fresh Game) and start its run."""
    game.replaying = True
    game.replay_expect = rec.get("end")
    game.replay_result = None
    game.load_dict(json.loads(json.dumps(rec["game"])))
    set_rng(rec["rng"])
    a = rec["args"]
    game.start_run(a.get("start_floor", 1), challenges=a.get("challenges", ()), daily=a.get("daily"))
