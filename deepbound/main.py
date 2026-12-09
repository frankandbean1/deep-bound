"""Entry point: python -m deepbound  (or python play.py). Add --web to play in a web browser.

The built app (tools/build_app.py) opens in the browser unless given --terminal."""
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


def use_utf8():
    """Draw the screen the same way however the game was started. Python run normally switches a plain
    "C" locale to UTF-8 by itself; a built app (tools/build_app.py) doesn't, and curses then draws with
    escape codes some terminals get wrong."""
    import locale
    try:
        locale.setlocale(locale.LC_ALL, "")
    except locale.Error:
        pass
    if os.name == "nt" or locale.nl_langinfo(locale.CODESET).upper().replace("-", "") == "UTF8":
        return
    for name in ("C.UTF-8", "en_US.UTF-8", "UTF-8"):
        try:
            locale.setlocale(locale.LC_CTYPE, name)
            return
        except locale.Error:
            pass


def self_test():
    """--self-test: load everything, check curses imports and play a few hundred bot moves, with no
    window and nothing saved. Used to check a built app works (tools/build_app.py --check)."""
    import tempfile
    os.environ["DEEPBOUND_SAVE_DIR"] = tempfile.mkdtemp(prefix="deepbound-selftest-")
    if not check_data():
        sys.exit(1)
    import importlib
    importlib.import_module("curses")                  # (a built app must include it)
    importlib.import_module("deepbound.webplay")       # (and the play-in-a-browser server)
    from .game import Game
    from .bot import BotUI
    from . import bot
    g = Game(BotUI(False))
    g.ui.game = g
    g.new_game("Test", "pseudodragon")
    for _ in range(600):
        (bot.bot_town if g.mode == "town" else bot.bot_step)(g)
    print("Deepbound self-test OK (reached floor %d)" % g.player.deepest)


def wants_web(argv):
    """Play in the browser? Asked for with --web; and the built app opens there by default (it can't
    know it has a decent terminal), unless --terminal, --bot or --replay says otherwise."""
    if "--web" in argv:
        return True
    others = ("--terminal", "--bot", "--replay", "--self-test")
    return bool(getattr(sys, "frozen", False)) and not any(a in argv for a in others)


def main():
    os.environ.setdefault("ESCDELAY", "25")
    if "--self-test" in sys.argv:
        return self_test()
    use_utf8()
    if not check_data():
        sys.exit(1)
    if wants_web(sys.argv):
        from . import webplay
        webplay.run(sys.argv)
        return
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
    from .game import SAVE_DIR
    print("Thanks for playing Deepbound. Your progress is saved in %s" % SAVE_DIR)


if __name__ == "__main__":
    main()
