"""What does this terminal's curses support? Run in a real terminal (CI runs it on Windows):

    python tools/term_probe.py            # (or: ... --out report.txt)

Reports the number of colours, whether the dungeon theme's colour pairs can be set up, whether the
box-drawing, block and dot characters survive a write and read-back, and whether the mouse can be
turned on. Prints one line per check, after the screen is restored.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

CHARS = "┌─┐│▓█░·●○▶"


def probe(scr):
    import curses
    from deepbound.theme import THEME
    out = ["platform: %s" % sys.platform, "curses: %s" % getattr(curses, "version", b"?")]
    out.append("has_colors: %s" % curses.has_colors())
    curses.start_color()
    try:
        curses.use_default_colors()
        bg = -1
        out.append("use_default_colors: ok")
    except curses.error as e:
        bg = curses.COLOR_BLACK
        out.append("use_default_colors: failed (%s)" % e)
    out.append("COLORS: %d  COLOR_PAIRS: %d" % (curses.COLORS, curses.COLOR_PAIRS))
    out.append("can_change_color: %s" % curses.can_change_color())
    themed = curses.COLORS >= 256
    out.append("dungeon theme used: %s" % ("yes" if themed else "no (classic colours: needs 256)"))
    if themed:
        bad = []
        for i, (name, (n, _)) in enumerate(THEME.items(), start=20):
            try:
                curses.init_pair(i, n, bg)
            except curses.error:
                bad.append(name)
        out.append("theme pairs: %s" % ("all set up" if not bad else "failed for " + ", ".join(bad)))
    ok, back, unread = [], [], 0
    for i, ch in enumerate(CHARS):
        try:
            scr.addstr(0, i * 2, ch)
            got = scr.inch(0, i * 2) & 0xFFFF
            unread += got == 0              # (ncurses can't read a wide character back; PDCurses can)
            ok.append(got in (0, ord(ch)))
            back.append("%s=%s" % (ch, "ok" if got == ord(ch) else ("written" if got == 0 else "U+%04X" % got)))
        except curses.error as e:
            ok.append(False)
            back.append("%s=error(%s)" % (ch, e))
    verdict = "PROBLEM" if not all(ok) else ("written without errors (this curses can't read them back to "
                                              "check)" if unread else "all survive")
    out.append("characters: %s" % verdict)
    out.append("  " + " ".join(back))
    try:
        avail, _ = curses.mousemask(curses.ALL_MOUSE_EVENTS)
        out.append("mouse: %s" % ("on" if avail else "not available"))
    except Exception as e:
        out.append("mouse: error (%s)" % e)
    return out


def main():
    """With --out FILE, the report goes to that file (for running in a console of its own: curses can't
    start when the output is redirected, as it is in CI)."""
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    try:
        import curses
        from deepbound.main import use_utf8
        use_utf8()
        lines = curses.wrapper(probe)
        code = 0
    except Exception as e:
        lines, code = ["curses could not start here: %s: %s" % (type(e).__name__, e)], 1
    text = "\n".join(lines)
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    else:
        print(text)
    return code


if __name__ == "__main__":
    sys.exit(main())
