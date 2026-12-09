"""Starting a game, saving and loading."""
import json
import os

from .. import forge as FG
from .. import game as G           # (the package: its save folder can be changed from outside)
from .. import replay as RP
from .. import dungeon as DG
from .. import quests as QS
from .. import saves
from ..datafiles import active as active_packs
from ..monster import generate
from ..player import Player


class SetupMixin:
    # ================================================================ setup / persistence
    @staticmethod
    def make_starter(sid):
        """A starter is a fair roll: grade C or better, no flaw traits."""
        for _ in range(200):
            m = generate(sid, 4, gleaming=False)
            if m.grade() in ("C", "B", "A") and not any(t in m.traits for t in (
                    "docile", "slothful", "sickly", "clumsy", "cowardly", "frail", "runt", "brittle", "hexed")):
                return m
        return m

    def new_game(self, name, starter_sid, mon=None, path="", background=""):
        from ..town import Town
        p = Player(name)
        m = mon or self.make_starter(starter_sid)
        p.party.append(m)
        p.dex(starter_sid).update(seen=True, bound=True)
        p.add_item("clay_vessel", 6)
        p.add_item("healing_draught", 4)
        p.add_item("revival_feather", 1)
        p.add_item("honey_bait", 2)
        self.player = p
        self.set_origin(path, background)
        QS.refresh_offers(self)
        self.town = Town(self)
        self.enter_town()
        return m

    def set_origin(self, path, background):
        """Choose the summoner's path and background, and hand out their starting kits."""
        from ..summoner import PATHS, BACKGROUNDS
        p = self.player
        p.path, p.background = path, background
        for d in (PATHS.get(path), BACKGROUNDS.get(background)):
            if d:
                for iid, n in d.get("kit", {}).items():
                    p.add_item(iid, n)
                p.gold += d.get("gold", 0)

    def talent_offer(self):
        from ..summoner import offered
        return offered(self.player)

    def check_talents(self):
        """Offer a talent for each Binder Rank gained since the last pick."""
        from ..summoner import TALENTS, capstone
        p = self.player
        cap = capstone(p)
        if cap and not p.flags.get("capstone"):
            p.flags["capstone"] = cap
            self.ui.dialog("Capstone", "{yellow}Binder Rank %d!{/} Your path reaches its peak.\n\n"
                                       "{cyan}%s{/}: %s" % (p.rank(), TALENTS[cap]["name"], TALENTS[cap]["desc"]))
        while p.pending_talents() > 0:
            opts = self.talent_offer()
            if not opts:
                return
            t = self.controller.choose_talent(opts)
            if t not in opts:
                return
            p.talents.append(t)
            self.ui.log("{yellow}Talent learned: %s{/} - %s" % (TALENTS[t]["name"], TALENTS[t]["desc"]))

    def save_dict(self):
        d = dict(version=saves.VERSION, player=self.player.to_dict(), mode=self.mode, floor_no=self.floor_no,
                 pos=self.pos, run=self.run, floor=self.floor.to_dict() if self.floor else None,
                 packs=[pk["id"] for pk in active_packs()])
        d["forged"] = FG.save_part(d)        # one-of-a-kind gear anything in the save refers to
        d["forge_next"] = FG.peek()           # (new pieces carry on numbering from here)
        if self.mode == "dungeon":
            d["rng"] = RP.rng_state()       # so a continued run (and its replay) rolls the same dice
        return d

    def save(self):
        if self.replaying:
            return
        os.makedirs(G.SAVE_DIR, exist_ok=True)
        d = self.save_dict()
        path = G.slot_path(self.slot)
        tmp = "%s.%d.tmp" % (path, os.getpid())
        with open(tmp, "w") as fh:
            json.dump(d, fh)
        os.replace(tmp, path)

    @staticmethod
    def has_save(slot=None):
        """Is there a saved game (in this slot, or in any)?"""
        return any(os.path.exists(G.slot_path(n)) for n in ([slot] if slot else range(1, G.SLOTS + 1)))

    @staticmethod
    def delete_save(slot):
        os.remove(G.slot_path(slot))

    def load(self, slot=None):
        self.slot = slot or self.slot
        path = G.slot_path(self.slot)
        with open(path) as fh:
            d = json.load(fh)
        current = d.get("version", 1) == saves.VERSION
        self.load_dict(saves.migrate(d, path))
        if current:
            saves.drop_upgrade_backups(path)

    def load_dict(self, d):
        from ..town import Town
        d = saves.migrate(d)
        FG.register(d.get("forged"))
        if d.get("forge_next"):
            top = max([int(i[1:], 16) for i in (d.get("forged") or {}) if FG.is_forged(i)] + [0])
            FG.resume(max(int(d["forge_next"]), top + 1))
        saves.check_content(d)
        self.player = Player.from_dict(d["player"])
        self.mode = d["mode"]
        self.floor_no = d["floor_no"]
        self.pos = tuple(d["pos"])
        self.run = d["run"]
        self.floor = DG.Floor.from_dict(d["floor"]) if d.get("floor") else None
        if self.floor:
            self.floor.clear_the_way()
        self.town = Town(self)
        if self.mode == "town":
            self.enter_town()
        else:
            if d.get("rng"):
                RP.set_rng(d["rng"])
            self.update_fov()
