"""Entry point: python -m deepbound  (or python play.py)."""
import os
import sys


def main():
    os.environ.setdefault("ESCDELAY", "25")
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
