"""Headless self-play for testing: python -m deepbound --bot [steps] [seed]"""
import os
import time


def run_bot(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    steps = int(args[0]) if args else 20000
    seed = int(args[1]) if len(args) > 1 else int(time.time())
    import tempfile
    os.environ["DEEPBOUND_SAVE_DIR"] = tempfile.mkdtemp(prefix="deepbound_bot_")
    from . import game as G
    G.SAVE_DIR = os.environ["DEEPBOUND_SAVE_DIR"]
    G.SAVE_PATH = os.path.join(G.SAVE_DIR, "save.json")
    from . import bot
    from .core import RNG
    RNG.seed(seed)
    ui = bot.BotUI(verbose="--verbose" in argv)
    g = G.Game(ui)
    ui.game = g
    from .summoner import PATHS, BACKGROUNDS
    from . import species as SP
    g.new_game("Bot", RNG.choice(SP.STARTERS),
               path=RNG.choice(sorted(PATHS)), background=RNG.choice(sorted(BACKGROUNDS)))
    t = time.time()
    for i in range(steps):
        if g.mode == "town":
            bot.bot_town(g)
        else:
            bot.bot_step(g)
    p = g.player
    print("seed=%d steps=%d deepest=%d runs=%d wipes=%d bound_species=%d bosses=%s contracts=%d (%.1fs)" % (
        seed, steps, p.deepest, p.runs, p.wipes, p.bound_species(), sorted(p.bosses), p.done_quests, time.time() - t))
