"""Turn a monster book's markdown export into compact stat facts for building Deepbound's roster.

    python3 tools/mmextract.py BOOK.md tools/data/creatures.json        # the Monster Manual (2025)
    python3 tools/mmextract.py VOLO.md tools/data/creatures_volo.json   # older books' stat blocks work too

Keeps numbers and names only: scores, AC, HP, CR, speeds, saves, resistances, gear, and for each action
its kind, attack bonus, damage dice and types, saving throw, uses, and the conditions it mentions. No
descriptive text is kept. The game never reads the result; it is a reference for writing species.toml.
"""
import json
import re
import sys

CONDITIONS = ["Blinded", "Charmed", "Deafened", "Exhaustion", "Frightened", "Grappled", "Incapacitated",
              "Invisible", "Paralyzed", "Petrified", "Poisoned", "Prone", "Restrained", "Stunned",
              "Unconscious"]
ABBR = {"Str": "STR", "Dex": "DEX", "Con": "CON", "Int": "INT", "Wis": "WIS", "Cha": "CHA"}
SECTIONS = {"Actions": "actions", "Bonus Actions": "bonus", "Reactions": "reactions",
            "Legendary Actions": "legendary", "Traits": "traits"}
DMG_RE = re.compile(r"\((\d+d\d+(?: ?[+-] ?\d+)?)\) (\w+) damage")
FLAT_RE = re.compile(r"\b(\d+) (\w+) damage")


def split_list(s):
    return [x.strip().lower() for x in re.split(r"[,;]", s) if x.strip()]


def parse_entry(name, text):
    e = {"name": name}
    m = re.match(r"(.+?) \((.+)\)$", name)
    if m:
        e["name"], e["uses"] = m.group(1), m.group(2)
    m = re.search(r"\*(Melee|Ranged|Melee +or Ranged) Attack Roll:\* +([+-]\d+)", text) or \
        re.search(r"\*(Melee|Ranged|Melee +or Ranged) (?:Weapon|Spell) Attack:\* +([+-]\d+) to hit", text)
    if m:                                   # (2025 "Attack Roll: +5", or older "Weapon Attack: +5 to hit")
        e["attack"] = re.sub(r"\s+", " ", m.group(1)).lower()
        e["bonus"] = int(m.group(2))
    m = re.search(r"\*(\w+) Saving Throw:\*:? *DC (\d+)", text)
    if m:
        e["save"] = m.group(1)[:3].upper()
        e["dc"] = int(m.group(2))
    else:
        m = re.search(r"DC (\d+) (Strength|Dexterity|Constitution|Intelligence|Wisdom|Charisma) saving throw", text)
        if m:                               # (older books: "must succeed on a DC 15 Wisdom saving throw")
            e["save"] = m.group(2)[:3].upper()
            e["dc"] = int(m.group(1))
    dmg = [(d.replace(" ", ""), t.lower()) for d, t in DMG_RE.findall(text)]
    if dmg:
        e["damage"] = dmg
    conds = [c for c in CONDITIONS if c in text]
    if conds:
        e["conditions"] = conds
    if name.startswith("Multiattack"):
        e["multi"] = re.findall(r"(one|two|three|four|five|six) ([A-Z][\w' ]+?) attacks?", text)
    if name.startswith(("Spellcasting", "Innate Spellcasting")) or "casts one of the following" in text:
        m = re.search(r"using (\w+) as the spellcasting ability \(spell save DC (\d+)", text)
        if m:
            e["cast_stat"], e["dc"] = m.group(1)[:3].upper(), int(m.group(2))
        spells = {}
        parts = re.split(r"(At will|\d/[Dd]ay(?: each)?):", text)
        for freq, lst in zip(parts[1::2], parts[2::2]):
            spells[freq.lower()] = re.findall(r"\*([^*]+)\*", lst)
        if not spells:                      # (older books: "Cantrips (at will): *fire bolt*", "1st level (2 slots): ...")
            clean = re.sub(r"\*\*(?=[,\s]|$)", "*", text)          # (a footnote star after a spell: "*fireball**")
            names = [x.strip() for x in re.findall(r"\*([^*]+)\*", clean)
                     if not x.strip().endswith(":") and 2 < len(x.strip()) < 40 and "," not in x]
            if names:
                spells["prepared"] = names
        if spells:
            e["spells"] = spells
    if "regains" in text and "Hit Points" in text and "start of" in text:
        e["regenerates"] = True
    return e


def extract(path):
    lines = open(path, encoding="utf-8").read().split("\n")
    out, cur, fam, hab, tre, sec = [], None, None, "", "", None
    entry, buf = None, []

    def flush():
        nonlocal entry, buf
        if cur is not None and entry is not None:
            cur.setdefault(sec or "traits", []).append(parse_entry(entry, " ".join(buf)))
        entry, buf = None, []

    for i, line in enumerate(lines):
        if i > 700 and re.match(r"^# (.+)$", line) and not line.startswith("# Monsters"):
            flush()
            fam, hab, tre, cur = line[2:].strip(), "", "", None
            continue
        m = re.match(r"^- \*\*Habitat:\*\* (.+)$", line)
        if m:
            hab = m.group(1).strip()
            continue
        m = re.match(r"^- \*\*Treasure:\*\* (.+)$", line)
        if m:
            tre = m.group(1).strip()
            continue
        m = re.match(r"^>## (.+)$", line)
        if m:
            flush()
            cur = {"name": m.group(1).strip(), "family": fam,
                   "habitat": [h.strip() for h in hab.split(",") if h.strip()],
                   "treasure": [t.strip() for t in tre.split(",") if t.strip()]}
            sec = "traits"
            out.append(cur)
            continue
        if cur is None:
            continue
        if not line.startswith(">"):
            flush()
            cur = None
            continue
        body = line[1:].strip()
        m = re.match(r"^\*(.+?) (\w+(?: \(.+?\))?|swarm of .+?)[,;] (.+)\*$", body)
        if m and "size" not in cur:
            size_type = re.split(r"[,;] (?=[^,;]*$)", body.strip("*"), maxsplit=1)
            st = size_type[0]
            cur["alignment"] = size_type[1]
            sm = re.match(r"^((?:Tiny|Small|Medium|Large|Huge|Gargantuan)(?: or (?:Tiny|Small|Medium|Large|Huge|Gargantuan))?) (.+)$", st)
            if sm:
                cur["size"], t = sm.group(1), sm.group(2)
            else:
                cur["size"], t = "Medium", st
            tm = re.match(r"^(.+?) \((.+)\)$", t)
            cur["type"], cur["tags"] = (tm.group(1), tm.group(2)) if tm else (t, "")
            continue
        m = re.match(r"^- \*\*(.+?)\*\* (.+)$", body)
        if m:
            k, v = m.groups()
            if k == "Armor Class":
                cur["ac"] = int(re.match(r"\d+", v).group())
            elif k == "Hit Points":
                hm = re.match(r"(\d+)(?: \((.+?)\))?", v)
                cur["hp"] = int(hm.group(1))
                cur["hp_dice"] = (hm.group(2) or "").replace(" ", "")
            elif k == "Speed":
                sp = {}
                for part in v.split(","):
                    pm = re.match(r"\s*(?:([A-Za-z]+) )?(\d+) ft", part)
                    if pm:
                        sp[(pm.group(1) or "walk").lower()] = int(pm.group(2))
                cur["speed"] = sp
                if "hover" in v:
                    cur["hover"] = True
            elif k == "Initiative":
                cur["init"] = int(re.match(r"[+-]?\d+", v).group())
            elif k == "Saving Throws":
                cur["saves"] = {ABBR[a]: int(b) for a, b in re.findall(r"(\w{3}) ([+-]\d+)", v)}
            elif k == "Skills":
                cur["skills"] = {a.strip(): int(b) for a, b in re.findall(r"([A-Z][\w ]+?) ([+-]\d+)", v)}
            elif k == "Damage Resistances":
                cur["resist"] = split_list(v)
            elif k == "Damage Vulnerabilities":
                cur["vuln"] = split_list(v)
            elif k == "Immunities":
                dmg, _, cond = v.partition(";")
                if dmg and dmg.split(",")[0].strip() in CONDITIONS:
                    dmg, cond = "", v
                cur["immune"] = split_list(dmg)
                cur["cond_immune"] = split_list(cond)
            elif k == "Senses":
                cur["senses"] = v
            elif k == "Languages":
                cur["languages"] = v
            elif k == "Challenge":
                cm = re.match(r"[\d/]+", v)
                cur["cr"] = cm.group() if cm else "0"          # ("None": a summoned shape, not a creature)
                xm = re.search(r"XP ([\d,]+)", v)
                cur["xp"] = int(xm.group(1).replace(",", "")) if xm else 0
                if "in lair" in v:
                    cur["lair"] = True
            elif k == "Gear":
                cur["gear"] = re.findall(r"\*([^*]+)\*", v)
            continue
        m = re.match(r"^\|(\d+) \([+-]\d+\)\|", body)
        if m:
            cur["scores"] = [int(x) for x in re.findall(r"(\d+) \([+-]\d+\)", body)][:6]
            continue
        m = re.match(r"^### (.+)$", body)
        if m:
            flush()
            sec = SECTIONS.get(m.group(1).strip(), m.group(1).strip().lower())
            continue
        m = re.match(r"^\*\*\*(.+?)\.\*\*\* ?(.*)$", body)
        if m:
            flush()
            entry, buf = m.group(1), [m.group(2)]
            continue
        if entry is not None:
            buf.append(body)
    flush()
    return out


if __name__ == "__main__":
    data = extract(sys.argv[1])
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    print(len(data), "creatures")
