"""A stand-in for the curses module that draws into a browser page instead of a terminal.

Only what Deepbound's UI uses is here. The screen is a grid of (character, attribute) cells; refresh()
hands a copy to whoever shows it (webplay.py sends it to the page), and keys and clicks from the page
come back through Screen.feed(). It runs the real UI code unchanged: webplay.py puts this module in
place of curses before the UI is imported.
"""
import threading
import time
from collections import deque


class error(Exception):
    pass


# ---- attributes: a colour pair in bits 8-15, styles above
A_NORMAL = 0
A_CHARTEXT = 0xFF
A_COLOR = 0xFF00
A_BOLD = 1 << 16
A_REVERSE = 1 << 17
A_DIM = 1 << 18
A_UNDERLINE = 1 << 19

COLOR_BLACK, COLOR_RED, COLOR_GREEN, COLOR_YELLOW, COLOR_BLUE, COLOR_MAGENTA, COLOR_CYAN, COLOR_WHITE = range(8)
COLORS = 256
COLOR_PAIRS = 256

# ---- keys (the same numbers as ncurses)
KEY_DOWN, KEY_UP, KEY_LEFT, KEY_RIGHT, KEY_HOME, KEY_BACKSPACE = 258, 259, 260, 261, 262, 263
KEY_NPAGE, KEY_PPAGE, KEY_ENTER, KEY_END = 338, 339, 343, 360
KEY_A1, KEY_A3, KEY_C1, KEY_C3 = 348, 349, 351, 353
KEY_MOUSE, KEY_RESIZE = 409, 410

# ---- mouse buttons (ncurses' layout: five bits per button)
BUTTON1_RELEASED, BUTTON1_PRESSED, BUTTON1_CLICKED = 1, 2, 4
BUTTON3_RELEASED, BUTTON3_PRESSED, BUTTON3_CLICKED = 1 << 10, 2 << 10, 4 << 10
BUTTON4_PRESSED = 2 << 15
BUTTON5_PRESSED = 2 << 20
ALL_MOUSE_EVENTS = (1 << 25) - 1

_pairs = {0: (COLOR_WHITE, -1)}
_mouse = (0, 0, 0, 0, 0)
LINES, COLS = 32, 100


def has_colors():
    return True


def start_color():
    pass


def use_default_colors():
    pass


def init_pair(n, fg, bg):
    _pairs[n] = (fg, bg)


def color_pair(n):
    return (n & 0xFF) << 8


def pair_number(attr):
    return (attr & A_COLOR) >> 8


def pairs():
    return dict(_pairs)


def curs_set(n):
    return 0


def napms(ms):
    time.sleep(ms / 1000.0)


def mousemask(mask):
    return mask, 0


def mouseinterval(ms):
    return 0


def getmouse():
    return _mouse


def update_lines_cols():
    pass


def wrapper(fn, *a, **k):
    raise error("webcurses has no terminal: use webplay.run")


class Screen:
    """The one window. Thread-safe: the game draws and reads keys on its own thread, the page's
    requests feed() keys and read snapshots on others."""

    def __init__(self, rows=32, cols=100, on_refresh=None):
        self.rows, self.cols = rows, cols
        self.cells = self._blank(rows, cols)
        self.inbox = deque()
        self.cond = threading.Condition()
        self.delay = -1                 # getch: -1 waits for a key, 0 doesn't wait, n waits n ms
        self.on_refresh = on_refresh
        self.cues = []                  # sounds and effects asked for since the last refresh ("hit", "crit"...)
        self.new_size = None
        self.waiting = False            # the game is waiting for a key
        self.mood = ""                  # the music to play: "town", "dungeon", "battle", "boss" or "" (none)

    @staticmethod
    def _blank(rows, cols):
        return [[(" ", 0)] * cols for _ in range(rows)]

    # ---- drawing
    def getmaxyx(self):
        return self.rows, self.cols

    def erase(self):
        self.cells = self._blank(self.rows, self.cols)

    clear = erase

    def addstr(self, y, x, text, attr=0):
        if not (0 <= y < self.rows and 0 <= x < self.cols):
            raise error("addstr outside the screen")
        row = self.cells[y]
        for i, ch in enumerate(text):
            if x + i >= self.cols:
                raise error("addstr past the edge")
            row[x + i] = (ch, attr)

    def inch(self, y, x):
        ch, attr = self.cells[y][x]
        return (ord(ch) & A_CHARTEXT) | attr

    def refresh(self):
        if self.on_refresh:
            cues, self.cues = self.cues, []
            self.on_refresh(self.snapshot(), cues)

    def cue(self, name):
        """A sound or effect for the page to play with the next refresh (not part of curses)."""
        if len(self.cues) < 16:
            self.cues.append(name)

    def set_mood(self, mood):
        """The music the page should play (not part of curses)."""
        self.mood = mood

    def snapshot(self):
        """The screen as rows of [text, attribute] runs."""
        out = []
        for row in self.cells:
            runs = []
            for ch, attr in row:
                if runs and runs[-1][1] == attr:
                    runs[-1][0] += ch
                else:
                    runs.append([ch, attr])
            out.append(runs)
        return out

    def keypad(self, flag):
        pass

    # ---- input
    def nodelay(self, flag):
        self.delay = 0 if flag else -1

    def timeout(self, ms):
        self.delay = ms

    def feed(self, item):
        """From the page: a key (a one-character string or a KEY_ number), ("mouse", x, y, button state),
        or ("size", rows, cols)."""
        with self.cond:
            if isinstance(item, tuple) and item[0] == "size":
                self.new_size = item[1:]
                item = KEY_RESIZE
            self.inbox.append(item)
            self.cond.notify_all()

    def _take(self, wait):
        global _mouse
        with self.cond:
            end = None if wait < 0 else time.time() + wait / 1000.0
            self.waiting = True
            try:
                while not self.inbox:
                    left = None if end is None else end - time.time()
                    if left is not None and left <= 0:
                        return None
                    self.cond.wait(left)
            finally:
                self.waiting = False
            item = self.inbox.popleft()
        if isinstance(item, tuple):
            _mouse = (0, item[1], item[2], 0, item[3])
            return KEY_MOUSE
        if item == KEY_RESIZE and self.new_size:
            self.rows, self.cols = self.new_size
            self.new_size = None
            self.cells = self._blank(self.rows, self.cols)
        return item

    def get_wch(self):
        k = self._take(-1)
        return k

    def getch(self):
        k = self._take(self.delay)
        if k is None:
            return -1
        return ord(k) if isinstance(k, str) else k
