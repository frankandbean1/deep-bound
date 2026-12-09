"""The forge: one-of-a-kind gear with a D&D rarity, rolled properties and a name.

Every piece made here is unique (it doesn't stack) and gets an id starting with "@". Its whole description
lives in FORGED, which is saved with the game (see save_part / load_part).

Rarity, as in D&D, sets how magical a piece is:

    Common      ordinary arms (a sellsword's spear)                          no bonus, no properties
    Uncommon    +1 arms, or a trinket with one minor property                one property
    Rare        +1 arms with a strong property                               one, stronger
    Very Rare   +2 arms with two properties, and a name of its own           two
    Legendary   +3 arms with three properties, and a name of its own         three, strongest

Arms taken from a foe carry its name: "Gorolf's Halberd", "Ogre's Greatclub".
"""
import itertools

from .core import RNG, ABILS, weighted_choice

RARITIES = ["Common", "Uncommon", "Rare", "Very Rare", "Legendary"]
TIER = {r: i for i, r in enumerate(RARITIES)}
PLUS = {"Common": 0, "Uncommon": 1, "Rare": 1, "Very Rare": 2, "Legendary": 3}
NPROPS = {"Common": 0, "Uncommon": 1, "Rare": 1, "Very Rare": 2, "Legendary": 3}
PRICE_MULT = {"Common": 1, "Uncommon": 3, "Rare": 7, "Very Rare": 16, "Legendary": 40}
TRINKET_FORMS = ["Ring", "Amulet", "Cloak", "Bracers", "Belt", "Boots", "Circlet", "Charm"]
TRINKET_PRICE = 150
ABIL_WORD = {"STR": "Strength", "DEX": "Dexterity", "CON": "Health", "INT": "Intellect", "WIS": "Insight",
             "CHA": "Command"}
ELEMENTS = {"fire": ("Flaming", "of Embers", "fire"), "cold": ("Frost", "of Winter", "cold"),
            "lightning": ("Shocking", "of Storms", "storm"), "thunder": ("Thundering", "of Thunder", "storm"),
            "poison": ("Venomous", "of the Viper", "venom"), "radiant": ("Holy", "of Dawn", "dawn"),
            "necrotic": ("Dread", "of the Grave", "grave"), "acid": ("Corroding", "of the Ooze", "venom")}
RESIST_TYPES = ["fire", "cold", "lightning", "poison", "necrotic", "acid", "radiant", "thunder", "psychic"]


# ---------------------------------------------------------------- properties
# Each property: the kinds it can go on, the lowest rarity tier it appears at, its words, and its effect at
# tier t (1 Uncommon .. 4 Legendary). Effects use the same fields as traits (see traits.toml).
def _rider(e):
    return dict(kinds=("weapon", "gear"), min=1, adj=ELEMENTS[e][0], suffix=ELEMENTS[e][1], theme=ELEMENTS[e][2],
                effect=lambda t, e=e: dict(rider=e),
                text=lambda t, e=e: "its hits add 1d4 %s" % e)


PROPS = {"rider_" + e: _rider(e) for e in ELEMENTS}
PROPS.update({
    "keen": dict(kinds=("weapon",), min=2, adj="Keen", suffix="of Sharpness", theme="iron",
                 effect=lambda t: dict(crit=1), text=lambda t: "critical hits on 19-20"),
    "vicious": dict(kinds=("weapon",), min=1, adj="Vicious", suffix="of Slaying", theme="blood",
                    effect=lambda t: dict(dmg=t), text=lambda t: "+%d damage" % t),
    "accurate": dict(kinds=("weapon", "gear"), min=1, adj="True", suffix="of Accuracy", theme="hawk",
                     effect=lambda t: dict(hit=1 + t // 3), text=lambda t: "+%d to hit" % (1 + t // 3)),
    "vampiric": dict(kinds=("weapon",), min=3, adj="Vampiric", suffix="of the Leech", theme="grave",
                     effect=lambda t: dict(flags=["vampiric"]), text=lambda t: "heals a quarter of the melee damage "
                                                                                "it deals"),
    "swift": dict(kinds=("weapon", "armor", "gear"), min=1, adj="Swift", suffix="of Speed", theme="wind",
                  effect=lambda t: dict(init=1 + t), text=lambda t: "+%d initiative" % (1 + t)),
    "mighty": dict(kinds=("weapon", "gear"), min=1, adj="Mighty", suffix="of Might", theme="giant",
                   effect=lambda t: dict(mods=dict(STR=1 + t // 2)), text=lambda t: "+%d STR" % (1 + t // 2)),
    "fortified": dict(kinds=("armor", "shield", "gear"), min=1, adj="Fortified", suffix="of Endurance",
                      theme="stone", effect=lambda t: dict(hp_pct=5 + 5 * t),
                      text=lambda t: "+%d%% max HP" % (5 + 5 * t)),
    "warding": dict(kinds=("armor", "shield", "gear"), min=1, adj="Blessed", suffix="of Warding", theme="dawn",
                    effect=lambda t: dict(saves=min(3, 1 + t // 2)),
                    text=lambda t: "+%d to every saving throw" % min(3, 1 + t // 2)),
    "sturdy": dict(kinds=("armor", "shield", "gear"), min=2, adj="Sturdy", suffix="of Protection", theme="stone",
                   effect=lambda t: dict(ac=1 + t // 4), text=lambda t: "+%d AC" % (1 + t // 4)),
    "spiked": dict(kinds=("armor", "shield"), min=2, adj="Spiked", suffix="of Thorns", theme="blood",
                   effect=lambda t: dict(flags=["thorny"]), text=lambda t: "melee attackers take 1d4 per tier piercing"),
    "hardy": dict(kinds=("armor", "gear"), min=1, adj="Stalwart", suffix="of Fortitude", theme="giant",
                  effect=lambda t: dict(mods=dict(CON=1 + t // 2)), text=lambda t: "+%d CON" % (1 + t // 2)),
    "lucky": dict(kinds=("gear", "shield"), min=2, adj="Lucky", suffix="of Fortune", theme="gold",
                  effect=lambda t: dict(flags=["lucky"]), text=lambda t: "rerolls natural 1s"),
    "learning": dict(kinds=("gear",), min=1, adj="Scholar's", suffix="of Learning", theme="star",
                     effect=lambda t: dict(xp=round(1.1 + 0.05 * t, 2)),
                     text=lambda t: "%d%% more experience" % round(10 + 5 * t)),
})
for _a in ABILS:
    if _a != "STR":
        PROPS["stat_" + _a] = dict(kinds=("gear",), min=1, adj="", suffix="of " + ABIL_WORD[_a], theme="star",
                                   effect=lambda t, a=_a: dict(mods={a: 1 + t // 2}),
                                   text=lambda t, a=_a: "+%d %s" % (1 + t // 2, a))
for _e in RESIST_TYPES:
    PROPS["resist_" + _e] = dict(kinds=("armor", "shield", "gear"), min=1, adj="Warded",
                                 suffix="of %s Resistance" % _e.capitalize(), theme=ELEMENTS.get(_e, ("", "", "stone"))[2],
                                 effect=lambda t, e=_e: dict(resist=[e]),
                                 text=lambda t, e=_e: "resists %s" % e)

PROPER_START = {"fire": ["Ember", "Cinder", "Flame", "Ash", "Sun"], "cold": ["Frost", "Rime", "Winter", "Ice"],
                "storm": ["Storm", "Thunder", "Gale"], "venom": ["Venom", "Viper", "Bile"],
                "dawn": ["Dawn", "Light", "Halo", "Oath"], "grave": ["Grave", "Doom", "Night", "Dusk"],
                "iron": ["Iron", "Steel", "Edge"], "blood": ["Blood", "Red", "Grim"], "hawk": ["Hawk", "True"],
                "wind": ["Wind", "Swift"], "giant": ["Giant", "Titan", "Bear"], "stone": ["Stone", "Deep", "Old"],
                "gold": ["Gold", "Fortune", "Coin"], "star": ["Star", "Moon", "Sage"]}
PROPER_END = {"weapon": ["fang", "bane", "brand", "bite", "edge", "reaver", "song", "cleaver", "maw"],
              "armor": ["guard", "ward", "mantle", "hide", "shell", "plate"],
              "shield": ["wall", "guard", "ward", "bulwark"],
              "gear": ["heart", "eye", "star", "tear", "knot", "sigil"]}


# ---------------------------------------------------------------- the registry
FORGED = {}
_seq = itertools.count(1)


def is_forged(iid):
    return isinstance(iid, str) and iid.startswith("@")


def _new_id():
    return "@%x" % next(_seq)


def register(d):
    """Add saved pieces to the registry (and keep new ids clear of them)."""
    global _seq
    top = 0
    for iid, it in (d or {}).items():
        FORGED[iid] = it
        if it.get("rarity") in ("Very Rare", "Legendary", "Artifact") and "attunement" not in it.get("desc", ""):
            it["desc"] = describe(it)           # (made before attunement)
        try:
            top = max(top, int(iid[1:], 16))
        except ValueError:
            pass
    nxt = next(_seq)
    _seq = itertools.count(max(nxt, top + 1))


def peek():
    """The number the next new piece will get (without using it up)."""
    global _seq
    n = next(_seq)
    _seq = itertools.count(n)
    return n


def resume(n):
    """Carry on numbering from n, as the save had it (so a replay forges the same ids as the run did)."""
    global _seq
    if n:
        _seq = itertools.count(int(n))


def lookup(iid):
    """A forged piece, or a harmless stand-in if it has gone missing."""
    it = FORGED.get(iid)
    if it is None:
        return dict(id=iid, name="Tarnished Trinket", kind="gear", price=1, use="field", rarity="Common",
                    desc="Gear: a battered keepsake. It does nothing.")
    return it


def save_part(save):
    """The forged pieces a save dict refers to (anything else is gone for good)."""
    used = set()

    def walk(x):
        if isinstance(x, str):
            if is_forged(x):
                used.add(x)
        elif isinstance(x, dict):
            for k, v in x.items():
                walk(k)
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(save)
    return {i: FORGED[i] for i in sorted(used) if i in FORGED}


# ---------------------------------------------------------------- making things
def roll_rarity(depth, magic=False):
    """A rarity for something found around this floor. magic=True: never Common."""
    table = [("Uncommon", 6 + 2 * depth), ("Rare", max(0.0, 1.2 * (depth - 3))),
             ("Very Rare", max(0.0, 0.5 * (depth - 10))), ("Legendary", max(0.0, 0.15 * (depth - 18)))]
    if not magic:
        table.insert(0, ("Common", 100))
    return weighted_choice(table)


def _props_for(kind, rarity, theme=None):
    t = TIER[rarity]
    n = NPROPS[rarity] if kind != "gear" else max(1, NPROPS[rarity])
    pool = [p for p, d in PROPS.items() if kind in d["kinds"] and d["min"] <= max(1, t)]
    out = []
    for _ in range(n):
        cand = [p for p in pool if p not in out and not (p.startswith("rider_") and any(
            o.startswith("rider_") for o in out)) and not (p.startswith("resist_") and any(
            o.startswith("resist_") for o in out)) and not (p.startswith("stat_") and any(
            o.startswith("stat_") for o in out))]
        if not cand:
            break
        out.append(RNG.choice(cand))
    return out


def _proper(kind, props):
    theme = PROPS[props[0]]["theme"] if props else "iron"
    start = RNG.choice(PROPER_START.get(theme, PROPER_START["iron"]))
    end = RNG.choice(PROPER_END[kind])
    return start + end


def _possessive(owner):
    return "%s'" % owner if owner.endswith("s") else "%s's" % owner


def _name(base_name, kind, rarity, props, owner, proper=""):
    first = PROPS[props[0]] if props else None
    adj = first["adj"] if first else ""
    suf = PROPS[props[1]]["suffix"] if len(props) > 1 else ""
    if first and (kind == "gear" or not adj or adj == "Warded"):
        adj, suf = (PROPS[props[1]]["adj"] if len(props) > 1 else ""), first["suffix"]
    core = " ".join(x for x in (adj, base_name, suf) if x)
    plus = " +%d" % PLUS[rarity] if PLUS[rarity] and kind != "gear" else ""
    owned = _possessive(owner) + " " if owner else ""
    if proper:
        tail = "%s %s" % (base_name, (first["suffix"] if first else "")) if kind == "gear" else base_name
        return "%s, %s%s%s" % (proper, owned, tail.strip(), plus)
    return "%s%s%s" % (owned, core, plus)


def describe(it):
    """The full description of a forged piece."""
    from . import items as IT
    head = "%s %s." % (it["rarity"], it.get("form", "").lower() or it.get("kind_word", it["kind"]))
    lines = [head]
    if it.get("base") in IT.ITEMS:
        lines.append(IT.ITEMS[it["base"]]["desc"])
    if it.get("plus") and it["kind"] != "gear":
        bonus = {"weapon": "+%d to hit and damage", "armor": "+%d AC", "shield": "+%d AC"}[it["kind"]]
        lines.append("Magic: " + bonus % it["plus"] + ".")
    t = max(1, TIER[it["rarity"]])
    for p in it.get("magic", []):
        lines.append("%s: %s." % (PROPS[p]["adj"] or PROPS[p]["suffix"].replace("of ", "").title(), PROPS[p]["text"](t)))
    if it.get("owner"):
        lines.append("Once %s." % _possessive(it["owner"]))
    if it["rarity"] in IT.ATTUNE_RARITIES:
        lines.append("Needs attunement: a monster attunes to one such piece at a time.")
    text = " ".join(lines)
    return ("Gear: " if it["kind"] == "gear" else "") + text


def forge(kind=None, base=None, rarity="Uncommon", owner="", depth=10):
    """Make a new piece and return its id. kind: weapon, armor, shield or gear (a trinket); base: the arms
    it is made from (an arms id; for arms only)."""
    from . import items as IT
    if base is not None:
        kind = IT.ITEMS[base]["kind"]
    if kind is None:
        kind = weighted_choice([("weapon", 4), ("armor", 3), ("shield", 1), ("gear", 4)])
    if kind != "gear" and base is None:
        top = max(0, depth)
        base = RNG.choice([i for i in IT.ARMS if IT.ITEMS[i]["kind"] == kind and not IT.ITEMS[i].get("focus")
                           and IT.ITEMS[i].get("unlock", 0) <= top + 3] or
                          [i for i in IT.ARMS if IT.ITEMS[i]["kind"] == kind])
    if kind == "gear" and rarity == "Common":
        rarity = "Uncommon"                     # (a trinket with no magic would just be a trinket)
    props = [] if rarity == "Common" else _props_for(kind, rarity)
    t = max(1, TIER[rarity])
    it = dict(kind=kind, rarity=rarity, magic=props, owner=owner, use="field", forged=True)
    if kind == "gear":
        form = RNG.choice(TRINKET_FORMS)
        it.update(form=form, price=TRINKET_PRICE * PRICE_MULT[rarity])
        base_name = form
    else:
        src = IT.ITEMS[base]
        for k, v in src.items():
            if k not in ("id", "name", "desc", "price", "unlock", "shop", "loot"):
                it[k] = v
        it.update(base=base, plus=PLUS[rarity], price=src["price"] * PRICE_MULT[rarity],
                  kind_word=src["name"].lower())
        base_name = src["name"].replace(" Armor", "") if kind == "armor" and src["name"].endswith(" Armor") \
            else src["name"]
    for p in props:
        for k, v in PROPS[p]["effect"](t).items():
            if k == "mods":
                m = dict(it.get("mods", {}))
                for a, n in v.items():
                    m[a] = m.get(a, 0) + n
                it["mods"] = m
            elif k in ("flags", "resist"):
                it[k] = sorted(set(it.get(k, [])) | set(v))
            elif k == "rider":
                it.setdefault("rider", v)
            else:
                it[k] = it.get(k, 0) + v
    proper = _proper(kind, props) if TIER[rarity] >= TIER["Very Rare"] else ""
    it["proper"] = proper
    it["base_name"] = base_name
    it["name"] = _name(base_name, kind, rarity, props, owner, proper)
    it["desc"] = describe(it)
    iid = _new_id()
    it["id"] = iid
    FORGED[iid] = it
    return iid


def claim(iid, owner):
    """Arms taken from a foe: name them after it. A plain piece becomes a Common one of its own."""
    if is_forged(iid):
        it = FORGED.get(iid)
        if it is not None and not it.get("owner") and owner:
            it["owner"] = owner
            it["name"] = _name(it["base_name"], it["kind"], it["rarity"], it.get("magic", []), owner,
                               it.get("proper", ""))
            it["desc"] = describe(it)
        return iid
    return forge(base=iid, rarity="Common", owner=owner)


def magic_chance(depth):
    """How often a piece a wild foe carries is magic: rarer near the top, more common deep down."""
    return min(0.45, 0.025 * depth)


GUARDIAN_RARITY = {5: "Uncommon", 10: "Rare", 15: "Rare", 20: "Very Rare", 25: "Legendary"}


def guardian_rarity(depth):
    if depth in GUARDIAN_RARITY:
        return GUARDIAN_RARITY[depth]
    return "Legendary" if depth > 25 else roll_rarity(depth, magic=True)


def kit_out(m, depth, guardian=False):
    """Some foes carry magic arms; a guardian's weapon always is. Each piece gets the foe's name."""
    owner = m.name
    for slot in ("weapon", "armor", "offhand"):
        iid = getattr(m, slot)
        if not iid or is_forged(iid):
            continue
        from . import items as IT
        if IT.ITEMS.get(iid, {}).get("focus"):
            continue
        if guardian and slot == "weapon":
            rarity = guardian_rarity(depth)
        elif RNG.random() < magic_chance(depth):
            rarity = roll_rarity(depth, magic=True)
        else:
            continue
        setattr(m, slot, forge(base=iid, rarity=rarity, owner=owner, depth=depth))
    m.attune_best()                             # (a foe attunes to its best piece, as yours do)
