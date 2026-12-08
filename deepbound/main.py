"""Entry point: python -m deepbound  (or python play.py)."""
import os
import sys


def check_data():
    """Load the game's data and any data packs. Print what is wrong and return False if the game
    can't start."""
    from .datafiles import DataError, active, mods_dir
    packs = []
    try:
        packs = active()
        import importlib
        importlib.import_module("deepbound.game")      # loads every data file
        from . import validate
        problems = validate.problems() if packs else []
    except DataError as e:
        problems = [str(e)]
    if not problems:
        return True
    print("Deepbound can't start: there is a problem with its data.\n")
    for p in problems[:25]:
        print("  " + p)
    if len(problems) > 25:
        print("  ... and %d more" % (len(problems) - 25))
    from . import datafiles
    names = [p["id"] for p in (datafiles.PACKS or packs)]
    if names or any(p.startswith("mods/") for p in problems):
        print("\nData packs in %s: %s" % (mods_dir(), ", ".join(names) or "(none loaded)"))
        print("To play without a pack, move its folder out of mods/ or rename it to start with _.")
    return False


def main():
    os.environ.setdefault("ESCDELAY", "25")
    if not check_data():
        sys.exit(1)
    try:
        import curses
    except ImportError:
        print("Deepbound needs the 'curses' module.")
        if sys.platform.startswith("win"):
            print("On Windows, install it with:  pip install windows-curses")
        sys.exit(1)
    if "--bot" in sys.argv:
        from .botplay import run_bot
        run_bot(sys.argv)
        return
    from .ui import CursesUI

    def _run(scr):
        ui = CursesUI(scr)
        if "--replay" in sys.argv:
            i = sys.argv.index("--replay")
            if i + 1 < len(sys.argv):
                ui.watch_replay(sys.argv[i + 1])
                return
        ui.run()

    try:
        curses.wrapper(_run)
    except KeyboardInterrupt:
        pass
    print("Thanks for playing Deepbound. Your progress is saved at ~/.deepbound/save.json")


if __name__ == "__main__":
    main()
