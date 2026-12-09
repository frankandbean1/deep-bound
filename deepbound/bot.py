"""A headless auto-player used for testing: plays the whole game without a screen."""
from collections import deque

from .core import RNG, strip_markup
from . import items as IT
from . import species as SP
from . import quests as QS
from . import modes as MD


class BotUI:
    def __init__(self, verbose=False):
        self.verbose = verbose
        self.game = None
        self.lines = 0

    def out(self, t):
        self.lines += 1
        if self.verbose:
            print(strip_markup(t))

    # generic
    def log(self, t):
        self.out(t)

    def dialog(self, who, t):
        self.out("[%s] %s" % (who, t))

    def choose(self, title, options, desc=None, cancel=True):
        if title == "Make camp":
            return 0                            # (the bot rests to heal)
        if desc:
            for i in range(len(options)):
                desc(i)
        return RNG.randrange(len(options)) if options else None

    def pick(self, title, rows, detail, hint=""):
        """A list with details (shops): headless UIs ask it as a plain menu."""
        return self.choose(title, rows, desc=lambda i: "\n".join(detail(i)))

    def confirm(self, text):
        if text.startswith("Your team is badly hurt"):
            return True                         # (the bot makes its own call on when to go home)
        if text.startswith("With its leader beaten"):       # a band survivor offering its sword
            p = self.game.player
            hired = sum(1 for m in p.party + p.vault if m.wage)
            return hired < 2 and p.gold > 800 and RNG.random() < 0.5
        if "Attune to the" in text:
            return False                        # (keeps the piece it's attuned to)
        if text.startswith("Challenge Champion"):
            return False                        # (the bot doesn't take on Champions)
        if text.startswith("Your party is full"):
            return False                        # (it sorts its party at the Menagerie instead)
        if text.startswith(("Climb back up", "Return to Lanternfall through the waystone")):
            return bool(getattr(self.game, "bot_home", False))   # only when it chose to head home
        return RNG.random() < 0.85

    def ask_text(self, prompt, default=""):
        return "" if RNG.random() < 0.8 else "Bot%d" % RNG.randint(1, 99)

    def choose_monster(self, title, mons, cancel=True, compare=None):
        return RNG.randrange(len(mons)) if mons else None

    def choose_tech(self, title, opts, m, prices=None):
        return 0

    def menagerie(self):
        p = self.game.player
        # put the healthiest, strongest six in the party (hit points count too, as in tools/bosssim.py)
        allm = p.party + p.vault
        allm.sort(key=lambda m: (m.hp > 0, m.power() + m.max_hp), reverse=True)
        p.party, p.vault = allm[:6], allm[6:]

    def gear_menu(self):
        pass

    def choose_talent(self, opts):
        return RNG.choice(opts)

    def victory(self, first, guardian=""):
        self.out("VICTORY")

    # battle
    def battle_start(self, b):
        pass

    def battle_end(self, b):
        pass

    def battle_msg(self, b, t):
        self.out("  " + t)

    def battle_pause(self, b):
        pass

    def choose_action(self, b):
        p = b.player
        a, f = b.ally, b.foe
        m = a.mon
        if b.summoner_used:                     # double battles: the other monster already gave way to you
            return ("tech", b.ai_choose(a, f))
        if m.hp < m.max_hp * 0.3:
            for iid in ("superior_draught", "greater_draught", "healing_draught"):
                if p.count(iid):
                    return ("item", iid, p.party.index(m))
            others = [i for i, x in enumerate(p.party) if x.hp > 0 and x is not m and not b.on_field(x)]
            if others and RNG.random() < 0.5:
                return ("switch", RNG.choice(others))
        if b.kind in ("wild", "boss") and not b.no_bind_reason() and f.mon.hp < f.mon.max_hp * 0.55:
            vessels = [i for i in IT.VESSEL_STOCK + ["cracked_vessel", "sovereign_seal"]
                       if p.count(i) and not b.vessel_too_weak(i)]
            if vessels and RNG.random() < 0.7:
                best = max(vessels, key=lambda v: b.bind_dc(v)[0])
                return ("bind", best)
        if b.power_left and b.round >= 1 and RNG.random() < 0.25:
            return ("power",)
        if b.kind == "wild" and RNG.random() < 0.03:
            return ("flee",)
        if RNG.random() < 0.05 and p.count("honey_bait") and b.kind == "wild":
            return ("item", "honey_bait", None)
        if b.double:
            tid, tgt = b.ai_pick(a)
            return ("tech", tid, b.target_ref(tgt))
        return ("tech", b.ai_choose(a, f))

    def choose_switch(self, b, forced):
        opts = [i for i, x in enumerate(b.player.party) if x.hp > 0 and not b.on_field(x)]
        return RNG.choice(opts)

    def choose_asi(self, m):
        a = m.best_stat()
        return a, None

    def choose_feat(self, m, opts):
        return RNG.randrange(len(opts))

    def choose_forget(self, m, t):
        return RNG.choice(m.techs) if RNG.random() < 0.7 else None

    def choose_evolve(self, m, opts):
        return RNG.randrange(len(opts)) if RNG.random() < 0.9 else None

    def confirm_evolve(self, m, to):
        return RNG.random() < 0.9


def bfs_path(floor, start, goal_fn, game):
    q = deque([start])
    prev = {start: None}
    while q:
        cur = q.popleft()
        if cur != start and goal_fn(cur):
            path = []
            while cur != start:
                path.append(cur)
                cur = prev[cur]
            return list(reversed(path))
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            n = (cur[0] + dx, cur[1] + dy)
            if n in prev or not floor.walkable(*n):
                continue
            e = floor.entity_at(n[0], n[1], True)
            if e and not goal_fn(n):
                continue
            prev[n] = cur
            q.append(n)
    return None


def bot_town(game):
    p = game.player
    t = game.town
    t.npc_maren(None)
    for q in [q for q in p.quests if q["done"]]:
        QS.turn_in(game, q)
    while p.offers and len(p.quests) < 3:
        QS.accept(game, p.offers[0])
    # rebuild party
    game.ui.menagerie()
    if p.lost and p.gold >= 40 * p.lost[-1].level + (200 if p.lost[-1].gleaming else 0) + 300:
        m = p.lost.pop()                    # (the Guild's fee, keeping enough over for draughts)
        m.restore()
        p.add_monster(m)
        p.gold -= 40 * m.level + (200 if m.gleaming else 0)
    for iid, n in (("healing_draught", 6), ("recall_scroll", 1), ("clay_vessel", 6), ("silver_vessel", 4),
                   ("revival_feather", 2), ("greater_draught", 3), ("runed_vessel", 2), ("superior_draught", 3)):
        if dict(IT.SHOP_STOCK).get(iid, 0) > max(p.waystones + [0]):
            continue                        # (not on Pip's shelves yet)
        price = IT.get(iid)["price"]
        while p.count(iid) < n and p.gold >= price + 30:
            p.gold -= price
            p.add_item(iid)
    # buy and fit gear
    if RNG.random() < 0.3:
        stock = [i for i in IT.GEAR_STOCK if max(p.waystones + [0]) >= IT.get(i).get("unlock", 0)]
        iid = RNG.choice(stock)
        if p.gold >= IT.get(iid)["price"] + 200:
            p.gold -= IT.get(iid)["price"]
            p.add_item(iid)
    for iid in [i for i in list(p.inv) if IT.get(i)["kind"] == "gear"]:
        bare = [m for m in p.party if not m.gear]
        if bare:
            game.equip(bare[0], iid)
        elif RNG.random() < 0.2:
            game.equip(RNG.choice(p.party), iid)
    # fit any arms in the pack onto party members with an empty slot for them
    for iid in [i for i in list(p.inv) if IT.slot_of(i) in ("weapon", "offhand", "armor")]:
        free = [m for m in p.party if m.can_wear(iid) and not getattr(m, IT.slot_of(iid))]
        if IT.needs_attunement(iid):            # (to one that can still attune to it)
            free.sort(key=lambda m: bool(m.attuned))
        if free:
            game.equip(free[0], iid)
    # have Garrick reinforce worn gear when rich
    if p.gold > 1500 and RNG.random() < 0.3:
        from .town import reinforceable, reinforce
        worn = [(o, i) for o, i in reinforceable(game) if o is not None and IT.reinforced_id(i)]
        if worn:
            reinforce(game, *RNG.choice(worn))
    # use catalysts
    for m in list(p.party):
        evo = m.sp["evo"]
        if evo and evo.get("item") and p.count(evo["item"]):
            game.use_field_item(evo["item"], m)
    # infuse whoever has room, from the essences carried (as a player would)
    from . import crafting as CR
    for m in list(p.party):
        ready = [iid for iid, why in CR.infusion_options(m, p) if why is None]
        if ready and p.gold > 400:
            CR.infuse(game, m, ready[-1])
    if RNG.random() < 0.2:
        t.npc_thessaly(None)
    if RNG.random() < 0.2:
        t.npc_pell(None)
    if RNG.random() < 0.2:
        t.npc_tamsin(None)
    if RNG.random() < 0.2:
        t.npc_ysolde(None)
    start = max([1] + [w + 1 for w in p.waystones])
    if RNG.random() < 0.3:
        start = 1
    roll = RNG.random()
    if roll < 0.05:                     # now and then, a Daily Delve on a fixed date (stays reproducible)
        game.start_run(1, daily="2026-01-%02d" % RNG.randint(1, 28))
    elif roll < 0.15:
        game.start_run(start, challenges=RNG.sample(MD.CHALLENGE_ORDER, RNG.randint(1, 2)))
    else:
        game.start_run(start)


DRAUGHTS = ("superior_draught", "greater_draught", "healing_draught")
EXPLORE_ENOUGH = 0.85           # leave a floor once this much of it has been seen...
EXPLORE_KNOWN = 0.4             # ...or this much of a floor it has been past before (the way down is marked)
FLOOR_STEPS = 700               # ...or after this many steps on it


def _step_toward(game, path):
    nx, ny = path[0]
    game.try_move(nx - game.pos[0], ny - game.pos[1])


def _explored(game, f):
    """The share of the floor's open tiles seen so far (recounted every 25 steps: it's a full scan)."""
    if game.bot_floor_steps % 25 == 1 or not hasattr(game, "bot_seen"):
        open_tiles = seen = 0
        for y, row in enumerate(f.tiles):
            for x in range(len(row)):
                if f.walkable(x, y):
                    open_tiles += 1
                    seen += f.explored[y][x]
        game.bot_seen = seen / max(1, open_tiles)
    return game.bot_seen


def ready_for_guardian(game, floor):
    """Is the team strong and stocked enough to push all the way to the guardian of `floor` this trip?"""
    p = game.player
    from .dungeon import guardian_level
    healthy = [m for m in p.party if m.hp > 0]
    if len(healthy) < 4:
        return False
    avg = sum(m.level for m in healthy) / len(healthy)
    return avg >= guardian_level(floor) - 2 and sum(p.count(i) for i in DRAUGHTS) >= 4


def wants_home(game):
    """Head home: the team is mostly down, it's hurt with no draughts left, or this trip has gone as deep as
    planned (a few floors; chosen when the trip starts)."""
    p = game.player
    if getattr(game, "bot_trip", None) != p.runs:
        game.bot_trip, game.bot_trip_floors = p.runs, RNG.randint(2, 6)
        nxt = next((f for f in sorted(SP.BOSSES) if f > game.run["start_floor"] and f not in p.bosses), None)
        if nxt is not None and ready_for_guardian(game, nxt):     # (go all the way, rather than turn back short)
            game.bot_trip_floors = max(game.bot_trip_floors, nxt - game.run["start_floor"] + 2)   # (+ the fight)
    hp = sum(m.hp for m in p.party) / max(1, sum(m.max_hp for m in p.party))
    pots = sum(p.count(i) for i in DRAUGHTS)
    down = len(p.party) > 1 and p.alive_count() <= max(1, len(p.party) // 3)
    deep = game.floor_no - game.run["start_floor"] + 1 >= game.bot_trip_floors
    return down or (hp < 0.4 and pots == 0) or deep or game.floor.depth >= 26


def bot_step(game):
    f = game.floor
    p = game.player
    if getattr(game, "bot_floor", None) is not f:
        game.bot_floor, game.bot_floor_steps = f, 0
    game.bot_floor_steps += 1
    # a short rest when the team is worn down and nothing is in sight (once a floor)
    hurt = sum(m.hp for m in p.party) / max(1, sum(m.max_hp for m in p.party))
    if hurt < 0.6 and game.can_rest() is None:
        game.short_rest()
        if game.mode != "dungeon":
            return
    # heal between fights (and top up before walking into a guardian)
    near_boss = f.boss_alive and any(e.kind == "boss" and max(abs(e.x - game.pos[0]), abs(e.y - game.pos[1])) <= 3
                                     for e in f.entities)
    for m in p.party:
        if 0 < m.hp < m.max_hp * (0.75 if near_boss else 0.4):
            for iid in DRAUGHTS:
                if p.count(iid):
                    game.use_field_item(iid, m)
                    break
        if m.hp <= 0 and p.count("revival_feather"):
            game.use_field_item("revival_feather", m)
    game.bot_home = wants_home(game)
    if game.bot_home:
        if p.count("recall_scroll"):
            game.use_field_item("recall_scroll")
            return
        ways = {(e.x, e.y) for e in f.entities if e.kind in ("exit", "waystone")}
        if ways:
            path = bfs_path(f, game.pos, lambda pos: pos in ways, game)
            if path:
                return _step_toward(game, path)
        # no way home on this floor: press on for the stairs (the next guardian floor has a waystone)
    if p.count("torch") and not f.torch and RNG.random() < 0.1:
        game.use_field_item("torch")
    enough = EXPLORE_KNOWN if game.floor_no < p.deepest else EXPLORE_ENOUGH
    leaving = game.bot_home or _explored(game, f) >= enough or game.bot_floor_steps > FLOOR_STEPS
    if game.pos == f.stairs and not f.boss_alive and leaving:
        game.descend()
        return
    targets = set()
    for e in f.entities:
        if e.kind in ("monster", "boss", "chest", "npc", "item", "gold", "fountain", "shrine", "cage", "waystone"):
            if e.data.get("used") or e.data.get("bot_tries", 0) > 3:
                continue
            if max(abs(e.x - game.pos[0]), abs(e.y - game.pos[1])) <= 1:
                e.data["bot_tries"] = e.data.get("bot_tries", 0) + 1
            if f.explored[e.y][e.x]:
                targets.add((e.x, e.y))
    path = None
    if leaving:
        if f.boss_alive:                                    # the guardian holds the stairs: take it on
            boss = {(e.x, e.y) for e in f.entities if e.kind == "boss"}
            path = bfs_path(f, game.pos, lambda pos: pos in boss, game)
        else:
            path = bfs_path(f, game.pos, lambda pos: pos == tuple(f.stairs), game)
    elif targets and RNG.random() < 0.8:
        path = bfs_path(f, game.pos, lambda pos: pos in targets, game)
    if not path:
        path = bfs_path(f, game.pos, lambda pos: not f.explored[pos[1]][pos[0]], game)
    if not path:
        path = bfs_path(f, game.pos, lambda pos: pos == tuple(f.stairs) or pos in targets, game)
    if not path:
        dx, dy = RNG.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
        game.try_move(dx, dy)
        return
    _step_toward(game, path)
