"""Enemy binders: rivals with themed teams, trained harder the deeper they are, and rare Champions.

A binder's monsters are trained the way yours are (crafting.py, bonds), so deeper binders field
slightly tougher teams than the wild monsters around them. Wild monsters are left as they are.

  - Themed rivals: a Beastmaster brings beasts, a Gravebinder the dead, a Pact-Binder fiends...
    (or a mixed team, as before). Deeper down they bring more monsters, and train them harder: a better
    bond, an infusion or two, techniques practised or mastered, better aptitudes and magic arms.
  - Champions: rare, very strong binders found now and then on a floor, waiting for a challenger. A
    full team, levels above the floor, trained as hard as a binder can. You may decline. Beat one and you
    take a big purse, a fine piece of gear, a bundle of essences and the Champion's seal for your sheet.
"""
from .core import RNG, chance, weighted_choice
from . import species as SP

THEMES = {
    "beast": dict(titles=["Beastmaster", "Houndkeeper", "Beast-Tamer"], ctypes=("Beast", "Monstrosity"),
                  culture="human", colour="green"),
    "dead": dict(titles=["Gravebinder", "Bone-Caller", "Ossuary Keeper"], ctypes=("Undead",), culture="dark",
                 colour="magenta"),
    "fiend": dict(titles=["Pact-Binder", "Hellcaller", "Brimstone Binder"], ctypes=("Fiend",), culture="tiefling",
                  colour="red"),
    "web": dict(titles=["Web-Mistress", "Spider-Binder"], ctypes=("Monstrosity", "Beast", "Aberration"),
                keywords=("spider", "steeder", "chitine", "choldrith", "drider", "ettercap", "phase"), culture="drow",
                colour="magenta"),
    "forge": dict(titles=["Gearwright", "Forge-Binder", "Clockmaster"], ctypes=("Construct", "Elemental"),
                  culture="duergar", colour="yellow"),
    "green": dict(titles=["Grovekeeper", "Spore-Warden", "Thornbinder"], ctypes=("Plant", "Fey", "Ooze"),
                  culture="elf", colour="green"),
    "wyrm": dict(titles=["Wyrm-Sworn", "Scale-Binder", "Drakekeeper"], ctypes=("Dragon",), culture="dragonborn",
                 colour="red"),
    "mind": dict(titles=["Mind-Binder", "Star-Gazer", "Dreamwalker"], ctypes=("Aberration",), culture="gith",
                 colour="cyan"),
    "folk": dict(titles=["Captain", "Sellsword Binder", "Warleader"], ctypes=("Humanoid", "Giant"), culture="human",
                 colour="yellow"),
}

RIVAL_THEMED = 0.65             # how often a rival binder has a theme (else a mixed team)
CHAMPION_CHANCE = 0.06          # a Champion on a floor (from CHAMPION_FROM, never with a guardian)
CHAMPION_FROM = 4


def stage(depth, extra=0):
    """How hard a binder trains: 0 near the top, 1 from floor 6, 2 from 12, 3 from 18, 4 from 24 (+ extra)."""
    return min(5, depth // 6 + extra)


def themed_pool(depth, theme):
    from .dungeon import spawn_table
    t = THEMES[theme]
    kw = t.get("keywords")
    out = []
    for sid, w in spawn_table(min(depth + 1, 25)):
        s = SP.get(sid)
        root = s["ctype"].split(" (")[0]
        if kw:
            if any(k in sid for k in kw):
                out.append((sid, w))
        elif root in t["ctypes"]:
            out.append((sid, w))
    return out


def pick_team(depth, size, theme=None):
    """size monsters for a binder at this depth: of its theme where the floor has them, else any."""
    from .dungeon import roll_wild, wild_level
    from .monster import generate
    from . import forge as FG
    pool = themed_pool(depth, theme) if theme else []
    team = []
    for _ in range(size):
        if len(pool) >= 2:
            sid = weighted_choice(pool)
            m = generate(sid, wild_level(depth, SP.get(sid)["rarity"]), floor=depth)
            FG.kit_out(m, depth)
        else:
            m = roll_wild(depth)
        team.append(m)
    return team


def train(m, depth, extra=0):
    """Train a binder's monster for this depth: a level or more over the wild ones, then (deeper) better
    aptitudes, a bond, infusions and practised techniques."""
    from . import crafting as CR
    st = stage(depth, extra)
    m.level = min(20, m.level + 1 + depth // 12 + extra)
    if st >= 1:
        m.apt = {a: max(v, 0) for a, v in m.apt.items()}        # (a binder keeps the promising ones)
    if st >= 3:
        m.apt = {a: max(v, 1) for a, v in m.apt.items()}
    m.bond = [0, 15, 15, 40, 80, 80][st]
    want = (st >= 2) + (st >= 4)
    own = CR.essence_of(m)
    for tier in (1, 2)[:want]:
        opts = [i for i, d in CR.INFUSIONS.items() if d["tier"] == tier and i not in m.infusions]
        mine = [i for i in opts if CR.INFUSIONS[i]["essence"] == own]
        if opts and len(m.infusions) < CR.slots(m):
            m.infusions.append(RNG.choice(mine or opts))
    if st >= 2:
        m.tech_xp = {t: (CR.MASTERED if st >= 4 else CR.PRACTISED) for t in m.techs}
    m.attune_best()
    m.restore()
    return m


def binder_name(theme, champion=False):
    from . import names as NM
    culture = THEMES[theme]["culture"] if theme else "human"
    given, surname = NM.name_for(culture)
    title = RNG.choice(THEMES[theme]["titles"]) if theme else ""
    name = ("%s %s" % (title, given)) if title else given
    return ("Champion " + given if champion else name), title


def make_rival_team(depth, corvin=False):
    """(theme, name, team) for a rival binder on this floor."""
    size = min(6, 1 + depth // 5 + (1 if corvin else 0))
    if corvin:
        size = {3: 2, 8: 3, 13: 4, 18: 5, 23: 6}.get(depth, size)
    theme = None if corvin or not chance(RIVAL_THEMED) else RNG.choice(sorted(THEMES))
    team = [train(m, depth, 1 if corvin else 0) for m in pick_team(depth, max(1, size), theme)]
    name = binder_name(theme)[0] if theme else ""
    return theme, name, team


def make_champion(depth, x, y):
    """A Champion waiting for a challenger: a full, hard-trained, themed team, and a big prize."""
    from .dungeon import Entity
    theme = RNG.choice(sorted(THEMES))
    size = 4 if depth < 8 else (5 if depth < 14 else 6)
    team = [train(m, depth, 2) for m in pick_team(depth, size, theme)]
    name, title = binder_name(theme, champion=True)
    data = dict(npc="champion", name=name, title=title, theme=theme, team=team, reward=150 + depth * 40,
                double=depth >= 8,
                quote=RNG.choice(["I don't fight just anyone. Are you anyone?",
                                  "Champions don't come looking. They wait. I've been waiting for you.",
                                  "Beat me and the deep will know your name. Lose, and it'll forget it."]),
                quote_lose="...Well. It seems the deep has a new name to learn. Take this. You earned it.")
    return Entity("npc", x, y, "@", THEMES[theme]["colour"], data)


def champion_level(team):
    return max(m.level for m in team) if team else 0
