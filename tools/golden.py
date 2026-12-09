"""Seeded battle logs: a regression check for the battle engine.

Every ability is put on a monster on each side of four seeded single battles (wild, guardian, rival
and an ambush) and two double battles (a wild pair, and a rival with a reserve), and the full battle
text is recorded. Any change to the rules shows up as a changed log.

    python3 tools/golden.py check           compare with tests/golden/battles.txt (also run by pytest)
    python3 tools/golden.py update          rewrite tests/golden/battles.txt after an intended change
    python3 tools/golden.py write FILE      write the full logs to FILE
    python3 tools/golden.py diff [REV]      full-text diff of the logs between git REV (default HEAD)
                                            and the working tree: run this to see what a change did
"""
import difflib
import hashlib
import os
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DIGESTS = os.path.join(ROOT, "tests", "golden", "battles.txt")


def battles(root=ROOT):
    """Yield (key, log text) for every seeded battle, using the code under `root`."""
    os.environ.setdefault("DEEPBOUND_SAVE_DIR", tempfile.mkdtemp(prefix="deepbound-golden-"))
    os.environ["DEEPBOUND_MODS_DIR"] = tempfile.mkdtemp(prefix="deepbound-golden-mods-")  # base game only
    if root not in sys.path:
        sys.path.insert(0, root)
    from deepbound.bot import BotUI
    from deepbound.game import Game
    from deepbound.battle import Battle
    from deepbound.monster import generate
    from deepbound.core import RNG, strip_markup
    from deepbound.traits import ABILITIES
    from deepbound import species as SP

    class Recorder(BotUI):
        def __init__(self):
            super().__init__(False)
            self.lines = []

        def battle_msg(self, b, t):
            self.lines.append(strip_markup(t))

        def log(self, t):
            self.lines.append(strip_markup(t))

        def dialog(self, who, t):
            self.lines.append(strip_markup(t))

    ui = Recorder()
    g = Game(ui)
    ui.game = g
    RNG.seed(1)
    g.new_game("T", "pseudodragon")
    pool = sorted(SP.SPECIES)
    for ai, ab in enumerate(sorted(ABILITIES)):
        for side in (0, 1):
            for rep in range(4):
                RNG.seed(ai * 100 + side * 10 + rep)
                lvl = RNG.randint(3, 20)
                mons = [generate(RNG.choice(pool), lvl) for _ in range(4)]
                mons[0 if side == 0 else 2].ability = ab
                p = g.player
                p.party = mons[:2]
                g.start_run(max(1, min(25, lvl)))
                g.floor.mods = []
                p.inv = {}
                p.run_gold = 900
                p.add_item("clay_vessel", 3)
                p.add_item("healing_draught", 2)
                kind = ("wild", "boss", "trainer", "wild")[rep]
                foes = [mons[2]] if kind != "trainer" else [mons[2], mons[3]]
                ui.lines.clear()
                RNG.seed(1000 + ai * 100 + side * 10 + rep)     # battle dice independent of floor generation
                b = Battle(g, foes, kind=kind, trainer=dict(name="Rival", reward=5) if kind == "trainer" else None,
                           ambush=(rep == 3))
                res = b.run()
                yield "%s %d %d" % (ab, side, rep), "-> %s\n%s" % (res, "\n".join(ui.lines))
    # double battles: a wild pair, and a rival with a reserve; your third monster waits on the bench
    for ai, ab in enumerate(sorted(ABILITIES)):
        for side in (0, 1):
            for rep in range(2):
                RNG.seed(50000 + ai * 100 + side * 10 + rep)
                lvl = RNG.randint(3, 20)
                mons = [generate(RNG.choice(pool), lvl) for _ in range(6)]
                mons[0 if side == 0 else 3].ability = ab
                p = g.player
                p.party = mons[:3]
                g.start_run(max(1, min(25, lvl)))
                g.floor.mods = []
                p.inv = {}
                p.run_gold = 900
                p.add_item("clay_vessel", 3)
                p.add_item("healing_draught", 2)
                kind = ("wild", "trainer")[rep]
                foes = mons[3:5] if kind == "wild" else mons[3:6]
                ui.lines.clear()
                RNG.seed(60000 + ai * 100 + side * 10 + rep)
                b = Battle(g, foes, kind=kind, double=True,
                           trainer=dict(name="Rival", reward=5) if kind == "trainer" else None)
                res = b.run()
                yield "double %s %d %d" % (ab, side, rep), "-> %s\n%s" % (res, "\n".join(ui.lines))


def digest(text):
    return hashlib.sha1(text.encode()).hexdigest()[:16]


def current_digests():
    return {k: digest(t) for k, t in battles()}


def stored_digests():
    out = {}
    with open(DIGESTS) as fh:
        for line in fh:
            if line.strip() and not line.startswith("#"):
                k, _, d = line.rstrip("\n").rpartition(" ")
                out[k] = d
    return out


def write_digests(d):
    os.makedirs(os.path.dirname(DIGESTS), exist_ok=True)
    with open(DIGESTS, "w") as fh:
        fh.write("# Seeded battle log digests. Regenerate with: python3 tools/golden.py update\n")
        for k in sorted(d):
            fh.write("%s %s\n" % (k, d[k]))


def logs_at(rev):
    """Full logs for git revision `rev`, built in a throwaway worktree by a separate process."""
    tmp = tempfile.mkdtemp(prefix="deepbound-rev-")
    wt = os.path.join(tmp, "wt")
    subprocess.run(["git", "-C", ROOT, "worktree", "add", "--detach", wt, rev], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        out = os.path.join(tmp, "logs.txt")
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "golden.py"), "_write_root", wt, out], check=True)
        with open(out) as fh:
            return fh.read()
    finally:
        subprocess.run(["git", "-C", ROOT, "worktree", "remove", "--force", wt], check=False)


def render(root=ROOT):
    return "\n".join("=== %s %s" % (k, t) for k, t in battles(root))


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "check"
    if cmd == "write":
        with open(argv[2], "w") as fh:
            fh.write(render())
    elif cmd == "_write_root":
        with open(argv[3], "w") as fh:
            fh.write(render(os.path.abspath(argv[2])))
    elif cmd == "update":
        d = current_digests()
        write_digests(d)
        print("%d battle digests written to %s" % (len(d), os.path.relpath(DIGESTS)))
    elif cmd == "check":
        cur, old = current_digests(), stored_digests()
        changed = sorted(k for k in cur.keys() | old.keys() if cur.get(k) != old.get(k))
        print("%d battles, %d changed" % (len(cur), len(changed)))
        for k in changed:
            print("  " + k)
        return 1 if changed else 0
    elif cmd == "diff":
        rev = argv[2] if len(argv) > 2 else "HEAD"
        before, after = logs_at(rev).splitlines(), render().splitlines()
        sys.stdout.writelines(l + "\n" for l in difflib.unified_diff(before, after, rev, "working tree", n=4, lineterm=""))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
