"""Player preferences that outlive a run: kept in settings.json next to the save file."""
import json
import os

SPEEDS = ("slow", "normal", "fast")

DEFAULTS = {
    "speed": "normal",   # battle speed: slow (one message at a time), normal, fast (no pauses)
    "compact": False,    # battle log without the dice arithmetic
    "mouse": True,       # clicks choose menu options and walk the map
    "plain_lines": False,  # draw boxes with +-| even where the terminal could show solid lines
    "classic_colors": False,  # the terminal's own bright colours instead of the dim dungeon theme
    "colorblind": False,      # colour-blind-friendly colours (theme.COLORBLIND)
    "big_tiles": False,       # dungeon tiles two columns wide: a squarer, closer map
}


def path():
    from . import game
    return os.path.join(game.SAVE_DIR, "settings.json")


def load():
    out = dict(DEFAULTS)
    try:
        with open(path()) as fh:
            d = json.load(fh)
        if "speed" not in d and d.get("fast"):
            d["speed"] = "fast"             # (the old on/off "fast battle text" setting)
        out.update({k: type(DEFAULTS[k])(v) for k, v in d.items() if k in DEFAULTS})
        if out["speed"] not in SPEEDS:
            out["speed"] = DEFAULTS["speed"]
    except (OSError, ValueError, TypeError):
        pass
    return out


def save(s):
    try:
        os.makedirs(os.path.dirname(path()), exist_ok=True)
        with open(path(), "w") as fh:
            json.dump({k: s[k] for k in DEFAULTS if k in s}, fh, indent=1)
    except OSError:
        pass
