"""Title screen, character creation and the top-level run loop."""
from .. import species as SP
from .base import LOGO
from .text import INTRO_TEXT, HELP_TEXT


class TitleMixin:
    # ================================================================ title / new game
    def draw_logo(self):
        H, W = self.size()
        y = max(0, H // 2 - 11)
        for i, l in enumerate(LOGO):
            self.put(y + i, max(0, (W - len(l)) // 2), l, self.A("cyan"))
        sub = "Binders of the Undervault"
        self.put(y + 5, (W - len(sub)) // 2, sub, self.A("yellow"))
        tip = "a monster-binding roguelite with d20 dice"
        self.put(y + 6, (W - len(tip)) // 2, tip, self.A("gray"))

    def title_screen(self):
        from ..game import Game
        self.bg_fn = self.draw_logo
        while True:
            opts = ["New game", "Continue", "How to play", "Quit"] if Game.has_save() else \
                ["New game", "How to play", "Quit"]
            self.battle = None
            i = self.choose("Main menu", opts, cancel=False)
            choice = opts[i]
            if choice == "Quit":
                return None
            if choice == "How to play":
                self.dialog("How to play", HELP_TEXT)
                continue
            if choice == "Continue":
                return "continue"
            if Game.has_save() and not self.confirm("Start over? This overwrites your saved game."):
                continue
            return "new"

    def choose_origin(self, name):
        """Pick a path and a background. Returns (path, background)."""
        from ..summoner import PATHS, BACKGROUNDS
        paths, bgs = sorted(PATHS), sorted(BACKGROUNDS)
        while True:
            i = self.choose("Choose your path, %s" % name, [PATHS[k]["name"] for k in paths], cancel=False,
                            desc=lambda i: "%s\n\n{green}%s{/}\n\n{yellow}Power - %s:{/} %s" % (
                                PATHS[paths[i]]["desc"], PATHS[paths[i]]["perks"], PATHS[paths[i]]["power_name"],
                                PATHS[paths[i]]["power_desc"]))
            j = self.choose("Choose your background", [BACKGROUNDS[k]["name"] for k in bgs], cancel=False,
                            desc=lambda j: "%s\n\n{green}%s{/}" % (BACKGROUNDS[bgs[j]]["desc"], BACKGROUNDS[bgs[j]]["perks"]))
            if self.confirm("%s %s, %s?" % (BACKGROUNDS[bgs[j]]["name"], "turned " + PATHS[paths[i]]["name"],
                                            "is that you")):
                return paths[i], bgs[j]

    def choose_difficulty(self, current="normal"):
        from ..modes import DIFFICULTY, DIFF_ORDER
        i = self.choose("How deep is the dark?", ["%s (%s)" % (DIFFICULTY[d]["name"], d) for d in DIFF_ORDER],
                        cancel=False, start=DIFF_ORDER.index(current),
                        desc=lambda i: DIFFICULTY[DIFF_ORDER[i]]["desc"] +
                        "\n\n{gray}You can change this later from the Options screen (O).{/}")
        return DIFF_ORDER[i]

    def choose_talent(self, opts):
        from ..summoner import TALENTS, CAPSTONES, tags
        p = self.game.player

        def label(t):
            tg = tags(t)
            return TALENTS[t]["name"] + ("  {%s}(%s){/}" % ("yellow" if "trade-off" in tg else "cyan", ", ".join(tg))
                                         if tg else "")

        def desc(i):
            s = TALENTS[opts[i]]["desc"]
            if "trade-off" in tags(opts[i]):
                s += "\n\n{yellow}A trade-off: a bigger bonus, with a cost.{/}"
            s += "\n\n{gray}One talent per Binder Rank. Some open at higher ranks; Thessaly retrains them.{/}"
            cap = CAPSTONES.get(p.path)
            if cap and p.rank() < 10:
                s += "\n{gray}At Rank 10: %s.{/}" % TALENTS[cap]["name"]
            return s
        i = self.choose("Binder Rank %d - choose a talent (%d to pick)" % (p.rank(), p.pending_talents()),
                        [label(t) for t in opts], cancel=False, desc=desc)
        return opts[i]

    def new_game_flow(self):
        g = self.game
        name = self.ask_text("What is your name, binder?", "") or "Wren"
        path, background = self.choose_origin(name)
        diff = self.choose_difficulty()
        from ..game import Game
        previews = {sid: Game.make_starter(sid) for sid in SP.STARTERS}
        blurb = {"emberkit": "Fast fire fox. Hits first, hits hard, burns things. Fragile.",
                 "mossling": "Sturdy plant healer. Regenerates, restrains, outlasts. Heals the party between floors.",
                 "pebblet": "Living rock. Huge AC, shrugs off blows, grows into a walking mountain."}
        self.dialog("Old Pell", "So you want to be a binder, eh, %s? Down the well's the Undervault: floor after "
                                "floor of monsters, getting meaner the deeper you go.\n\n"
                                "Every binder needs a first friend. I've got three that need a home." % name)
        while True:
            i = self.choose("Choose your first companion", [SP.get(s)["name"] for s in SP.STARTERS], cancel=False,
                            desc=lambda i: blurb[SP.STARTERS[i]] + "\n\n" + self.mon_brief(previews[SP.STARTERS[i]]))
            sid = SP.STARTERS[i]
            if self.confirm("Take the %s?" % SP.get(sid)["name"]):
                break
        m = g.new_game(name, sid, previews[sid], path=path, background=background)
        g.player.flags["difficulty"] = diff
        self.bg_fn = None
        self.dialog("Old Pell", "A fine %s! It's yours. Name it, if you like." % m.name)
        n = self.ask_text("Name your %s (Enter to skip)" % m.sp["name"], "")
        if n:
            m.nick = n[:16]
        self.dialog("Old Pell", INTRO_TEXT)
        self.log("{yellow}Welcome to Lanternfall.{/} Walk into townsfolk to talk. Press {yellow}?{/} for help.")
        g.save()

    def run(self):
        from ..game import Game
        H, W = self.size()
        if H < 24 or W < 80:
            self.scr.erase()
            self.put(0, 0, "Deepbound needs a terminal of at least 80x24 (yours is %dx%d)." % (W, H))
            self.put(1, 0, "Resize the window and press any key, or press q to quit.")
            self.scr.refresh()
            if self.key() == "q":
                return
        while True:
            choice = self.title_screen()
            if choice is None:
                return
            self.game = Game(self)
            if choice == "continue":
                try:
                    self.game.load()
                    self.bg_fn = None
                    self.log("{yellow}Welcome back, %s.{/}" % self.game.player.name)
                    p = self.game.player
                    if not p.path:
                        self.dialog("Old Pell", "Before you head down again, %s - binders these days walk a path. "
                                                "Tell me who you are." % p.name)
                        self.game.set_origin(*self.choose_origin(p.name))
                        self.game.check_talents()
                        self.game.save()
                except Exception as e:
                    self.game = None
                    self.dialog("Error", "Couldn't load the save: %s" % e)
                    continue
            else:
                self.new_game_flow()
            self.main_loop()
            return
