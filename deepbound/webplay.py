"""Play in a web browser:  python -m deepbound --web  (or python play.py --web)

Runs the game on this computer and shows it in a browser tab: a small web server on 127.0.0.1 (only
this computer can reach it) serves the page, sends it the screen whenever it changes, and passes keys
and clicks back. The game itself is the same code as in a terminal, drawn through webcurses.py.
Nothing needs installing, not even windows-curses.

Closing the tab doesn't stop the game straight away (a reload picks it back up); the program ends a
minute or two after the last tab closes, or when you quit from the game. Like closing a terminal
window, that keeps what the game last saved: it saves on every floor and whenever you're in town.
"""
import json
import secrets
import socketserver
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import webcurses
from .webpage import PAGE
from .theme import palette, BACKGROUND, HIGHLIGHT, THEME

PALETTE = {str(n): shade for n, shade in palette().items()}

ABANDONED = 120         # seconds with no page asking for the screen before the program ends


class Session:
    def __init__(self):
        self.token = secrets.token_urlsafe(16)
        self.cond = threading.Condition()
        self.version = 0
        self.frame = None
        self.done = False
        self.error = None
        self.seen = time.time()         # when a page last asked for the screen
        self.cues = []                  # sounds and effects not yet sent to a page
        self.screen = webcurses.Screen(on_refresh=self.publish)

    def publish(self, rows, cues=()):
        with self.cond:
            self.version += 1
            self.frame = rows
            self.cues.extend(cues)
            del self.cues[:-24]                 # (a page that fell behind skips old sounds)
            self.cond.notify_all()

    def finish(self, error=None):
        with self.cond:
            self.done, self.error = True, error
            self.version += 1
            self.cond.notify_all()

    def wait_frame(self, after, timeout=20):
        """The screen once it's newer than version `after` (or as it is, after `timeout` seconds)."""
        self.seen = time.time()
        with self.cond:
            self.cond.wait_for(lambda: self.version > after, timeout)
            pairs = {str(k): v for k, v in webcurses.pairs().items()}
            cues, self.cues = self.cues, []
            return dict(v=self.version, rows=self.frame, pairs=pairs, palette=PALETTE, done=self.done,
                        error=self.error, size=[self.screen.rows, self.screen.cols], cues=cues,
                        mood=self.screen.mood)


KEYS = {"ArrowUp": webcurses.KEY_UP, "ArrowDown": webcurses.KEY_DOWN, "ArrowLeft": webcurses.KEY_LEFT,
        "ArrowRight": webcurses.KEY_RIGHT, "Home": webcurses.KEY_HOME, "End": webcurses.KEY_END,
        "PageUp": webcurses.KEY_PPAGE, "PageDown": webcurses.KEY_NPAGE, "Enter": "\n", "Escape": "\x1b",
        "Backspace": "\x7f", "Tab": "\t"}

BUTTONS = {"left": webcurses.BUTTON1_PRESSED, "right": webcurses.BUTTON3_PRESSED,
           "wheelup": webcurses.BUTTON4_PRESSED, "wheeldown": webcurses.BUTTON5_PRESSED}


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def server_bind(self):
        # HTTPServer looks up this computer's network name here, which on a Mac can hang for half a
        # minute or more. It's only ever 127.0.0.1.
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = "127.0.0.1", self.server_address[1]


def make_handler(session):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def reply(self, code, body, ctype="application/json"):
            data = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def allowed(self, q):
            return secrets.compare_digest(q.get("t", [""])[0], session.token)

        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            if not self.allowed(q):
                return self.reply(403, "This page only opens from the link Deepbound gave you.", "text/plain")
            if u.path == "/":
                page = PAGE.replace("--bg: #101218; --fg: #d6d6d6;",
                                    "--bg: %s; --fg: %s;" % (BACKGROUND, THEME["white"][1]))
                page = page.replace("--c0: #101218;", "--c0: %s;" % BACKGROUND)
                page = page.replace("--c7: #d6d6d6;", "--c7: %s;" % THEME["white"][1])
                page = page.replace("--b7: #ffffff;", "--b7: %s;" % HIGHLIGHT)
                return self.reply(200, page, "text/html")
            if u.path == "/screen":
                after = int(q.get("v", ["0"])[0] or 0)
                return self.reply(200, json.dumps(session.wait_frame(after)))
            self.reply(404, "not found", "text/plain")

        def do_POST(self):
            u = urlparse(self.path)
            if not self.allowed(parse_qs(u.query)) or u.path != "/input":
                return self.reply(403, "no", "text/plain")
            try:
                n = int(self.headers.get("Content-Length", 0))
                d = json.loads(self.rfile.read(min(n, 65536)) or b"{}")
                for item in d.get("events", [])[:50]:
                    ev = translate(item)
                    if ev is not None:
                        session.screen.feed(ev)
            except (ValueError, TypeError, KeyError):
                return self.reply(400, "bad input", "text/plain")
            self.reply(200, "{}")
    return Handler


def translate(item):
    """A page event as webcurses input: {"key": KeyboardEvent.key}, {"mouse": [x, y, button]} or
    {"size": [rows, cols]}."""
    if "key" in item:
        k = str(item["key"])
        if k in KEYS:
            return KEYS[k]
        return k if len(k) == 1 else None
    if "mouse" in item:
        x, y, b = item["mouse"]
        return ("mouse", int(x), int(y), BUTTONS[b]) if b in BUTTONS else None
    if "size" in item:
        rows, cols = (int(v) for v in item["size"])
        return ("size", max(24, min(rows, 200)), max(80, min(cols, 400)))
    return None


def play(session):
    """The game, on its own thread, with webcurses standing in for curses."""
    try:
        from .ui import CursesUI
        CursesUI(session.screen).run()
        session.finish()
    except Exception as e:                  # shown on the page, and printed here
        import traceback
        traceback.print_exc()
        session.finish("%s: %s" % (type(e).__name__, e))


def install():
    """Put webcurses where the UI looks for curses. Must happen before deepbound.ui is imported."""
    sys.modules["curses"] = webcurses


def run(argv=(), open_browser=True, port=0):
    install()
    session = Session()
    server = Server(("127.0.0.1", port), make_handler(session))
    url = "http://127.0.0.1:%d/?t=%s" % (server.server_address[1], session.token)
    print("Deepbound is running in your web browser. If no tab opened, copy this link into it:\n\n"
          "  %s\n\nKeep this window open while you play. Closing it stops the game." % url, flush=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    game = threading.Thread(target=play, args=(session,), daemon=True)
    game.start()
    if open_browser and "--no-browser" not in argv:
        webbrowser.open(url)
    try:
        while game.is_alive():
            game.join(1)
            if time.time() - session.seen > ABANDONED and session.screen.waiting:
                print("The game's tab has been closed for a while, so Deepbound has stopped.")
                break
        time.sleep(0.5)                     # (let the page hear that the game is over)
    except KeyboardInterrupt:
        pass
    server.shutdown()
    from .game import SAVE_DIR
    print("Thanks for playing Deepbound. Your progress is saved in %s" % SAVE_DIR)
    return session


if __name__ == "__main__":
    run(sys.argv)
