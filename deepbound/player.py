"""The summoner: party, vault, inventory, bestiary, quests, progress."""
from .core import PARTY_MAX
from .monster import Monster
from . import items as IT


class Player:
    def __init__(self, name="Binder"):
        self.name = name
        self.gold = 150             # banked in town (safe)
        self.run_gold = 0           # carried in the dungeon (lost on a wipe)
        self.inv = {}
        self.stash = {}
        self.keyitems = []
        self.party = []
        self.vault = []
        self.lost = []
        self.bestiary = {}          # sid -> dict(seen, bound, gseen, gbound, defeated)
        self.quests = []            # active quests
        self.offers = []            # quest board offers
        self.done_quests = 0
        self.waystones = []         # attuned floors
        self.deepest = 0
        self.runs = 0
        self.wipes = 0
        self.victories = 0
        self.bosses = []            # boss floors beaten (ever)
        self.flags = {}
        self.loadouts = {}      # slot ("1".."3") -> list of monster uids
        self.stats = dict(bound=0, defeated=0, gleam_bound=0, rivals=0, chests=0, steps=0)

    # -------------------------------------------------------------- monsters
    def first_healthy(self):
        for m in self.party:
            if m.hp > 0:
                return m
        return None

    def alive_count(self):
        return sum(1 for m in self.party if m.hp > 0)

    def add_monster(self, m):
        if len(self.party) < PARTY_MAX:
            self.party.append(m)
            return "party"
        self.vault.append(m)
        return "vault"

    def all_monsters(self):
        return self.party + self.vault

    def heal_all(self, include_vault=True):
        for m in self.party + (self.vault if include_vault else []):
            m.restore()

    # -------------------------------------------------------------- items
    def count(self, iid):
        if IT.get(iid)["kind"] == "keyitem":
            return 1 if iid in self.keyitems else 0
        return self.inv.get(iid, 0)

    def add_item(self, iid, n=1):
        if IT.get(iid)["kind"] == "keyitem":
            if iid not in self.keyitems:
                self.keyitems.append(iid)
            return
        self.inv[iid] = self.inv.get(iid, 0) + n

    def take_item(self, iid, n=1):
        if self.inv.get(iid, 0) < n:
            return False
        self.inv[iid] -= n
        if self.inv[iid] <= 0:
            del self.inv[iid]
        return True

    def has_key(self, iid):
        return iid in self.keyitems

    # -------------------------------------------------------------- bestiary / rank
    def dex(self, sid):
        return self.bestiary.setdefault(sid, dict(seen=False, bound=False, gseen=False, gbound=False, defeated=0))

    def bound_species(self):
        return sum(1 for v in self.bestiary.values() if v.get("bound"))

    def seen_species(self):
        return sum(1 for v in self.bestiary.values() if v.get("seen"))

    def rank(self):
        return min(10, 1 + self.bound_species() // 3)

    def rank_title(self):
        titles = ["Novice", "Apprentice", "Chalkhand", "Circle-Drawer", "Sealwright", "Binder",
                  "Warden", "Master Binder", "Grand Binder", "Binder-Sovereign"]
        return titles[self.rank() - 1]

    def total_gold(self):
        return self.gold + self.run_gold

    # -------------------------------------------------------------- persistence
    def to_dict(self):
        return dict(
            name=self.name, gold=self.gold, run_gold=self.run_gold, inv=self.inv, stash=self.stash,
            keyitems=self.keyitems, party=[m.to_dict() for m in self.party],
            vault=[m.to_dict() for m in self.vault], lost=[m.to_dict() for m in self.lost],
            bestiary=self.bestiary, quests=self.quests, offers=self.offers, done_quests=self.done_quests,
            waystones=self.waystones, deepest=self.deepest, runs=self.runs, wipes=self.wipes,
            victories=self.victories, bosses=self.bosses, flags=self.flags, stats=self.stats,
            loadouts=self.loadouts,
        )

    # ------------------------------------------------------------------ loadouts
    def save_loadout(self, slot):
        self.loadouts[str(slot)] = [m.uid for m in self.party]

    def loadout_members(self, slot):
        by_uid = {m.uid: m for m in self.party + self.vault}
        uids = self.loadouts.get(str(slot), [])
        return [by_uid[u] for u in uids if u in by_uid], sum(1 for u in uids if u not in by_uid)

    def apply_loadout(self, slot):
        """Swap the saved team in, sending the rest of the party to the vault. Returns how many
        saved members are gone (released or lost on a wipe), or None if there's nothing to load."""
        chosen, missing = self.loadout_members(slot)
        chosen = chosen[:PARTY_MAX]
        if not chosen:
            return None
        leaving = [m for m in self.party if m not in chosen]
        self.vault = [m for m in self.vault if m not in chosen] + leaving
        self.party = chosen
        return missing

    @classmethod
    def from_dict(cls, d):
        p = cls(d.get("name", "Binder"))
        for k, v in d.items():
            if k in ("party", "vault", "lost"):
                setattr(p, k, [Monster.from_dict(x) for x in v])
            else:
                setattr(p, k, v)
        return p
