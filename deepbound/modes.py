"""Ways to play: a difficulty for each save, challenges for a single run, and the Daily Delve.

Difficulty is stored in player.flags["difficulty"]. A run's challenges and Daily Delve state live in
game.run, so they are saved with the run. What a run sets aside (the monsters left behind by Lone Binder,
the items left behind by Empty Pockets or a Daily Delve) waits in game.run["held"] and is always given
back when the run ends, however it ends.
"""
import datetime
import hashlib
from contextlib import contextmanager

from .core import RNG

# ---------------------------------------------------------------- difficulty
DIFFICULTY = {
    "easy": dict(name="Lantern-lit", dmg_taken=0.75, bind_dc=2, gold=1.0, keep_items=True,
                 desc="Your monsters take a quarter less damage, binding is easier (+2 DC), "
                      "and a wiped party keeps the items it carried."),
    "normal": dict(name="Undervault", dmg_taken=1.0, bind_dc=0, gold=1.0, keep_items=False,
                   desc="The game as it is meant to be played."),
    "hard": dict(name="Deep Dark", dmg_taken=1.25, bind_dc=-1, gold=1.25, keep_items=False,
                 desc="Your monsters take a quarter more damage and binding is harder (-1 DC), "
                      "but you find a quarter more gold."),
}
DIFF_ORDER = ["easy", "normal", "hard"]


# Rules: what fainting means. Nuzlocke (the default for new games): a monster at 0 HP is dying and rolls
# death saves; three failures and it's dead for good. Classic: a fainted monster just needs healing.
RULES = {
    "nuzlocke": dict(name="Nuzlocke", desc="A monster that drops to 0 HP is dying: it rolls a d20 death save "
                     "each round (10 or more succeeds; a natural 20 wakes it with 1 HP, a natural 1 counts twice). "
                     "Three successes and it is stable; three failures and it is dead, for good. After a battle a "
                     "healer, or a Medicine check, can save the dying. A wiped party dies."),
    "classic": dict(name="Classic", desc="A fainted monster is only out of the fight: heal it in town or with "
                    "a Revival Feather. A wiped party is lost in the depths, and the Guild can recover it."),
}


def rules_id(player):
    r = player.flags.get("rules", "classic")
    return r if r in RULES else "classic"


def nuzlocke(player):
    return rules_id(player) == "nuzlocke"


def difficulty_id(player):
    d = player.flags.get("difficulty", "normal")
    return d if d in DIFFICULTY else "normal"


def difficulty(player):
    return DIFFICULTY[difficulty_id(player)]


# ---------------------------------------------------------------- challenges
CHALLENGES = {
    "lone": dict(name="Lone Binder", bonus=0.5,
                 desc="Only your lead monster comes down. The rest of the party waits in town."),
    "empty": dict(name="Empty Pockets", bonus=0.25,
                  desc="Your items stay in town. You carry only what you find."),
    "oath": dict(name="Oathbound", bonus=0.25,
                 desc="You swear off vessels: no binding this run."),
    "surge": dict(name="Wild Surge", bonus=0.5,
                  desc="Wild monsters are two levels higher."),
}
CHALLENGE_ORDER = ["lone", "empty", "oath", "surge"]


def challenges(game):
    return list(game.run.get("challenges", ())) if game.run else []


def has(game, cid):
    return cid in challenges(game)


def gold_bonus(cids):
    """Extra gold banked at the end of a run, as a fraction of the gold carried home."""
    return sum(CHALLENGES[c]["bonus"] for c in cids if c in CHALLENGES)


def level_bonus(game):
    return 2 if has(game, "surge") else 0


def no_bind(game):
    return has(game, "oath")


# ---------------------------------------------------------------- the Daily Delve
DAILY_KIT = {"clay_vessel": 6, "healing_draught": 3, "smelling_salts": 1}
DAILY_LEVEL = 5
DAILY_TEAM = 3


def today():
    return datetime.date.today().isoformat()


def daily_seed(date):
    return int(hashlib.sha256(("deepbound-daily-" + date).encode()).hexdigest()[:12], 16)


@contextmanager
def seeded(seed):
    """Run the block on a fixed seed, then put the main random stream back where it was."""
    state = RNG.getstate()
    RNG.seed(seed)
    try:
        yield
    finally:
        RNG.setstate(state)


def daily_plan(date):
    """What everyone gets on `date`: a challenge (or none) and three loaned species."""
    from . import species as SP
    pool = sorted(sid for sid, s in SP.SPECIES.items()
                  if s["floors"] and not s["boss"] and s["floors"][0] <= 4
                  and s["rarity"] in ("Common", "Uncommon"))
    with seeded(daily_seed(date)):
        challenge = RNG.choice([None, "oath", "surge"])
        team = RNG.sample(pool, DAILY_TEAM)
    return dict(challenge=challenge, team=team)


def daily_team(date):
    from .monster import generate
    plan = daily_plan(date)
    with seeded(daily_seed(date) + 1):
        return [generate(sid, DAILY_LEVEL, gleaming=False) for sid in plan["team"]]


def is_daily(game):
    return bool(game.run and game.run.get("daily"))


def daily_best(player, date):
    return player.flags.get("daily", {}).get(date)


def daily_score(run, depth, safe):
    """Floors cleared count most; bound and defeated monsters break ties; coming home safe is a bonus."""
    return (100 * max(0, depth - run.get("start_floor", 1)) + 25 * run.get("bound", 0)
            + 5 * run.get("defeated", 0) + (50 if safe else 0))


def floor_seed(game, depth):
    return daily_seed(game.run["daily"]) * 100 + depth


# ---------------------------------------------------------------- run start and end
def begin(game, cids=(), daily=None):
    """Set up a run's challenges or Daily Delve. Call with game.run already holding the new run."""
    p = game.player
    run = game.run
    held = dict(party=[], inv={})
    if daily:
        plan = daily_plan(daily)
        cids = [plan["challenge"]] if plan["challenge"] else []
        run["daily"] = daily
        held["party"] = [m.to_dict() for m in p.party]
        held["inv"] = dict(p.inv)
        p.party = daily_team(daily)
        run["loaners"] = [m.uid for m in p.party]
        p.inv = dict(DAILY_KIT)
    else:
        if "lone" in cids:
            lead = p.first_healthy()
            held["party"] = [m.to_dict() for m in p.party if m is not lead]
            p.party = [lead]
        if "empty" in cids:
            held["inv"] = dict(p.inv)
            p.inv = {}
    run["challenges"] = [c for c in cids if c in CHALLENGES]
    if held["party"] or held["inv"]:
        run["held"] = held


def drop_loaners(game):
    """Send the Daily Delve's loaned monsters home to Pell."""
    p = game.player
    ids = set((game.run or {}).get("loaners", ()))
    gone = [m for m in p.party if m.uid in ids]
    p.party = [m for m in p.party if m.uid not in ids]
    return gone


def finish(game, safe):
    """End the run's special rules: give back what was held, score a Daily Delve. Returns a note
    for the end-of-run dialog (or "")."""
    from .monster import Monster
    p = game.player
    run = game.run or {}
    notes = []
    if run.get("daily"):
        drop_loaners(game)
        date = run["daily"]
        score = daily_score(run, game.floor_no, safe)
        best = p.flags.setdefault("daily", {})
        prev = best.get(date)
        if prev is None or score > prev:
            best[date] = score
        p.stats["dailies"] = p.stats.get("dailies", 0) + 1
        notes.append("{cyan}Daily Delve %s:{/} score {yellow}%d{/}%s. Pell's loaned monsters go home." % (
            date, score, " - a new best!" if prev is not None and score > prev else
            (" (your best today: %d)" % prev if prev is not None else "")))
        if p.party:
            p.vault.extend(p.party)
            p.party = []
            notes.append("The monsters you bound wait for you at the Menagerie.")
        if safe:                # what is left of the delve's kit goes back; what you found is yours
            for iid, n in DAILY_KIT.items():
                left = p.inv.get(iid, 0) - n
                if left > 0:
                    p.inv[iid] = left
                else:
                    p.inv.pop(iid, None)
    held = run.pop("held", None)
    if held:
        back = [Monster.from_dict(d) for d in held["party"]]
        room = 6 - len(p.party)
        p.party.extend(back[:room])
        p.vault.extend(back[room:])
        for iid, n in held["inv"].items():
            p.inv[iid] = p.inv.get(iid, 0) + n
        if back and not run.get("daily"):
            notes.append("The monsters who waited in town rejoin you.")
        if held["inv"]:
            notes.append("You pick up the items you left behind.")
    if safe and run.get("challenges"):
        p.stats["challenge_runs"] = p.stats.get("challenge_runs", 0) + 1
    return "\n".join(notes)


def summary(cids):
    if not cids:
        return "none"
    return ", ".join(CHALLENGES[c]["name"] for c in cids)
