"""Title screen, character creation and the top-level run loop."""
import os

from .. import replay as RP, species as SP
from .base import LOGO
from .text import INTRO_TEXT, HELP_TEXT, CREDITS_TEXT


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
        self.logo_bottom = y + 6                # (menus open below this: see choose)
        from ..datafiles import active
        packs = active()
        if packs:
            s = "data packs: %s" % ", ".join(pk["name"] for pk in packs)
            s = s if len(s) < W - 2 else s[:W - 5] + "..."
            self.put(H - 2, max(0, (W - len(s)) // 2), s, self.A("magenta"))

    def title_screen(self):
        """Returns ("new", slot), ("continue", slot) or None to quit."""
        from ..game import Game
        self.bg_fn = self.draw_logo
        self.music("title")
        self.fresh_start()
        while True:
            opts = ["New game", "Continue", "How to play", "Quit"] if Game.has_save() else \
                ["New game", "How to play", "Quit"]
            replays = RP.listing()
            if replays:
                opts.insert(-1, "Watch a replay")
            if Game.has_save():
                opts.insert(-1, "Delete a saved game")
            opts.insert(-1, "Back up or import saves")
            opts.insert(-1, "Credits")
            self.battle = None
            i = self.choose("Main menu", opts, cancel=False)
            choice = opts[i]
            if choice == "Quit":
                return None
            if choice == "How to play":
                self.dialog("How to play", HELP_TEXT)
                continue
            if choice == "Credits":
                self.dialog("Credits", CREDITS_TEXT)
                continue
            if choice == "Watch a replay":
                j = self.choose("Watch which run? (newest first)", [lbl for _, lbl in replays],
                                desc=lambda j: "Plays the run back key by key with the same dice.\n\n"
                                               "While it plays: space pauses, + and - change the speed, "
                                               "q stops.")
                if j is not None:
                    self.watch_replay(replays[j][0])
                    self.bg_fn = self.draw_logo
                continue
            if choice == "Continue":
                slot = self.choose_slot("Continue which game?", filled=True)
                if slot:
                    return "continue", slot
                continue
            if choice == "Back up or import saves":
                self.backup_menu()
                continue
            if choice == "Delete a saved game":
                slot = self.choose_slot("Delete which game?", filled=True, ask_if_one=True)
                if slot and self.confirm("Delete the game in slot %d for good? It can't be brought back." % slot):
                    Game.delete_save(slot)
                continue
            slot = self.choose_slot("Start the new game in which slot?")
            if slot and (not Game.has_save(slot) or self.confirm(
                    "Start over in slot %d? This overwrites the game saved there." % slot)):
                return "new", slot

    def fresh_start(self):
        """Saves from before the D&D bestiary can't be played any more: move them to the backups folder
        (once; nothing is deleted) and say where they went."""
        from .. import backup as BK
        try:
            moved = BK.retire_old_saves()
        except OSError as e:
            self.dialog("A fresh start", "{red}Couldn't move the old saves aside:{/} %s" % e)
            return
        if not moved:
            return
        names = [n for n, _ in moved]
        names = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        self.dialog("A fresh start", (
            "Deepbound's monsters are now creatures from Dungeons & Dragons, so games saved before this "
            "update can't be continued. Nothing has been deleted: {yellow}%s{/} %s kept safe in\n\n"
            "{yellow}%s{/}\n\nwith any old replays. Start a new game to meet the new bestiary.") % (
                names, "is" if len(moved) == 1 else "are", os.path.dirname(moved[0][1])))

    def backup_menu(self):
        """Back up a slot to the backups folder, or import a backup into a slot."""
        from .. import backup as BK
        from ..game import Game
        while True:
            opts = (["Back up a saved game"] if Game.has_save() else []) + ["Import a saved game", "Back"]

            def desc(i):
                if opts[i].startswith("Back up"):
                    return ("Copies a saved game into the {yellow}Deepbound backups{/} folder in your user folder:\n"
                            "%s\n\nTo move a binder to another computer, copy that file across (a USB stick, "
                            "email, a cloud drive) and import it there." % BK.backup_dir())
                if opts[i].startswith("Import"):
                    return ("Brings a backup into one of your save slots. The game looks for backups in the "
                            "{yellow}Deepbound backups{/} folder and in your {yellow}Downloads{/} folder.")
                return ""
            i = self.choose("Back up or import saves", opts, desc=desc)
            if i is None or opts[i] == "Back":
                return
            if opts[i].startswith("Back up"):
                slot = self.choose_slot("Back up which game?", filled=True, ask_if_one=True)
                if slot:
                    try:
                        path = BK.export(slot)
                        self.dialog("Backed up", "Saved a copy to:\n\n{yellow}%s{/}" % path)
                    except OSError as e:
                        self.dialog("Back up", "{red}Couldn't write the backup:{/} %s" % e)
                continue
            found = BK.candidates()
            if not found:
                self.dialog("Import", "No backups found. Put the backup file in the {yellow}Deepbound backups{/} "
                                      "folder in your user folder (or in Downloads), then try again:\n\n%s"
                            % BK.backup_dir())
                continue
            j = self.choose("Import which backup?", [label for _, label in found],
                            desc=lambda j: "{gray}%s{/}" % found[j][0])
            if j is None:
                continue
            slot = self.choose_slot("Put it in which slot?")
            if not slot or (Game.has_save(slot) and not self.confirm(
                    "Replace the game in slot %d with this backup?" % slot)):
                continue
            try:
                d = BK.import_file(found[j][0], slot)
                self.dialog("Imported", "%s is in slot %d. Choose {yellow}Continue{/} to play." % (
                    d["player"].get("name", "The binder"), slot))
            except Exception as e:
                self.dialog("Import", "{red}That backup can't be used:{/} %s" % e)

    def choose_slot(self, title, filled=False, ask_if_one=False):
        """Pick a save slot. filled: only slots with a game in them (with just one, it's picked without
        asking unless ask_if_one). Otherwise every slot, starting on the first empty one."""
        from .. import game as G
        slots = [n for n in range(1, G.SLOTS + 1) if not filled or G.Game.has_save(n)]
        if not slots:
            return None
        if filled and len(slots) == 1 and not ask_if_one:
            return slots[0]
        info = {n: G.slot_summary(n) for n in slots}
        if filled:      # start on the game played most recently
            start = slots.index(max(slots, key=lambda n: os.path.getmtime(G.slot_path(n))))
        else:
            start = next((i for i, n in enumerate(slots) if info[n] is None), 0)
        j = self.choose(title, ["Slot %d: %s" % (n, info[n] or "{gray}empty{/}") for n in slots], start=start)
        return None if j is None else slots[j]

    def watch_replay(self, path):
        """Play a recorded run back in a throwaway game that never saves."""
        from ..game import Game
        from .. import settings as SETTINGS
        try:
            rec = RP.load(path)
        except (OSError, ValueError) as e:
            self.dialog("Replay", "Couldn't read that replay: %s" % e)
            return
        keep = (self.game, self.settings, list(self.msgs), self.bg_fn)
        g = Game(self)
        self.game, self.bg_fn = g, None
        self.settings = dict(SETTINGS.DEFAULTS, **rec.get("settings", {}))
        self.msgs.clear()
        self.replay_keys = list(rec["keys"])
        stopped, failed = False, None
        try:
            RP.prepare(g, rec)
            self.main_loop()
        except RP.ReplayOver:
            stopped = bool(self.replay_keys)
        except Exception as e:                  # e.g. it needs a data pack that isn't installed
            failed = str(e)
        finally:
            self.replay_keys = None
            self.battle = None
        from ..datafiles import active
        packs, now = rec["game"].get("packs") or [], [pk["id"] for pk in active()]
        if failed:
            end = "{red}This replay can't be played:{/} %s" % failed
        elif g.replay_result is True:
            end = "The run played out exactly as recorded."
        elif g.replay_result is False:
            end = "{red}The replay drifted from the recorded run{/} (%s)." % (
                "it was recorded with data packs %s, and these are loaded now: %s" % (
                    ", ".join(packs) or "(none)", ", ".join(now) or "(none)") if packs != now
                else "it was probably made by another version")
        elif stopped:
            end = "You stopped the replay."
        else:
            end = "The recording ends here: the run was still going when it was last saved."
        self.dialog("End of replay", end)
        self.game, self.settings, self.bg_fn = keep[0], keep[1], keep[3]
        self.msgs.clear()
        self.msgs.extend(keep[2])

    BACK_NOTE = "\n\n{gray}Esc goes back a step.{/}"

    def choose_path(self, name, start=0, cancel=False):
        """Pick a path: its index in sorted(PATHS), or None (Esc, when cancel)."""
        from ..summoner import PATHS
        paths = sorted(PATHS)
        return self.choose("Choose your path, %s" % name, [PATHS[k]["name"] for k in paths], cancel=cancel,
                           start=start, desc=lambda i: "%s\n\n{green}%s{/}\n\n{yellow}Power - %s:{/} %s%s" % (
                               PATHS[paths[i]]["desc"], PATHS[paths[i]]["perks"], PATHS[paths[i]]["power_name"],
                               PATHS[paths[i]]["power_desc"], self.BACK_NOTE if cancel else ""))

    def choose_background(self, start=0, cancel=False):
        from ..summoner import BACKGROUNDS
        bgs = sorted(BACKGROUNDS)
        return self.choose("Choose your background", [BACKGROUNDS[k]["name"] for k in bgs], cancel=cancel,
                           start=start, desc=lambda j: "%s\n\n{green}%s{/}%s" % (
                               BACKGROUNDS[bgs[j]]["desc"], BACKGROUNDS[bgs[j]]["perks"],
                               self.BACK_NOTE if cancel else ""))

    def choose_origin(self, name):
        """Pick a path and a background (an old save that has neither). Returns (path, background)."""
        from ..summoner import PATHS, BACKGROUNDS
        i = j = 0
        while True:
            i = self.choose_path(name, i)
            j = self.choose_background(j, cancel=True)
            if j is not None:
                return sorted(PATHS)[i], sorted(BACKGROUNDS)[j]
            j = 0

    def choose_difficulty(self, current="normal", cancel=False):
        from ..modes import DIFFICULTY, DIFF_ORDER
        i = self.choose("How deep is the dark?", ["%s (%s)" % (DIFFICULTY[d]["name"], d) for d in DIFF_ORDER],
                        cancel=cancel, start=DIFF_ORDER.index(current),
                        desc=lambda i: DIFFICULTY[DIFF_ORDER[i]]["desc"] +
                        "\n\n{gray}You can change this later from the Options screen (O).{/}" +
                        (self.BACK_NOTE if cancel else ""))
        return None if i is None else DIFF_ORDER[i]

    RULES_ORDER = ["nuzlocke", "classic"]

    def choose_rules(self, current="nuzlocke", cancel=False):
        from ..modes import RULES
        order = self.RULES_ORDER
        i = self.choose("When a monster falls...", ["%s%s" % (RULES[r]["name"], "  (recommended)" if r == "nuzlocke"
                                                              else "") for r in order], cancel=cancel,
                        start=order.index(current),
                        desc=lambda i: RULES[order[i]]["desc"] + "\n\n{gray}This can't be changed later.{/}" +
                        (self.BACK_NOTE if cancel else ""))
        return None if i is None else order[i]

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

    STARTER_BLURB = {
        "pseudodragon": "A familiar: a cat-sized dragon with a sleepy sting. Shrugs off magic, and helps you bind.",
        "homunculus": "An alchemist's creation: tiny, fragile and fiercely loyal. Puts foes to sleep and gathers "
                      "remedies on the way.",
        "warrior_infantry": "A hired sellsword in a chain shirt, with a spear. Wears any armour and weapon you find, "
                            "and rises through the ranks.",
        "animated_flying_sword": "A haunted blade that fights on its own. Quick, sharp and hard to hit; it grows "
                                 "into a whole suit of animated armour.",
        "wolf": "A loyal hound. Fast, hunts in packs, knocks foes down, and grows into a dire wolf.",
        "skeleton": "A risen servant. Tireless and fearless, shrugs off poison, and carries a sword. An ember core "
                    "sets it alight."}
    SUGGEST = {"scholar": "pseudodragon", "herbalist": "homunculus", "merchant": "warrior_infantry",
               "trapper": "wolf", "gravetender": "skeleton"}

    def new_game_flow(self):
        """A new binder, one step at a time: Esc goes back a step (keeping what you chose), and back past
        the first step returns to the title. Returns False if the player went back to the title."""
        from ..game import Game
        from ..summoner import PATHS, BACKGROUNDS
        g = self.game
        st = dict(first=0, name="", path=0, bg=0, diff="normal", rules="nuzlocke", starter=None)
        previews = {sid: Game.make_starter(sid) for sid in SP.STARTERS}

        def step_first():
            i = self.choose("Have you played Deepbound before?",
                            ["No, it's my first time", "Yes, I know how it works"], start=st["first"],
                            desc=lambda i: ("Short tips will guide you through your first trip down: what to "
                                            "press, and when. Battles also show plain results instead of every "
                                            "dice roll. You can change both in Options (press O)."
                                            if i == 0 else "No tips. You can turn them on in Options (press O).")
                            + "\n\n{gray}Esc goes back to the title.{/}")
            if i is not None:
                st["first"] = i
            return i is not None

        def step_name():
            n = self.ask_text("What is your name, binder?", st["name"], cancel=True)
            if n is not None:
                st["name"] = n or "Wren"
            return n is not None

        def step_path():
            i = self.choose_path(st["name"], st["path"], cancel=True)
            if i is not None:
                st["path"] = i
            return i is not None

        def step_bg():
            j = self.choose_background(st["bg"], cancel=True)
            if j is not None:
                st["bg"] = j
            return j is not None

        def step_diff():
            d = self.choose_difficulty(st["diff"], cancel=True)
            if d is not None:
                st["diff"] = d
            return d is not None

        def step_rules():
            r = self.choose_rules(st["rules"], cancel=True)
            if r is not None:
                st["rules"] = r
            return r is not None

        def step_starter():
            bg = sorted(BACKGROUNDS)[st["bg"]]
            suggest = self.SUGGEST.get(bg, "animated_flying_sword")
            if st["starter"] is None:
                self.dialog("Old Pell", "So you want to be a binder, eh, %s? Down the well's the Undervault: floor "
                                        "after floor of monsters, getting meaner the deeper you go.\n\n"
                                        "Every binder needs a first companion. I've a few here that need a home."
                            % st["name"])
            cur = st["starter"] or suggest
            i = self.choose("Choose your first companion", [SP.get(s)["name"] for s in SP.STARTERS],
                            start=SP.STARTERS.index(cur) if cur in SP.STARTERS else 0,
                            desc=lambda i: self.STARTER_BLURB.get(SP.STARTERS[i], "") +
                            ("  {gray}(Suits your background.){/}" if SP.STARTERS[i] == suggest else "")
                            + "\n\n" + self.mon_brief(previews[SP.STARTERS[i]]) + self.BACK_NOTE)
            if i is not None:
                st["starter"] = SP.STARTERS[i]
            return i is not None

        def step_confirm():
            from ..modes import DIFFICULTY, RULES
            path, bg = sorted(PATHS)[st["path"]], sorted(BACKGROUNDS)[st["bg"]]
            summary = ("{yellow}%s{/}, %s turned %s.\nDifficulty: %s.   When a monster falls: %s.\n"
                       "First companion: {cyan}%s{/}." % (
                           st["name"], BACKGROUNDS[bg]["name"], PATHS[path]["name"], DIFFICULTY[st["diff"]]["name"],
                           RULES[st["rules"]]["name"], SP.get(st["starter"])["name"]))
            i = self.choose("Is that you?", ["Begin", "Go back"], desc=lambda i: summary + self.BACK_NOTE)
            return i == 0

        steps = [step_first, step_name, step_path, step_bg, step_diff, step_rules, step_starter, step_confirm]
        k = 0
        while k < len(steps):
            if steps[k]():
                k += 1
            elif k == 0:
                return False
            else:
                k -= 1
        first = st["first"] == 0
        if first and not self.settings["compact"]:
            self.toggle("compact")
        sid = st["starter"]
        m = g.new_game(st["name"], sid, previews[sid], path=sorted(PATHS)[st["path"]],
                       background=sorted(BACKGROUNDS)[st["bg"]])
        g.player.flags["difficulty"] = st["diff"]
        g.player.flags["rules"] = st["rules"]
        g.player.flags["tips"] = first
        self.bg_fn = None
        self.dialog("Old Pell", "A fine %s! It's yours. Name it, if you like." % m.name)
        n = self.ask_text("Name your %s (Enter to skip)" % m.sp["name"], "")
        if n:
            m.nick = n[:16]
        self.dialog("Old Pell", INTRO_TEXT)
        self.log("{yellow}Welcome to Lanternfall.{/} Walk into townsfolk to talk. Press {yellow}?{/} for help.")
        g.save()
        return True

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
            choice, slot = choice
            self.game = Game(self)
            self.game.slot = slot
            if choice == "continue":
                try:
                    self.game.load(slot)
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
            elif not self.new_game_flow():
                self.game = None
                continue
            if self.main_loop() != "title":
                return
            self.game = None
