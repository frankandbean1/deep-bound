"""Playing in a browser: the game runs behind a small local web server (python play.py --web)."""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))      # (never through a proxy)


def screen_text(frame):
    return "\n".join("".join(text for text, _ in row) for row in frame["rows"])


class WebGame:
    def __init__(self):
        env = dict(os.environ, DEEPBOUND_SAVE_DIR=tempfile.mkdtemp(prefix="deepbound-web-"),
                   PYTHONUNBUFFERED="1")
        self.proc = subprocess.Popen([sys.executable, "-X", "faulthandler", "play.py", "--web", "--no-browser"],
                                     cwd=ROOT, env=env,
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.out = ""
        end = time.time() + 30
        while time.time() < end:
            line = self.proc.stdout.readline()
            self.out += line
            m = re.search(r"(http://127\.0\.0\.1:\d+)/\?t=(\S+)", line)
            if m:
                self.base, self.token = m.groups()
                self.v = 0
                return
            if not line and self.proc.poll() is not None:
                break
        try:
            self.proc.wait(5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        raise AssertionError("the web server didn't start (exit code %s):\n%s" % (
            self.proc.returncode, self.out + self.proc.stdout.read()))

    def get(self, path):
        with OPENER.open(self.base + path, timeout=30) as r:
            return r.read().decode()

    def frame(self, wait_for=None, timeout=10):
        end = time.time() + timeout
        while True:
            d = json.loads(self.get("/screen?t=%s&v=%d" % (self.token, self.v)))
            self.v = d["v"]
            if wait_for is None or d["done"] or (d["rows"] and wait_for in screen_text(d)):
                return d
            if time.time() > end:
                raise AssertionError("never showed %r:\n%s" % (wait_for, screen_text(d)))

    def send(self, *events):
        req = urllib.request.Request("%s/input?t=%s" % (self.base, self.token), method="POST",
                                     data=json.dumps({"events": list(events)}).encode())
        OPENER.open(req, timeout=10).read()

    def close(self):
        self.proc.kill()
        self.proc.wait()


@pytest.fixture
def web():
    w = WebGame()
    yield w
    w.close()


def zone_of(frame, word):
    for y, row in enumerate(frame["rows"]):
        line = "".join(t for t, _ in row)
        if word in line:
            return line.index(word), y
    raise AssertionError(word)


def test_the_browser_game_shows_the_title_and_answers_keys_and_clicks(web):
    assert "<title>Deepbound</title>" in web.get("/?t=" + web.token)
    web.send({"size": [30, 100]})
    f = web.frame("Main menu")
    assert f["size"] == [30, 100]
    assert any(attr for row in f["rows"] for _, attr in row)        # (drawn in colour)
    web.send({"mouse": list(zone_of(f, "How to play")) + ["left"]})
    web.frame("[more...]")                                          # the help, a few pages long
    for _ in range(8):
        web.send({"mouse": [0, 0, "left"]})                         # (a click turns the page too)
    f = web.frame("Main menu")
    web.send({"mouse": list(zone_of(f, "Quit")) + ["left"]})       # (by name: the menu's order can change)
    end = time.time() + 30
    f = web.frame()
    while not f["done"]:
        assert time.time() < end, "the game didn't quit:\n" + screen_text(f)
        f = web.frame(timeout=5)
    assert f["error"] is None
    web.proc.wait(10)
    assert "Thanks for playing" in web.proc.stdout.read()


def test_the_browser_game_needs_its_secret_link(web):
    for path in ("/", "/screen?v=0", "/?t=wrong"):
        with pytest.raises(urllib.error.HTTPError) as e:
            web.get(path)
        assert e.value.code == 403
    req = urllib.request.Request(web.base + "/input?t=nope", method="POST", data=b'{"events": [{"key": "q"}]}')
    with pytest.raises(urllib.error.HTTPError):
        OPENER.open(req, timeout=10)


def test_page_events_become_curses_input():
    from deepbound import webcurses as WC
    from deepbound.webplay import translate
    assert translate({"key": "ArrowUp"}) == WC.KEY_UP
    assert translate({"key": "Enter"}) == "\n" and translate({"key": "x"}) == "x"
    assert translate({"key": "Shift"}) is None
    assert translate({"mouse": [3, 4, "left"]}) == ("mouse", 3, 4, WC.BUTTON1_PRESSED)
    assert translate({"size": [10, 10]}) == ("size", 24, 80)          # never smaller than the game needs
    s = WC.Screen(24, 80)
    s.addstr(1, 2, "hi", WC.A_BOLD)
    assert s.snapshot()[1][:2] == [["  ", 0], ["hi", WC.A_BOLD]]
    with pytest.raises(WC.error):
        s.addstr(0, 79, "too long")
    s.feed(("mouse", 5, 6, WC.BUTTON1_PRESSED))
    s.feed(("size", 30, 90))
    assert s.get_wch() == WC.KEY_MOUSE and WC.getmouse()[1:3] == (5, 6)
    assert s.get_wch() == WC.KEY_RESIZE and s.getmaxyx() == (30, 90)
    s.nodelay(True)
    assert s.getch() == -1


def test_the_server_starts_without_looking_up_the_computers_name(monkeypatch):
    """(On a Mac that lookup can hang for half a minute before the game starts.)"""
    import socket
    from deepbound import webplay

    def no(*a):
        raise AssertionError("looked up the computer's name")
    monkeypatch.setattr(socket, "getfqdn", no)
    s = webplay.Server(("127.0.0.1", 0), webplay.make_handler(None))
    s.server_close()


def test_the_web_server_never_loads_the_real_curses():
    """It must run where curses isn't installed (Windows without windows-curses)."""
    code = ("import sys; sys.modules['curses'] = None; sys.modules['_curses'] = None\n"
            "from deepbound import webplay; webplay.install()\n"
            "from deepbound.ui import CursesUI\n"
            "from deepbound import webcurses\n"
            "ui = CursesUI(webcurses.Screen())\n"
            "print('ok', ui.themed)")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=60,
                         env=dict(os.environ, DEEPBOUND_SAVE_DIR=tempfile.mkdtemp()))
    assert out.stdout.strip() == "ok True", out.stderr


def test_colour_blind_colours_swap_in_and_the_page_knows_them():
    from deepbound import theme
    plain, cb = theme.colors(False), theme.colors(True)
    assert plain["red"] != cb["red"] and plain["green"] != cb["green"] and plain["white"] == cb["white"]
    pal = theme.palette()
    assert all(n in pal for n, _ in cb.values()) and all(n in pal for n, _ in plain.values())
    # (the two sets use different colour numbers, so one palette serves both)
    assert not ({n for n, _ in theme.COLORBLIND.values()} & {n for n, _ in theme.THEME.values()})


def test_the_page_has_text_size_buttons():
    from deepbound.webpage import PAGE
    assert 'id="zminus"' in PAGE and 'id="zplus"' in PAGE and "deepbound-scale" in PAGE


def test_options_hide_what_cant_matter_in_the_browser():
    code = ("from deepbound import webplay; webplay.install()\n"
            "from deepbound.ui import CursesUI\n"
            "from deepbound import webcurses\n"
            "ui = CursesUI(webcurses.Screen())\n"
            "print(sorted(k for k in ('speed', 'compact', 'mouse', 'plain_lines', 'classic_colors', 'colorblind')"
            " if ui.option_applies(k)))")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=60,
                         env=dict(os.environ, DEEPBOUND_SAVE_DIR=tempfile.mkdtemp()))
    assert out.stdout.strip() == "['colorblind', 'compact', 'speed']", out.stderr


def test_battle_messages_become_sound_cues_and_reach_the_page():
    from deepbound.ui.battle_ui import message_cue
    assert message_cue("  {yellow}CRITICAL HIT!{/} Ratling takes 12 piercing damage.") == "crit"
    assert message_cue("  Ratling takes {red}7 fire{/} damage.") == "hit"
    assert message_cue("  Miss!") == "miss"
    assert message_cue("Ratling faints!") == "faint"
    assert message_cue("Emberkit uses Fire Bolt!") == "dice"
    assert message_cue("Go, Emberkit!") is None
    from deepbound import webcurses as WC
    from deepbound.webplay import Session
    s = Session()
    s.screen.cue("hit")
    s.screen.cue("crit")
    s.screen.refresh()
    frame = s.wait_frame(0, timeout=1)
    assert frame["cues"] == ["hit", "crit"]
    assert s.wait_frame(frame["v"], timeout=0.1)["cues"] == []        # (each cue is sent once)
    assert isinstance(WC.Screen().cues, list)
