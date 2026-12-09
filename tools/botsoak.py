"""Let the auto-player loose on whole games and report how it went.

    python3 tools/botsoak.py [--seeds 1-8] [--steps 15000] [--jobs 8]

Each seed starts a new game (path and background cycle with the seed), plays the given number of
steps, and saves and reloads now and then. The report gives the deepest floor, the number of runs,
any crash with its traceback, and battle results split by single/double and wild/guardian/rival.
"""
import argparse
import os
import sys
import tempfile
import traceback
from collections import Counter
from multiprocessing import Pool

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def soak(args):
    seed, steps = args
    os.environ["DEEPBOUND_SAVE_DIR"] = tempfile.mkdtemp(prefix="deepbound-soak-")
    sys.path.insert(0, ROOT)
    from deepbound.game import Game
    from deepbound.core import RNG
    from deepbound import bot, summoner as S
    from deepbound import battle as BT
    from deepbound.bot import BotUI
    from deepbound.game import Game as G
    results = Counter()
    # the details tools/dashboard.py charts
    floors = {}                 # floor -> [battles, lost, rounds]
    binds = {}                  # rarity -> [throws, held]
    ends = {}                   # floor -> [came home, wiped]
    banked = []                 # gold carried home per run
    wild = {}                   # wild species -> [battles, lost]
    orig, orig_bind = BT.Battle.run, BT.Battle.attempt_bind
    orig_home, orig_wipe = G.return_to_town, G.wipe

    def run(self):
        r = orig(self)
        results[("double" if self.double else "single", self.kind, r)] += 1
        row = floors.setdefault(self.game.floor_no, [0, 0, 0])
        row[0] += 1
        row[1] += r == "lose"
        row[2] += self.round
        if self.kind == "wild":
            for m in self.foe_list:
                w = wild.setdefault(m.sid, [0, 0])
                w[0] += 1
                w[1] += r == "lose"
        return r

    def attempt_bind(self, vessel):
        rarity, before, had = self.foe.mon.rarity, len(self.bound_all), self.player.count(vessel)
        orig_bind(self, vessel)
        if self.player.count(vessel) < had:             # (a vessel was really thrown)
            row = binds.setdefault(rarity, [0, 0])
            row[0] += 1
            row[1] += len(self.bound_all) > before

    def return_to_town(self, how="safe"):
        if how == "safe" and self.mode == "dungeon":
            ends.setdefault(self.floor_no, [0, 0])[0] += 1
            banked.append(self.player.run_gold)
        return orig_home(self, how)

    def wipe(self):
        ends.setdefault(self.floor_no, [0, 0])[1] += 1
        return orig_wipe(self)
    BT.Battle.run, BT.Battle.attempt_bind = run, attempt_bind
    G.return_to_town, G.wipe = return_to_town, wipe
    RNG.seed(seed)
    g = Game(BotUI(False))
    g.ui.game = g
    g.new_game("Bot", "pseudodragon", path=sorted(S.PATHS)[seed % len(S.PATHS)],
               background=sorted(S.BACKGROUNDS)[seed % len(S.BACKGROUNDS)])
    crash = None
    try:
        for i in range(steps):
            (bot.bot_town if g.mode == "town" else bot.bot_step)(g)
            if i % 2500 == 0:
                g.save()
                Game(BotUI(False)).load()
    except Exception:
        crash = traceback.format_exc()
    p = g.player
    return dict(seed=seed, deepest=p.deepest, runs=p.runs, rank=p.rank(), results=results, crash=crash,
                dailies=p.stats.get("dailies", 0), challenges=p.stats.get("challenge_runs", 0),
                floors=floors, binds=binds, ends=ends, banked=banked, wild=wild)


def seeds(spec):
    out = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", default="1-8")
    ap.add_argument("--steps", type=int, default=15000)
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    a = ap.parse_args()
    with Pool(a.jobs) as pool:
        reports = pool.map(soak, [(s, a.steps) for s in seeds(a.seeds)])
    total = Counter()
    crashes = 0
    for r in reports:
        total.update(r["results"])
        print("seed %3d  deepest %2d  runs %3d  rank %2d  dailies %2d  challenge runs %2d%s" % (
            r["seed"], r["deepest"], r["runs"], r["rank"], r["dailies"], r["challenges"],
            "  CRASH" if r["crash"] else ""))
        if r["crash"]:
            crashes += 1
            print(r["crash"])
    print("\nbattle results (all seeds):")
    for mode in ("single", "double"):
        for kind in ("wild", "boss", "trainer"):
            row = {res: n for (m, k, res), n in total.items() if m == mode and k == kind}
            if row:
                n = sum(row.values())
                print("  %-6s %-7s %5d battles  lost %5.1f%%   %s" % (
                    mode, kind, n, 100.0 * row.get("lose", 0) / n,
                    "  ".join("%s %d" % kv for kv in sorted(row.items()))))
    return 1 if crashes else 0


if __name__ == "__main__":
    sys.exit(main())
