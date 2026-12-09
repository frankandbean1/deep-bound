"""Build the new bestiary into deepbound/data/species.toml.

    python3 tools/roster.py          # rewrite the generated block in species.toml
    python3 tools/roster.py --check  # just report what would change

Hand-written choices come from tools/roster_spec.py; numbers from tools/data/creatures.json (made by
tools/mmextract.py from the Monster Manual). Only the block between the GENERATED markers in
species.toml is replaced, so anything written by hand above it (or a mod's species) is left alone. It also
rewrites the creature lists in CREDITS.md: which creatures come from the free SRD 5.2 and which only from
the Monster Manual (tools/data/srd.json says which is which).
"""
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from roster_spec import ROSTER          # noqa: E402
from roster_spec_extra import EXTRA_ROSTER     # noqa: E402

ROSTER = ROSTER + EXTRA_ROSTER
BOOKS = [("creatures.json", "mm"), ("creatures_volo.json", "volo"), ("creatures_mtof.json", "mtof")]

SPECIES_TOML = os.path.join(ROOT, "deepbound", "data", "species.toml")
# Monster Manual reactions the game plays (battle/reactions.py): parry turns a melee blow, deflect any attack
REACTIONS = {"Parry": "parry", "Sticky Shield": "parry", "Counterattack": "parry", "Psionic Defense": "deflect",
             "Uncanny Dodge": "deflect", "Deflect Missile": "deflect", "Limited Foresight": "deflect",
             "Protective Magic": "deflect", "Shield": "deflect", "Protection": "deflect"}
CREDITS_MD = os.path.join(ROOT, "CREDITS.md")
SRD_JSON = os.path.join(HERE, "data", "srd.json")
CREDITS_BEGIN = "<!-- BEGIN CREATURE LIST (tools/roster.py) -->\n"
CREDITS_END = "<!-- END CREATURE LIST -->\n"
BEGIN = "# ============================================== BEGIN GENERATED BESTIARY (tools/roster.py)\n"
END = "# ============================================== END GENERATED BESTIARY\n"

DTYPES = {"acid", "bludgeoning", "cold", "fire", "force", "lightning", "necrotic", "piercing", "poison", "psychic",
          "radiant", "slashing", "thunder"}
CONDS = {"blinded": "blinded", "charmed": "charmed", "frightened": "frightened", "paralyzed": "paralyzed",
         "petrified": "petrified", "poisoned": "poisoned", "prone": "prone", "restrained": "restrained",
         "stunned": "stunned", "unconscious": "asleep"}
SIZE_HD = {"Tiny": 6, "Small": 6, "Medium": 8, "Large": 10, "Huge": 12, "Gargantuan": 12}
ARMS = {"Dagger": "dagger", "Daggers": "dagger", "Club": "club", "Scimitar": "scimitar", "Shield": "shield",
        "Shortbow": "shortbow", "Shortsword": "shortsword", "Chain Shirt": "chain_shirt", "Spear": "spear",
        "Light Crossbow": "light_crossbow", "Sickle": "sickle", "Holy Symbol": "holy_symbol", "Mace": "mace",
        "Longbow": "longbow", "Heavy Crossbow": "heavy_crossbow", "Half Plate Armor": "half_plate",
        "Longsword": "longsword", "Greatsword": "greatsword", "Hide Armor": "hide", "Light Hammers": "light_hammer",
        "Javelins": "javelin", "Morningstar": "morningstar", "Studded Leather Armor": "studded_leather",
        "Leather Armor": "leather", "Greatclub": "greatclub", "Battleaxe": "battleaxe", "Greataxe": "greataxe",
        "Breastplate": "breastplate", "Splint Armor": "splint", "Chain Mail": "chain_mail",
        "Warhammer": "warhammer", "Wand": "arcane_wand", "Plate Armor": "plate", "Rapier": "rapier",
        "Hand Crossbow": "hand_crossbow", "Trident": "trident", "Handaxes": "handaxe", "Pike": "pike"}
ARMED_TYPES = ("Humanoid", "Giant")


def cr_num(cr):
    if "/" in str(cr):
        a, b = str(cr).split("/")
        return int(a) / int(b)
    return float(cr)


def ctype_of(c):
    t = c["type"]
    if t.startswith("swarm of"):
        t = t.split()[-1].rstrip("s")
        t = {"Beast": "Beast", "Monstrositie": "Monstrosity", "Fiend": "Fiend", "Undead": "Undead"}.get(t, t)
    t = t.split(" or ")[0]
    return {"Monstrositie": "Monstrosity"}.get(t, t)


def median_hp_by_cr(creatures):
    by = {}
    for c in creatures:
        by.setdefault(c["cr"], []).append(c["hp"])
    return {cr: statistics.median(v) for cr, v in by.items()}


def hit_die(c, med):
    size = c["size"].split(" or ")[-1]
    base = SIZE_HD.get(size, 8)
    ratio = c["hp"] / max(1, med[c["cr"]])
    return int(round(base * max(0.8, min(1.35, math.sqrt(ratio)))))


def mod(score):
    return (score - 10) // 2


def arms_ac(arms, dex):
    """The AC these arms give a creature with this DEX modifier (None without armour). Reads arms.toml
    directly, so a broken species.toml can't stop this tool from rewriting it."""
    import tomllib
    table = tomllib.load(open(os.path.join(ROOT, "deepbound", "data", "arms.toml"), "rb"))
    ac = None
    for a in arms:
        d = table[a]
        if d["kind"] == "armor":
            ac = d["armor_ac"] + {"light": dex, "medium": min(2, dex), "heavy": 0}[d["cat"]]
    shield = sum(table[a]["shield"] for a in arms if table[a]["kind"] == "shield")
    return ac, shield


def legres_of(c):
    for e in c.get("traits", []) + c.get("legendary", []):
        if e["name"].startswith("Legendary Resistance"):
            u = e.get("uses", "")
            return int(u.split("/")[0]) if u and u[0].isdigit() else 3
    return 0


def toml_val(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, str):
        return json.dumps(v)
    if isinstance(v, list):
        return "[" + ", ".join(toml_val(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{ " + ", ".join("%s = %s" % (k, toml_val(x)) for k, x in v.items()) + " }"
    raise TypeError(v)


def build():
    creatures = []
    for fname, book in BOOKS:
        for c in json.load(open(os.path.join(HERE, "data", fname), encoding="utf-8")):
            c["book"] = book
            creatures.append(c)
    by_name = {}
    for c in creatures:
        by_name.setdefault(c["name"], c)          # (the Monster Manual's version first)
    med = median_hp_by_cr(creatures)
    ids = {r["id"] for r in ROSTER}
    prevo = {}
    for r in ROSTER:
        if r.get("evo"):
            prevo[r["evo"][0]] = r["id"]

    def stage(sid):
        n = 1
        while sid in prevo:
            sid, n = prevo[sid], n + 1
        return n

    out = []
    problems = []
    for r in ROSTER:
        c = by_name.get(r["mm"])
        if c is None:
            problems.append("%s: no Monster Manual entry %r" % (r["id"], r["mm"]))
            continue
        ct = r.get("ctype") or ctype_of(c)
        tags = c.get("tags", "")
        gear = [ARMS[g] for g in c.get("gear", []) if g in ARMS]
        arms = r.get("arms", gear)
        kit = r.get("kit") or ("full" if ct in ARMED_TYPES or "Goblinoid" in tags or arms else "trinket")
        dex = mod(c["scores"][1])
        natural = c["ac"]
        if kit != "trinket" and arms:
            armor, shield = arms_ac(arms, dex)
            worn = (armor if armor is not None else 10 + dex) + shield
            natural = max(10 + dex, 10 + dex + (c["ac"] - worn))
        d = dict(name=r.get("name", c["name"]), glyph=r["glyph"], color=r["color"], gcolor=r["gcolor"], ctype=ct,
                 rarity=r["rarity"])
        if r["floors"]:
            d["floors"] = list(r["floors"])
        d.update(scores=c["scores"], hd=hit_die(c, med), ac=natural, cr=c["cr"], learnset=r["learnset"],
                 abilities=r["abilities"], hidden=r["hidden"])
        saves = [s for s in ("STR", "DEX", "CON", "INT", "WIS", "CHA") if s in c.get("saves", {})]
        if saves:
            d["saves"] = saves
        for key, src in (("res", "resist"), ("vul", "vuln"), ("imm", "immune")):
            v = [x for x in c.get(src, []) if x in DTYPES]
            if v:
                d[key] = v
        ci = sorted({CONDS[x] for x in c.get("cond_immune", []) if x in CONDS})
        if ci:
            d["cimm"] = ci
        if r.get("evo"):
            e = r["evo"]
            if e[0] not in ids:
                problems.append("%s: promotes to unknown %r" % (r["id"], e[0]))
            d["evo"] = dict(to=e[0], **e[1]) if isinstance(e[1], dict) else dict(to=e[0], level=e[1])
            if len(e) > 2:
                d["evo"]["bond"] = e[2]
            for t in d["evo"].get("alt", []):
                if t not in ids:
                    problems.append("%s: promotes to unknown %r" % (r["id"], t))
                prevo[t] = r["id"]
        if r.get("field"):
            d["field"] = r["field"]
        if r.get("wild"):
            d["wild"] = r["wild"]
        if stage(r["id"]) > 1:
            d["stage"] = stage(r["id"])
        lr = legres_of(c)
        if lr:
            d["legres"] = lr
        if r.get("boss"):
            d["boss"] = True
            d["minions"] = r["minions"]
            for mn in r["minions"]:
                for alt in mn.split("|"):
                    if alt not in ids:
                        problems.append("%s: minion %r is not a creature" % (r["id"], alt))
            if r.get("guard_hp"):
                d["guard_hp"] = r["guard_hp"]
        if "Individual" in c.get("treasure", []):
            d["purse"] = 1.3                # it carries coin: more gold when beaten
        if r.get("peoples"):
            d["peoples"] = r["peoples"]
        if r.get("event"):
            d["event"] = r["event"]
        if kit != "trinket":
            d["kit"] = kit
            if arms:
                d["arms"] = arms
        if ct == "Humanoid" and "peoples" not in d and r.get("peoples") is not False:
            d["peoples"] = True
        if r.get("names"):
            d["names"] = r["names"]
        if r.get("schools"):
            d["schools"] = r["schools"]
        rx = r.get("reactions") or sorted({REACTIONS[x["name"] if isinstance(x, dict) else x]
                                            for x in (c.get("reactions") or [])
                                            if (x["name"] if isinstance(x, dict) else x) in REACTIONS})
        if rx:
            d["reactions"] = rx
        if r.get("titles"):
            d["titles"] = r["titles"]
        d["art"] = r["art"]
        d["desc"] = r["desc"]
        out.append((r["id"], d))
    return out, problems


def render(entries):
    lines = [BEGIN, "# The new bestiary: D&D creatures (Monster Manual 2025 / SRD 5.2, Volo's Guide to Monsters,\n",
             "# Mordenkainen's Tome of Foes). Don't edit by hand: change tools/roster_spec.py (or\n",
             "# tools/roster_spec_extra.py) and run tools/roster.py.\n\n"]
    for sid, d in entries:
        lines.append("[%s]\n" % sid)
        for k, v in d.items():
            lines.append("%s = %s\n" % (k, toml_val(v)))
        lines.append("\n")
    lines.append(END)
    return "".join(lines)


def credits_block():
    """The creature lists for CREDITS.md, and the Monster Manual names the SRD list doesn't cover."""
    srd = json.load(open(SRD_JSON, encoding="utf-8"))
    extra = {r["mm"] for r in EXTRA_ROSTER}
    books = {}
    for fname, book in BOOKS[1:]:
        for c in json.load(open(os.path.join(HERE, "data", fname), encoding="utf-8")):
            books[c["name"]] = book
    known = set(srd["in_srd"]) | set(srd["monster_manual_only"]) | extra
    names = sorted({r["mm"] for r in ROSTER})
    free = [n for n in names if n in srd["in_srd"]]
    mm = [n for n in names if n in srd["monster_manual_only"]]
    volo = [n for n in names if n in extra and books.get(n) == "volo"]
    mtof = [n for n in names if n in extra and books.get(n) == "mtof"]
    out = [CREDITS_BEGIN,
           "### From the System Reference Document 5.2 (%d)\n\n" % len(free), ", ".join(free) + ".\n\n",
           "### From the Monster Manual (2025) only, not in the SRD (%d)\n\n" % len(mm), ", ".join(mm) + ".\n\n",
           "### From Volo's Guide to Monsters, not in the SRD (%d)\n\n" % len(volo), ", ".join(volo) + ".\n\n",
           "### From Mordenkainen's Tome of Foes, not in the SRD (%d)\n\n" % len(mtof), ", ".join(mtof) + ".\n",
           CREDITS_END]
    return "".join(out), [n for n in names if n not in known]


def main():
    entries, problems = build()
    cblock, unknown = credits_block()
    for n in unknown:
        problems.append("%s: say in tools/data/srd.json whether it is in the SRD" % n)
    for p in problems:
        print("PROBLEM:", p)
    text = open(SPECIES_TOML, encoding="utf-8").read()
    block = render(entries)
    if BEGIN in text:
        a = text.index(BEGIN)
        b = text.index(END) + len(END)
        new = text[:a] + block + text[b:]
    else:
        new = text.rstrip("\n") + "\n\n" + block
    if "--check" in sys.argv:
        print("%d creatures; species.toml would %s" % (len(entries), "change" if new != text else "stay the same"))
        return 1 if problems else 0
    with open(SPECIES_TOML, "w", encoding="utf-8") as f:
        f.write(new)
    credits = open(CREDITS_MD, encoding="utf-8").read()
    if CREDITS_BEGIN in credits:
        a, b = credits.index(CREDITS_BEGIN), credits.index(CREDITS_END) + len(CREDITS_END)
        with open(CREDITS_MD, "w", encoding="utf-8") as f:
            f.write(credits[:a] + cblock + credits[b:])
    print("%d creatures written" % len(entries))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
