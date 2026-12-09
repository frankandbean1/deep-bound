"""The Broken Shield: sellswords for hire, their wages and morale, and the humanoids you bind by force.

Hirelings
    Brask of the Broken Shield keeps a board of sellswords in the town square. Hiring one costs a
    signing fee, then a wage every trip, paid when you climb back to town. Morale runs 0-5 (it starts at
    3): it rises with a guardian beaten or a bonus paid, and falls when wages go unpaid or the party is
    wiped out. A hireling whose morale reaches 0 warns you first; if it is still at 0 at the end of the
    next trip, it leaves, taking only the arms it came with. Once its bond is Loyal it can swear itself
    to you: half wages, and it never leaves.

Bound by force
    A humanoid (or goblinoid, gnoll, ogre...) you bind in battle arrives Resentful. When you return to
    town it may slip away: never on its first trip back (you are warned instead), about 1 in 10 after
    that, and never once its bond is Familiar or it is held by a Geas. Ollo keeps the Menagerie locked:
    only those travelling in your party can slip away.

Desertion and escape only ever happen in town, never mid-trip, and always leave your gear behind.
"""
from .core import RNG, chance
from . import items as IT
from . import species as SP
from .monster import generate

HIRE_CULTURES = ("goblin", "kobold", "hobgoblin", "bugbear", "gnoll", "giant")
BOARD_SIZE = 4
MORALE_START, MORALE_MAX = 3, 5
ESCAPE_CHANCE = 0.10


def hireable_sid(sid):
    """Kinds that work for coin: people, and goblinoids, kobolds, gnolls, ogres and their like."""
    s = SP.get(sid)
    if s.get("boss") or s.get("cr") is None:
        return False
    return s["ctype"] == "Humanoid" or s.get("names") in HIRE_CULTURES


def hireable(m):
    return hireable_sid(m.sid)


def base_fee(m):
    """The asking price: more for higher levels and greater Potential."""
    return int(15 * m.level * (1 + (m.potential or 2)))


def fee_for(m):
    """The signing fee, after any haggling (a sellsword talked down signs for three quarters)."""
    return int(base_fee(m) * getattr(m, "haggle", 1.0))


def wage_for(m):
    return max(5, base_fee(m) // 6)


def haggle(game, idx):
    """Haggle over a board sellsword's fee (Persuasion; once each). Returns (success, note)."""
    from . import skills as SK
    offers = board(game)
    m = offers[idx]
    ok, note = SK.check(game, "persuasion", 12 + m.level // 3)
    game.player.flags["hire_board"][idx]["haggle"] = 0.75 if ok else 1.0
    return ok, note


def hirelings(p):
    return [m for m in p.party + p.vault if m.wage]


# ---------------------------------------------------------------- the board
def board(game):
    """Today's sellswords, rolled once per trip home from their own seed so the game's dice don't move."""
    p = game.player
    key = "%d" % p.runs
    if p.flags.get("hire_key") != key or "hire_board" not in p.flags:
        state = RNG.getstate()
        RNG.seed(7919 * (p.runs + 1) + p.deepest)
        top = max(1, p.deepest) + 1
        pool = [sid for sid, s in SP.SPECIES.items() if hireable_sid(sid) and s["floors"] and s["floors"][0] <= top]
        pool = pool or ["warrior_infantry"]
        offers = []
        for _ in range(BOARD_SIZE):
            sid = RNG.choice(pool)
            lvl = max(2, min(20, round(max(1, p.deepest) * 0.8)))
            offers.append(generate(sid, lvl, gleaming=False, floor=max(1, p.deepest)).to_dict())
        RNG.setstate(state)
        p.flags["hire_board"], p.flags["hire_key"] = offers, key
    from .monster import Monster
    state = RNG.getstate()                  # (rebuilding a monster draws a fresh id; keep the dice still)
    out = [Monster.from_dict(d) for d in p.flags["hire_board"]]
    RNG.setstate(state)
    return out


def hire(game, idx):
    """Hire the sellsword at board position idx. Returns the monster, or a reason it can't be done."""
    p = game.player
    offers = board(game)
    if not 0 <= idx < len(offers):
        return "Nobody there."
    m = offers[idx]
    fee = fee_for(m)
    if not game.spend(fee):
        return "You can't afford the %d gold signing fee." % fee
    m.wage, m.morale = wage_for(m), MORALE_START
    m.own_arms = [i for s, i in m.worn() if s != "gear"]
    m.attune_best()
    (p.party if len(p.party) < 6 else p.vault).append(m)
    p.dex(m.sid).update(seen=True, bound=True)
    del p.flags["hire_board"][idx]
    return m


def dismiss(game, m):
    """Let a hireling go: it leaves with its own arms; anything else it wears goes back in your pack."""
    leave(game, m)


def leave(game, m):
    p = game.player
    own = list(getattr(m, "own_arms", []) or [])
    for slot, iid in m.worn():
        if iid in own:
            own.remove(iid)
        else:
            p.add_item(iid)
        setattr(m, slot, "")
    for lst in (p.party, p.vault):
        if m in lst:
            lst.remove(m)


def bonus_cost(p):
    return sum(m.wage for m in hirelings(p) if not m.sworn)


def pay_bonus(game):
    p = game.player
    cost = bonus_cost(p)
    if not cost or not game.spend(cost):
        return False
    for m in hirelings(p):
        m.morale = min(MORALE_MAX, m.morale + 1)
    return True


# ---------------------------------------------------------------- the end of a trip
def settle(game, how):
    """Back in town: pay wages, move morale, offer oaths, and see who stays. Returns lines to show."""
    p = game.player
    ui = game.ui
    out = []
    run = game.run or {}
    beat_guardian = bool(run.get("guardian_beaten"))
    party_ids = {m.uid for m in p.party}
    for m in hirelings(p):
        if m.sworn:
            due = m.wage // 2
        else:
            due = m.wage
        if p.gold >= due:
            p.gold -= due
        else:
            m.morale -= 2
            out.append("{red}You couldn't pay %s's %d gold wage.{/}" % (m.name, due))
        if how == "wipe" and m.uid in party_ids and not m.sworn:
            m.morale -= 1
        if beat_guardian and not m.sworn:
            m.morale += 1
        m.morale = max(0, min(MORALE_MAX, m.morale))
        if not m.sworn and m.bond_level >= m.LOYAL:
            if ui.confirm("%s has fought beside you long enough to trust you. Accept its oath? (Sworn: half "
                          "wages, and it never leaves.)" % m.name):
                m.sworn = True
                m.morale = MORALE_MAX
                out.append("{magenta}%s swears itself to you.{/}" % m.name)
        if m.sworn:
            continue
        if m.morale <= 0:
            if m.warned:
                leave(game, m)
                out.append("{red}%s has had enough and walks out, taking only its own arms.{/}" % m.name)
            else:
                m.warned = True
                out.append("{yellow}%s grumbles about how it's treated. Raise its morale before the next "
                           "trip ends, or it leaves.{/}" % m.name)
        else:
            m.warned = False
    # humanoids bound by force
    for m in [x for x in p.party if x.resentful]:        # (the Menagerie is locked)
        if m.geas or m.bond_level >= 1:
            m.resentful = False
            m.escape_warned = False
            out.append("{green}%s has stopped looking for the door.{/}" % m.name)
        elif not m.escape_warned:
            m.escape_warned = True
            out.append("{yellow}%s keeps watching the door. Fight beside it until it trusts you (Familiar), "
                       "or hold it with a Geas.{/}" % m.name)
        elif chance(ESCAPE_CHANCE):
            leave(game, m)
            if "risen" in m.traits:
                out.append("{red}%s remembers what it was, and what you made it. It turned on you in the night "
                           "and stalked off into the dark.{/}" % m.name)
            else:
                out.append("{red}%s slipped away in the night. It left your gear behind.{/}" % m.name)
    if not p.party and p.vault:
        p.party.append(p.vault.pop(0))
    if out:
        ui.dialog("The Broken Shield", "\n\n".join(out))
    return out


def on_bind(game, m):
    """A humanoid bound by force starts out resentful."""
    if hireable(m) and not m.wage:
        m.resentful = True


def band_offer(game, b):
    """After a war band breaks, a surviving follower may offer its sword."""
    if not (b.band and b.scattered):
        return None
    left = [m for m in b.foe_list[1:] if m.hp > 0 and m not in b.bound_all and hireable(m)]
    if not left:
        return None
    m = left[0]
    fee = fee_for(m) // 2
    p = game.player
    if p.gold < fee:
        return None
    if not game.ui.confirm("With its leader beaten, %s (Lv %d %s) lays down its weapon and offers its sword for "
                           "%d gold, then %d a trip. Hire it?" % (m.name, m.level, m.kind_name, fee, wage_for(m))):
        return None
    if not game.spend(fee):
        return None
    m.restore()
    m.wage, m.morale = wage_for(m), MORALE_START
    m.own_arms = [i for s, i in m.worn() if s != "gear"]
    m.attune_best()
    (p.party if len(p.party) < 6 else p.vault).append(m)
    p.dex(m.sid).update(seen=True, bound=True)
    game.ui.log("%s joins you as a hired sword." % m.label())
    from . import reputation as REP
    REP.change(game, REP.faction_of(m), +1, "you gave one of theirs work")
    return m


def status_line(m):
    """One line for a monster's sheet: hired, sworn, resentful or held by a Geas; or None."""
    if m.wage:
        if m.sworn:
            return "{magenta}Sworn to you{/} {gray}(%d gold a trip){/}" % (m.wage // 2)
        pips = "●" * m.morale + "○" * (MORALE_MAX - m.morale)
        warn = "  {red}(about to leave){/}" if m.warned else ""
        return "Hired sword: {yellow}%d gold{/} a trip   Morale {cyan}%s{/}%s" % (m.wage, pips, warn)
    if m.resentful:
        return "{yellow}Resentful{/}: may slip away in town until its bond is Familiar."
    if m.geas:
        return "{gray}Held by a Geas: it can't leave, but its bond grows slowly.{/}"
    from . import pacts as PA
    return PA.status_line(m)


def geas_item():
    return IT.ITEMS.get("geas_scroll")
