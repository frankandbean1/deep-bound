"""Guardian difficulty simulator.

Pits each floor guardian against a party a real player could plausibly field at that depth:
the best four of eight monsters at about the local wild level, drawn from species that spawn on earlier floors
(ascended where their level allows), carrying healing draughts the shop would sell by then.
The party is played by the auto-player (heals, switches, never binds).

    python3 tools/bosssim.py [battles_per_guardian] [floor ...]

Guardians fight beside their minions, as in the game; NO_MINIONS=1 pits the guardian alone. A floor past 25
(e.g. 30) runs every deep guardian in the rotation, as it would meet you there.
"""
import os
import sys
import tempfile
import statistics

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.setdefault("DEEPBOUND_SAVE_DIR", tempfile.mkdtemp())

from deepbound.game import Game                # noqa: E402
from deepbound.bot import BotUI                # noqa: E402
from deepbound.battle import Battle            # noqa: E402
from deepbound.monster import generate         # noqa: E402
from deepbound.dungeon import make_guardian, guardian_foes    # noqa: E402
from deepbound.core import RNG                 # noqa: E402
from deepbound import species as SP            # noqa: E402
from deepbound import dungeon as DG            # noqa: E402

# GHP="5:1.6,10:2.0" overrides guardian HP multipliers for a sweep
for _kv in filter(None, os.environ.get("GHP", "").split(",")):
    _f, _v = _kv.split(":")
    DG.GUARDIAN_HP[int(_f)] = float(_v)

# GHPS="g_goblin_boss:1.4,..." overrides one guardian's own HP factor (guard_hp) for a sweep
for _kv in filter(None, os.environ.get("GHPS", "").split(",")):
    _s, _v = _kv.split(":")
    SP.SPECIES[_s]["guard_hp"] = float(_v)

DRAUGHTS = {5: [("healing_draught", 5)], 10: [("greater_draught", 5)], 15: [("superior_draught", 4)],
            20: [("superior_draught", 4), ("supreme_draught", 1)],
            25: [("superior_draught", 4), ("supreme_draught", 2)]}


class SimUI(BotUI):
    def battle_msg(self, b, t):
        pass

    def battle_pause(self, b):
        pass


class NoBindUI(SimUI):
    def choose_action(self, b):
        act = super().choose_action(b)
        if act[0] in ("bind", "flee"):
            return ("tech", b.ai_choose(b.ally, b.foe))
        return act


def party_level(depth):
    return max(3, min(20, 1 + round((depth - 1) * 0.8) + 1))


def party_pool(depth):
    out = []
    for sid, s in SP.SPECIES.items():
        if s["boss"] or not s["floors"] or s["rarity"] not in ("Common", "Uncommon", "Rare"):
            continue
        if s["floors"][0] <= depth - 1:
            out.append(sid)
    return out


def ascend(sid, level):
    while True:
        evo = SP.SPECIES[sid]["evo"]
        if evo and evo.get("level") and level >= evo["level"]:
            sid = evo["to"]
        else:
            return sid


def trial(boss_sid, depth):
    ui = NoBindUI()
    g = Game(ui)
    ui.game = g
    g.new_game("Sim", "pseudodragon")
    p = g.player
    lvl = party_level(depth)
    pool = party_pool(depth)
    caught = [generate(ascend(RNG.choice(pool), lvl), lvl) for _ in range(8)]
    caught.sort(key=lambda m: -(m.power() + m.max_hp))
    p.party = caught[:4]            # a player brings the best four of what they've bound
    p.inv.clear()
    for iid, n in DRAUGHTS[min(depth, 25)]:
        p.add_item(iid, n)
    g.start_run(depth)
    g.floor_no = depth
    boss = make_guardian(boss_sid, depth, gleam_odds=10 ** 9)
    if os.environ.get("NO_MINIONS"):
        b = Battle(g, [boss], kind="boss")
    else:
        b = Battle(g, guardian_foes(boss, depth), kind="boss", double=True)
    return b.run(), b.round


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 150
    floors = [int(x) for x in sys.argv[2:]] or sorted(SP.BOSSES)
    RNG.seed(1234)
    for fl in floors:
        for sid in (SP.BOSSES[fl] if fl in SP.BOSSES else SP.DEEP_BOSSES):
            wins, rounds = 0, []
            for _ in range(n):
                res, rd = trial(sid, fl)
                wins += res == "win"
                rounds.append(rd)
            print("floor %2d  %-28s party Lv %2d  win %3.0f%%  rounds %4.1f" % (
                fl, SP.SPECIES[sid]["name"], party_level(fl), 100.0 * wins / n, statistics.mean(rounds)))


if __name__ == "__main__":
    main()
