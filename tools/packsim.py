"""Pack (double battle) difficulty simulator.

Fights a realistic party (the same one bosssim.py uses: the best four of eight monsters at about the
local level, no binding, no items) against one wild monster and against a wild pair, and compares
what each costs. A pack should cost roughly twice a single fight, since it pays out twice.

    python3 tools/packsim.py [battles_per_floor] [floor ...]
"""
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bosssim as BS                            # noqa: E402  (also sets up paths and the save folder)
from deepbound.game import Game                 # noqa: E402
from deepbound.battle import Battle             # noqa: E402
from deepbound.monster import generate          # noqa: E402
from deepbound.core import RNG                  # noqa: E402
from deepbound import dungeon as DG             # noqa: E402


def party(depth):
    ui = BS.NoBindUI()
    g = Game(ui)
    ui.game = g
    g.new_game("Sim", "pseudodragon")
    p = g.player
    lvl, pool = BS.party_level(depth), BS.party_pool(depth)
    caught = [generate(BS.ascend(RNG.choice(pool), lvl), lvl) for _ in range(8)]
    caught.sort(key=lambda m: -(m.power() + m.max_hp))
    p.party = caught[:4]
    p.inv.clear()
    g.start_run(depth)
    g.floor_no = depth
    g.floor.mods = []
    return g


def trial(depth, pack):
    g = party(depth)
    p = g.player
    hp0 = sum(m.max_hp for m in p.party)
    e = DG.monster_entity(DG.roll_wild(depth, gleam_odds=10 ** 9), 0, 0)
    while e.data.get("lurker"):                 # mimics never run in packs
        e = DG.monster_entity(DG.roll_wild(depth, gleam_odds=10 ** 9), 0, 0)
    if pack:
        f = DG.Floor(depth)
        old, DG.pack_chance = DG.pack_chance, lambda depth: 1.0
        DG.maybe_pack(f, e, gleam_odds=10 ** 9)
        DG.pack_chance = old
        b = Battle(g, [e.mon, e.data["pack"]], kind="wild", double=True)
    else:
        b = Battle(g, [e.mon], kind="wild")
    res = b.run()
    lost = 1 - sum(max(0, m.hp) for m in p.party) / hp0
    return res, lost, sum(1 for m in p.party if m.hp <= 0), b.round


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 150
    floors = [int(x) for x in sys.argv[2:]] or [4, 7, 10, 13, 16, 22]
    RNG.seed(77)
    for depth in floors:
        cols = []
        for pack in (False, True):
            rs = [trial(depth, pack) for _ in range(n)]
            cols.append("%s lost %4.1f%%  HP spent %4.1f%%  faints %.2f" % (
                "pair  " if pack else "single", 100.0 * sum(r[0] == "lose" for r in rs) / n,
                100 * statistics.mean(r[1] for r in rs), statistics.mean(r[2] for r in rs)))
        print("floor %2d   %s   |   %s" % (depth, cols[0], cols[1]))


if __name__ == "__main__":
    main()
