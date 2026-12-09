"""Creatures from Volo's Guide to Monsters and Mordenkainen's Tome of Foes, written for Deepbound.

Only creatures that belong in a dungeon are here, or ones a special event can bring into one (event=...:
"captive" for creatures led in chains by slavers, "rift" for creatures that step through a planar tear).
Demon princes and archdevils are guardians of the Endless Below only (deep=True). Left out on purpose:
farm and sea animals, most dinosaurs, sky and frost giants, and the vast elementals of the outer planes.

X(book name, floors, rarity, portrait, glyph, colour, gleaming colour, description, **extras)

The numbers come from tools/data/creatures_volo.json and creatures_mtof.json (tools/mmextract.py). A first
draft of each creature's techniques and abilities is worked out from its stat block (draft() below: its
attacks, saving throws, spells and traits, mapped onto Deepbound's techniques); learn= and abilities= /
hidden= override the draft where a creature needs a hand. Every description is our own.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
STATS = {}
for _f in ("creatures_volo.json", "creatures_mtof.json"):
    for _c in json.load(open(os.path.join(HERE, "data", _f), encoding="utf-8")):
        STATS[_c["name"]] = _c

EXTRA_ROSTER = []

# ---------------------------------------------------------------- drafting techniques and abilities
SPELL_TECH = {
    "fire bolt": "fire_bolt", "ray of frost": "ray_of_frost", "shocking grasp": "shocking_grasp",
    "chill touch": "chill_touch", "eldritch blast": "eldritch_blast", "poison spray": "poison_spray",
    "acid splash": "acid_splash", "sacred flame": "sacred_flame", "vicious mockery": "vicious_mockery",
    "magic missile": "magic_missile", "burning hands": "burning_hands", "thunderwave": "thunderwave",
    "sleep": "lullaby", "charm person": "charm", "hold person": "hold", "hold monster": "hold", "fear": "cause_fear",
    "scorching ray": "scorching_ray", "shatter": "shatter", "fireball": "fireball", "lightning bolt": "lightning_bolt",
    "chain lightning": "lightning_bolt", "finger of death": "finger_of_death", "disintegrate": "disintegrate",
    "blight": "enervate", "inflict wounds": "inflict_wounds", "guiding bolt": "guiding_bolt",
    "spiritual weapon": "spiritual_weapon", "guardian of faith": "spiritual_weapon", "cure wounds": "cure_wounds",
    "healing word": "cure_wounds", "mass cure wounds": "cure_wounds", "heal": "cure_wounds", "shield": "shield",
    "blur": "blur", "mirror image": "blur", "haste": "haste", "faerie fire": "faerie_fire", "entangle": "entangle",
    "evard's black tentacles": "entangle", "web": "web", "stinking cloud": "stinking_cloud", "bane": "bane",
    "bestow curse": "bane", "bless": "bless", "shield of faith": "shield_of_faith", "vampiric touch": "vampiric_touch",
    "phantasmal killer": "nightmare", "phantasmal force": "nightmare", "dominate person": "charm",
    "dominate monster": "charm", "suggestion": "charm", "confusion": "hypnotic_pattern",
    "hypnotic pattern": "hypnotic_pattern", "command": "goad", "eyebite": "cause_fear", "chromatic orb": "chromatic_orb",
    "witch bolt": "storm_lash", "dispel magic": "dispel", "counterspell": "dispel", "darkness": "blindness",
    "contagion": "rotting_touch", "melf's acid arrow": "acid_spit", "telekinesis": "telekinetic_thrust",
    "slow": "slow_spell", "power word stun": "power_word_stun", "prismatic spray": "prismatic_spray",
    "crown of madness": "maddening_gibber", "tasha's hideous laughter": "dazzling_trick", "flame strike": "sunburst",
    "hunger of hadar": "cause_fear", "arms of hadar": "necrotic_ray", "hellish rebuke": "ignite",
}
BREATH = {"fire": "fire_breath", "cold": "frost_breath", "lightning": "lightning_breath", "acid": "acid_breath",
          "poison": "poison_breath", "necrotic": "necrotic_breath"}
SAVE_DMG = {"fire": "burning_hands", "cold": "rime_bite", "thunder": "thunderwave", "psychic": "mind_blast",
            "necrotic": "rot_spores", "poison": "poison_spray", "lightning": "lightning_bolt", "acid": "acid_splash",
            "radiant": "sacred_flame", "bludgeoning": "earth_tremor", "force": "telekinetic_thrust",
            "piercing": "verdant_cataclysm", "slashing": "wing_buffet"}
SAVE_COND = {"Frightened": "cause_fear", "Charmed": "charm", "Paralyzed": "hold", "Restrained": "web",
             "Stunned": "mind_blast", "Poisoned": "stinking_cloud", "Blinded": "blindness", "Unconscious": "lullaby",
             "Prone": "tail_sweep", "Petrified": "petrify_gaze"}
RANGED = {"fire": "fire_bolt", "cold": "ray_of_frost", "lightning": "storm_lash", "necrotic": "necrotic_ray",
          "psychic": "leech", "radiant": "guiding_bolt", "force": "eldritch_blast", "acid": "acid_spit",
          "poison": "vile_slime", "thunder": "thunderwave", "piercing": "thorn_volley", "bludgeoning": "stone_toss",
          "slashing": "thorn_volley"}
RIDER = {"poison": "venom_fang", "fire": "flame_fang", "necrotic": "life_drain", "acid": "acidic_touch",
         "cold": "rime_bite", "lightning": "shocking_grasp", "psychic": "umbral_strike", "radiant": "radiant_smite",
         "thunder": "shatter", "force": "phase_strike"}
TRAIT_ABILITY = {
    "Magic Resistance": "magic_resistance", "Regeneration": "regeneration", "Spider Climb": "web_walker",
    "Web Walker": "web_walker", "Web Sense": "web_walker", "Fey Ancestry": "fey_ancestry", "Keen Smell": "keen_senses",
    "Keen Hearing and Smell": "keen_senses", "Keen Sight": "keen_senses", "Uncanny Smell": "keen_senses",
    "Pack Tactics": "pack_tactics", "Overbearing Pack": "pack_tactics", "Charge": "charge", "Pounce": "charge",
    "Aggressive": "charge", "Devil's Sight": "devils_sight", "Rampage": "rampage", "False Appearance": "false_appearance",
    "Plant Camouflage": "false_appearance", "Siege Monster": "siege_monster", "Shadow Stealth": "shadowmeld",
    "Incorporeal Movement": "incorporeal", "Amorphous": "amorphous", "Fey Step": "blink", "Flyby": "flyby",
    "Poisonous Skin": "poison_skin", "Evasion": "nimble_escape", "Cunning Action": "nimble_escape",
    "Reckless": "brute", "Martial Fury": "brute", "Stench": "stench", "Swarm": "swarm",
    "Telepathic Hub": "telepathic", "Telepathic Shroud": "telepathic", "Psychic Defense": "mind_shield",
    "Illumination": "luminous", "Duergar Resilience": "stalwart", "Indomitable": "stalwart",
    "Mental Fortitude": "mind_shield", "Turn Resistance": "undead_fortitude", "Rejuvenation": "rebirth",
    "Death Throes": "death_burst", "Death Burn": "death_burst", "Death Flash": "death_burst", "War Magic": "spellsurge",
    "Shapechanger": "shapechanger", "Martial Advantage": "martial_advantage", "Relentless": "relentless",
    "Grappler": "grappler", "Chameleon Skin": "chameleon_skin", "Soul Feeding": "soul_eater",
    "Freedom of Movement": "unbound", "Ethereal Sight": "true_sight", "Ambusher": "opportunist", "Low Cunning": "opportunist", "Tunneler": "sure_footed",
    "Standing Leap": "swift", "Extraordinary Leap": "swift", "Immutable Form": "stone_skin",
    "Engine of Pain": "menacing", "Stunning Gaze": "menacing", "Death Gaze": "menacing",
    "Lightning Blood": "static_body", "Adhesive Filament": "adhesive", "Boggle Oil": "adhesive",
    "Two Heads": "two_heads", "Heated Body": "heated_body", "Unarmored Defense": "nimble_escape",
}
TYPE_ABILITIES = {
    "Aberration": ["telepathic", "gibbering", "spell_mirror"], "Beast": ["keen_senses", "pack_tactics", "blood_frenzy"],
    "Construct": ["stone_skin", "stalwart", "overclock"], "Dragon": ["menacing", "thick_hide", "dragons_hoard"],
    "Elemental": ["heated_body", "stone_skin", "static_body"], "Fey": ["fey_ancestry", "blink", "jinx"],
    "Fiend": ["devils_sight", "magic_resistance", "menacing"], "Giant": ["brute", "siege_monster", "thick_hide"],
    "Humanoid": ["stalwart", "opportunist", "lucky"], "Monstrosity": ["thick_hide", "savage", "keen_senses"],
    "Ooze": ["amorphous", "acidic_body", "regeneration"], "Plant": ["verdant_mend", "false_appearance", "thorny_body"],
    "Undead": ["undead_fortitude", "menacing", "chilling_aura"], "Celestial": ["radiant_aura", "magic_resistance", "luminous"],
}
TYPE_TECHS = {                               # (what a creature of each type falls back on: at least four in all)
    "Aberration": ["psychic_needle", "mind_blast", "leech", "dodge"], "Beast": ["bite", "dodge", "quick_strike", "pounce"],
    "Construct": ["slam", "harden", "twin_slam", "dodge"], "Dragon": ["bite", "claw", "tail_sweep", "frightful_presence"],
    "Elemental": ["slam", "harden", "twin_slam", "dodge"], "Fey": ["charm", "faerie_fire", "dodge", "vicious_mockery"],
    "Fiend": ["claw", "cause_fear", "bite", "reckless_attack"], "Giant": ["slam", "stone_toss", "reckless_attack", "goad"],
    "Humanoid": ["weapon_attack", "dodge", "goad", "second_wind"], "Monstrosity": ["bite", "claw", "pounce", "dodge"],
    "Ooze": ["acidic_touch", "engulf", "harden", "wriggle"], "Plant": ["vine_lash", "entangle", "barkskin", "thorn_volley"],
    "Undead": ["chill_touch", "cause_fear", "life_drain", "dodge"], "Celestial": ["radiant_smite", "cure_wounds", "bless", "dodge"],
}


def ctype_root(c):
    t = c["type"]
    if t.startswith("swarm of"):
        t = t.split()[-1].rstrip("s")
        t = {"Monstrositie": "Monstrosity"}.get(t, t)
    return t


def melee_tech(a, armed):
    n = a["name"].lower()
    dt = a["damage"][0][1] if a.get("damage") else "bludgeoning"
    if armed and dt in ("piercing", "slashing", "bludgeoning") and not re.search(r"bite|claw|talon|tentacle|slam|fist|tail|sting|horn|gore|tongue|hoof", n):
        return "weapon_attack"
    if "bite" in n or "fang" in n or "jaws" in n:
        return "bite"
    if "sting" in n or "stinger" in n:
        return "barbed_sting"
    if "horn" in n or "gore" in n or "tusk" in n:
        return "gore"
    if "tentacle" in n or "constrict" in n:
        return "constrict"
    if "tongue" in n:
        return "tongue_lash"
    if "tail" in n:
        return "tail_sweep"
    if dt == "slashing":
        return "claw" if ("claw" in n or "talon" in n) else "slash"
    if dt == "piercing":
        return "quick_strike"
    if dt == "bludgeoning":
        return "slam"
    return {"necrotic": "chill_touch", "fire": "ignite", "cold": "rime_bite", "lightning": "shocking_grasp",
            "acid": "acidic_touch", "poison": "venom_fang", "psychic": "umbral_strike", "radiant": "radiant_smite",
            "force": "phase_strike", "thunder": "shatter"}.get(dt, "slam")


def draft(c, armed):
    """[technique ids] in the order a creature would learn them, from its stat block."""
    early, mid, late = [], [], []
    for a in c.get("actions", []) + c.get("bonus", []):
        name = a["name"]
        if name.startswith("Multiattack"):
            mid.append("extra_attack" if armed else "twin_slam")
            continue
        for v in (a.get("spells") or {}).values():
            for sp in v:
                t = SPELL_TECH.get(sp.lower().strip())
                if t:
                    (early if t in ("fire_bolt", "ray_of_frost", "chill_touch", "eldritch_blast", "poison_spray",
                                     "acid_splash", "sacred_flame", "vicious_mockery", "shocking_grasp")
                     else late).append(t)
        if a.get("attack"):
            if a["attack"].startswith("ranged") and a.get("damage"):
                dt = a["damage"][0][1]
                t = "weapon_attack" if armed and dt in ("piercing", "slashing", "bludgeoning") else RANGED.get(dt)
                if t:
                    early.append(t)
            else:
                early.append(melee_tech(a, armed))
            if len(a.get("damage", [])) > 1 and a["damage"][1][1] in RIDER:
                mid.append(RIDER[a["damage"][1][1]])
            for cond in a.get("conditions", []):
                if cond in ("Grappled", "Restrained"):
                    mid.append("constrict" if "bite" not in a["name"].lower() else "pounce")
                elif cond == "Paralyzed":
                    mid.append("paralyzing_claw")
                elif cond == "Prone":
                    mid.append("pounce")
                elif cond == "Poisoned":
                    mid.append("venom_fang")
        elif a.get("save"):
            dt = a["damage"][0][1] if a.get("damage") else None
            if dt and "breath" in name.lower() and dt in BREATH:
                late.append(BREATH[dt])
            elif dt in SAVE_DMG:
                late.append(SAVE_DMG[dt])
            else:
                for cond in a.get("conditions", []):
                    if cond in SAVE_COND:
                        late.append(SAVE_COND[cond])
                        break
    for tr in c.get("traits", []):                  # (spellcasting written as a trait, in the older books)
        for v in (tr.get("spells") or {}).values():
            for sp in v:
                t = SPELL_TECH.get(sp.lower().strip())
                if t:
                    (early if t in ("fire_bolt", "ray_of_frost", "chill_touch", "eldritch_blast", "poison_spray",
                                     "acid_splash", "sacred_flame", "vicious_mockery", "shocking_grasp")
                     else late).append(t)
    out = []
    for t in early + mid + late:
        if t not in out:
            out.append(t)
    for t in TYPE_TECHS.get(ctype_root(c), ["slam", "dodge", "goad", "second_wind"]):
        if len(out) >= 4:
            break
        if t not in out:
            out.append(t)
    if len(out) > 6:                        # (keep its signature moves: the strongest spells come last)
        out = out[:3] + out[-3:]
    return out


def learnset(techs):
    lv = [1, 1, 4, 7, 11, 15]
    by = {}
    for i, t in enumerate(techs):
        by.setdefault(lv[min(i, len(lv) - 1)], []).append(t)
    return " ".join("%d:%s" % (k, ",".join(v)) for k, v in sorted(by.items()))


def abilities_for(c, ct):
    found = []
    acts = [a["name"].split(" (")[0] for a in c.get("actions", []) + c.get("bonus", [])]
    if "Swallow" in acts:
        found.append("swallow")
    if any("Petrif" in a for a in acts):
        found.append("petrifying_gaze")
    if "Truesight" in c.get("senses", ""):
        found.append("true_sight")
    for tr in c.get("traits", []):
        a = TRAIT_ABILITY.get(tr["name"].split(" (")[0])
        if a and a not in found:
            found.append(a)
    pool = found + [a for a in TYPE_ABILITIES.get(ct, ["stalwart", "lucky", "opportunist"]) if a not in found]
    return pool[:2], pool[2] if len(pool) > 2 else "lucky"


def sid_of(name):
    s = name.lower().replace("'", "").replace("é", "e")
    s = re.sub(r"\(type (\d)\)", r"type\1", s)
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


ARMED_TYPES = ("Humanoid",)


def X(name, floors, rarity, art, glyph, color, gcolor, desc, **kw):
    c = STATS[name]
    ct = kw.get("ctype") or ctype_root(c)
    armed = kw.get("kit") in ("full", "armed") or (ct in ARMED_TYPES and kw.get("kit") != "trinket") or \
        bool(c.get("gear")) or bool(kw.get("arms"))
    techs = draft(c, armed)
    learn = kw.pop("learn", None) or learnset(techs)
    ab, hid = abilities_for(c, ct)
    abilities = kw.pop("abilities", None) or ab
    hidden = kw.pop("hidden", None) or hid
    EXTRA_ROSTER.append(dict(id=kw.pop("sid", None) or sid_of(name), mm=name, glyph=glyph, color=color, gcolor=gcolor,
                             rarity=rarity, floors=floors, art=art, learnset=learn, abilities=list(abilities),
                             hidden=hidden, desc=desc, **kw))


# =========================================================== I. THE UPPER WARRENS (1-5)
X("Cranium Rat", (1, 4), "Common", "rat", "r", "magenta", "cyan",
  "A rat with its brain showing through its skull, faintly glowing. Alone it is only clever. In numbers it thinks.",
  evo=("swarm_of_cranium_rats", 11))
X("Boggle", (1, 4), "Common", "imp", "g", "yellow", "magenta",
  "A small, rubbery fey prankster that oozes slippery or sticky oil and slips through gaps in space.")
X("Xvart", (1, 4), "Common", "goblin", "x", "blue", "cyan",
  "A blue-skinned, bald little raider who loves bats and rats and fears anything bigger. Cowardly, and many.",
  names="xvart", peoples=False, evo=("xvart_warlock_of_raxivort", 6))
X("Xvart Speaker", (2, 5), "Uncommon", "goblin", "x", "cyan", "yellow",
  "An xvart who has learned to speak for the others, which is to say, to give the orders and stay at the back.",
  names="xvart", peoples=False)
X("Neogi Hatchling", (2, 5), "Uncommon", "spider", "n", "magenta", "green",
  "A spider-bodied, eel-necked hatchling that has eaten its siblings. It will grow into a slaver.",
  evo=("neogi", 6))
X("Young Kruthik", (1, 4), "Common", "bug", "k", "yellow", "red",
  "A dog-sized burrowing reptile with a chitin shell, out of the tunnel walls in packs.",
  evo=("adult_kruthik", 6))
X("Kobold Inventor", (2, 5), "Uncommon", "kobold", "k", "yellow", "cyan",
  "A kobold with a sack of terrible inventions: a pot of rot grubs, a scorpion on a stick, a sling full of wasps.",
  ctype="Dragon", names="kobold", peoples=False)
X("Grung", (2, 5), "Common", "toad", "g", "green", "yellow",
  "A small poisonous frog-folk warrior, bright as a warning. Its skin is the weapon.",
  names="grung", peoples=False, evo=("grung_wildling", {"level": 5, "alt": ["grung_elite_warrior"]}))
X("Vegepygmy", (2, 5), "Common", "sprout", "v", "green", "yellow",
  "A little mossy person grown from mould, hunting with a club and a spear. It never speaks; it rustles.",
  evo=("vegepygmy_chief", 7))
X("Derro", (2, 6), "Common", "goblin", "d", "white", "magenta",
  "A small, pale, quite mad tunnel-dweller with a hooked weapon and a head full of voices.",
  names="derro", peoples=False, evo=("derro_savant", 7))
X("Gnoll Witherling", (3, 6), "Common", "gnoll", "g", "gray", "yellow",
  "A gnoll's corpse that kept fighting for its pack. It laughs with no breath behind it.")
X("Oblex Spawn", (3, 6), "Uncommon", "jelly", "o", "yellow", "magenta",
  "A tiny ooze that eats memories. It tastes your thoughts, and wants more.",
  evo=("adult_oblex", 8))
X("Male Steeder", (3, 7), "Common", "spider", "s", "red", "yellow",
  "A giant spider bred by duergar as a mount, sticky-footed and quick to leap.")
X("Deep Rothé", (3, 7), "Common", "tapir", "q", "blue", "white",
  "Underdark cattle: shaggy, horned, and lit by a faint glow. Gentle, until something threatens the herd.",
  sid="deep_rothe")
X("Abyssal Wretch", (3, 6), "Common", "imp", "w", "red", "white",
  "A bitter little demon made from a mortal who sold too much. It claws at everything that has what it lost.")
X("Star Spawn Grue", (3, 7), "Uncommon", "tentacle", "g", "magenta", "cyan",
  "A small, fishy, gibbering thing from beyond the stars. Its presence makes thoughts slip.",
  evo=("star_spawn_mangler", 9))
X("Swarm of Rot Grubs", (3, 7), "Common", "grub", "w", "white", "yellow",
  "A wriggling mass of pale grubs that burrow into flesh. Fire is the cure; fast fire.")
X("Apprentice Wizard", (2, 6), "Common", "mage", "p", "blue", "cyan",
  "A young mage with a few spells, a lot of nerve and very little sense, down here to prove something.",
  evo=("illusionist", {"level": 7, "alt": ["enchanter", "transmuter"]}))
X("Nilbog", (3, 7), "Rare", "goblin", "g", "magenta", "yellow",
  "A goblin possessed by a trickster spirit: hurt it and it heals, help it and it hurts. Everything runs backwards.",
  ctype="Fey", names="goblin", peoples=False)

# =========================================================== II. THE SUNKEN CRYPTS (6-10)
X("Chitine", (4, 8), "Common", "spider", "c", "white", "magenta",
  "A spindly, many-armed spider-folk raider that weaves webs and hates sunlight.",
  evo=("choldrith", 8))
X("Gazer", (4, 8), "Uncommon", "eye", "e", "magenta", "yellow",
  "A tiny, floating eye with a mouth and four eyestalks, born from a beholder's dreams. It yaps.")
X("Darkling", (4, 8), "Common", "rogue", "d", "gray", "magenta",
  "A small shrouded fey that cannot bear light, and burns out in a flash when it dies.",
  evo=("darkling_elder", 7))
X("Firenewt Warrior", (4, 8), "Common", "lizard", "n", "red", "yellow",
  "A newt-folk warrior from the hot springs, devoted to fire and fond of boiling things.",
  names="firenewt", peoples=False, evo=("firenewt_warlock_of_imix", 6))
X("Gnoll Hunter", (4, 8), "Common", "gnoll", "g", "yellow", "red",
  "A gnoll that hunts with a longbow and laughs when it hits.",
  ctype="Fiend", names="gnoll", peoples=False, evo=("gnoll_flesh_gnawer", 5))
X("Nupperibo", (4, 8), "Common", "devil", "u", "white", "red",
  "A bloated, blind devil, the lowest of Hell. It hunts by smell in swarms. Hell promotes even these.",
  evo=("merregon", 8))
X("Skulk", (4, 8), "Uncommon", "rogue", "s", "gray", "cyan",
  "A grey-skinned shadow-person, unseen by all but children, that preys on those who wander alone.")
X("Orc Nurtured One of Yurtrus", (5, 9), "Common", "brute", "o", "white", "green",
  "An orc whose god of disease marked it with boils that burst when it dies.",
  names="orc", peoples=False)
X("Kobold Dragonshield", (4, 8), "Uncommon", "kobold", "k", "red", "yellow",
  "A kobold soldier with a shield of dragon scale, sworn to protect the egg-chambers.",
  ctype="Dragon", names="kobold", peoples=False)
X("Kobold Scale Sorcerer", (4, 8), "Uncommon", "kobold", "k", "magenta", "cyan",
  "A kobold who claims dragon blood, and has the magic to prove it.",
  ctype="Dragon", names="kobold", peoples=False)
X("Grung Wildling", None, "Uncommon", "toad", "g", "blue", "yellow",
  "A grung who walks the wild edges, with a few spells and a lot of poison.",
  names="grung", peoples=False)
X("Grung Elite Warrior", None, "Uncommon", "toad", "g", "magenta", "yellow",
  "A grung of the warrior caste, whose chirp can freeze a foe in place.",
  names="grung", peoples=False)
X("Xvart Warlock of Raxivort", None, "Uncommon", "goblin", "x", "magenta", "cyan",
  "An xvart that has made a little pact with its little god. It is very proud of it.",
  names="xvart", peoples=False)
X("Firenewt Warlock of Imix", None, "Uncommon", "lizard", "n", "yellow", "red",
  "A firenewt bound to the prince of fire. It sees in magical darkness and throws flame.",
  names="firenewt", peoples=False)
X("Vegepygmy Chief", None, "Uncommon", "sprout", "v", "yellow", "green",
  "The eldest of a mould-tribe, trailing spores that choke anything that breathes.")
X("Meazel", (6, 10), "Common", "zombie", "z", "gray", "green",
  "A withered, stooped strangler from the Shadowfell that drags its prey off between worlds.")
X("Choker", (6, 10), "Common", "tentacle", "c", "gray", "red",
  "A small, spiny horror with long rubbery arms that drops from the ceiling to throttle.")
X("Maw Demon", (6, 10), "Common", "fiend", "m", "red", "magenta",
  "A walking demonic mouth. It eats, it grows, it eats.", ctype="Fiend")
X("Vargouille", (6, 10), "Uncommon", "bat", "v", "red", "white",
  "A flying head with bat wings. Its kiss turns a victim slowly into another one.")
X("Quickling", (6, 10), "Uncommon", "fairy", "q", "cyan", "yellow",
  "A tiny, vicious fey so fast you only see it standing still once it's finished stabbing you.")
X("Stone Cursed", (6, 10), "Uncommon", "golem", "s", "white", "yellow",
  "A statue that was once a person, still half-alive and furious about it.")
X("Bronze Scout", (6, 10), "Uncommon", "bug", "b", "yellow", "cyan",
  "A clockwork centipede-scout built by gnomes, that burrows and sends sparks through the ground.")
X("Duergar Soulblade", (7, 11), "Uncommon", "soldier", "d", "red", "magenta",
  "A grey dwarf whose mind makes a blade of pure psychic force.",
  peoples=["duergar"])
X("Female Steeder", (6, 10), "Uncommon", "spider", "s", "magenta", "yellow",
  "A huge spider-mount, bigger and meaner than the males, that leaps through the dark.")
X("Rutterkin", (7, 11), "Uncommon", "fiend", "r", "magenta", "green",
  "A demon that comes in mobs, whose mere presence makes the mind stumble.")
X("Bard", (7, 11), "Uncommon", "robed", "p", "yellow", "cyan",
  "A wandering performer with a lute, a blade and a song for every grave they've robbed.")
X("Berbalang", (7, 11), "Uncommon", "ghost", "b", "cyan", "magenta",
  "A gaunt, winged thing that sends its spirit wandering to spy on the dead.")
X("Meenlock", (7, 11), "Uncommon", "fairy", "m", "gray", "cyan",
  "A small fey born of fear, that whispers horrors into minds and paralyses with a touch.")
X("Darkling Elder", None, "Uncommon", "rogue", "d", "magenta", "cyan",
  "A darkling grown old and dangerous, whose death is a burst of blinding light.")
X("Gnoll Flesh Gnawer", None, "Uncommon", "gnoll", "g", "red", "yellow",
  "A gnoll that skips ahead of the pack to start eating first.",
  ctype="Fiend", names="gnoll", peoples=False)
X("Shadow Mastiff", (7, 11), "Uncommon", "dog", "d", "gray", "magenta",
  "A hound of the Shadowfell, all but invisible in darkness, whose howl freezes the blood.")
X("Hobgoblin Iron Shadow", (7, 11), "Uncommon", "goblin", "h", "gray", "cyan",
  "A hobgoblin assassin-monk, unarmed and unseen, trained in shadow magic.",
  ctype="Fey", names="hobgoblin", peoples=False)
X("Black Guard Drake", (7, 11), "Uncommon", "dragon", "D", "gray", "green",
  "A wingless drake raised from a black dragon's eggs to guard a lair. Acid in its blood.")
X("Blue Guard Drake", (7, 11), "Uncommon", "dragon", "D", "blue", "cyan",
  "A wingless drake raised from a blue dragon's eggs. It crackles.")
X("Green Guard Drake", (7, 11), "Uncommon", "dragon", "D", "green", "yellow",
  "A wingless drake raised from a green dragon's eggs, as sly as it is loyal.")
X("Red Guard Drake", (7, 11), "Uncommon", "dragon", "D", "red", "yellow",
  "A wingless drake raised from a red dragon's eggs, hot-tempered and fire-proof.")
X("White Guard Drake", (7, 11), "Uncommon", "dragon", "D", "white", "cyan",
  "A wingless drake raised from a white dragon's eggs, that never feels the cold.")
X("Orc Claw of Luthic", (7, 11), "Uncommon", "brute", "o", "green", "magenta",
  "A priestess of the orc mother-goddess, with clawed hands and cave-bear's patience.",
  names="orc", peoples=False)
X("Orc Hand of Yurtrus", (7, 11), "Uncommon", "brute", "o", "white", "magenta",
  "A silent orc priest of disease in white gloves, whose touch rots.",
  names="orc", peoples=False)
X("Duergar Hammerer", (8, 12), "Uncommon", "golem", "d", "red", "white",
  "A duergar locked inside a hammering machine as punishment; the pain powers it.")
X("Duergar Kavalrachni", (8, 12), "Uncommon", "soldier", "d", "magenta", "yellow",
  "A duergar cavalrist who rides a steeder into battle.", peoples=["duergar"])
X("Duergar Mind Master", (8, 12), "Rare", "mage", "d", "magenta", "cyan",
  "A duergar psion who shrinks to mouse size and whispers commands into your ear.", peoples=["duergar"])
X("Duergar Stone Guard", (8, 12), "Uncommon", "knight", "d", "white", "yellow",
  "An elite duergar soldier with a great shield and a stubborn heart.", peoples=["duergar"])
X("Duergar Xarrorn", (8, 12), "Uncommon", "soldier", "d", "red", "yellow",
  "A duergar who fights with a fire-spitting lance of their own making.", peoples=["duergar"])
X("Ogre Bolt Launcher", (8, 12), "Uncommon", "brute", "O", "yellow", "red",
  "An ogre with a giant crossbow, aimed (roughly) by a goblin on its shoulder.")
X("Ogre Howdah", (8, 12), "Uncommon", "brute", "O", "yellow", "cyan",
  "An ogre carrying a fortified basket of goblin archers on its back.")
X("Kruthik Hive Lord", None, "Rare", "bug", "K", "red", "magenta",
  "The great egg-layer of a kruthik hive, spitting acid and calling its brood.")
X("Adult Kruthik", None, "Uncommon", "bug", "k", "red", "yellow",
  "A grown kruthik, armoured and pack-hunting, that spits spines and tunnels through rock.")
X("Deathlock Wight", (8, 12), "Uncommon", "zombie", "W", "magenta", "green",
  "A warlock who served a patron past death, and now serves on as a wight.",
  evo=("deathlock", 8))
X("Sword Wraith Warrior", (8, 12), "Uncommon", "ghost", "w", "white", "red",
  "The ghost of a soldier still fighting a battle that ended centuries ago.",
  evo=("sword_wraith_commander", 14))
X("Vampiric Mist", (8, 12), "Uncommon", "puff", "v", "red", "magenta",
  "The mist left of a vampire that would not die, drifting and drinking.")
X("Merrenoloth", (8, 12), "Uncommon", "fiend", "f", "blue", "cyan",
  "A yugoloth ferryman of the river Styx, hired to pilot doomed boats. It keeps a gaff.")
X("Trapper", (9, 13), "Uncommon", "rock", "t", "gray", "yellow",
  "A huge flat ray that lies across the floor looking like stone until something steps on it.")
X("Cave Fisher", (9, 13), "Uncommon", "crab", "c", "white", "cyan",
  "A clinging, many-legged hunter that reels prey in on a sticky filament.")
X("Slithering Tracker", (9, 13), "Uncommon", "jelly", "o", "blue", "cyan",
  "A wizard who drank the wrong potion and became a creeping ooze of pure vengeance.")
X("Redcap", (9, 13), "Uncommon", "imp", "r", "red", "yellow",
  "A tiny, murderous fey in iron boots and a cap dyed in blood. If the cap dries, it dies.",
  names="fey", peoples=False)
X("Flail Snail", (9, 13), "Rare", "snail", "S", "yellow", "magenta",
  "A great snail with mace-headed tentacles and a shell that turns spells aside.")
X("Leucrotta", (9, 13), "Uncommon", "dog", "L", "yellow", "red",
  "A stinking deer-legged hyena-thing that mimics voices to lure the lost.")
X("Choldrith", None, "Uncommon", "spider", "c", "magenta", "green",
  "A chitine priestess of the spider goddess, larger and more terrible.")
X("Derro Savant", None, "Rare", "goblin", "d", "magenta", "cyan",
  "A derro sorcerer, madder than the rest and far more dangerous.", names="derro", peoples=False)
X("Ogre Chain Brute", (9, 13), "Uncommon", "brute", "O", "white", "red",
  "An ogre that swings a length of chain over its head and laughs.")
X("Hobgoblin Devastator", (10, 14), "Uncommon", "mage", "h", "red", "magenta",
  "A hobgoblin battle-mage trained to drop fire on the enemy's ranks.",
  ctype="Fey", names="hobgoblin", peoples=False)
X("Archer", (9, 13), "Uncommon", "archer", "p", "green", "yellow",
  "A mercenary bowman who can put two arrows in the same eye socket.")
X("Swashbuckler", (9, 13), "Uncommon", "rogue", "p", "cyan", "yellow",
  "A duellist who talks more than they need to and fights better than they should.")
X("Martial Arts Adept", (9, 13), "Uncommon", "rogue", "p", "white", "cyan",
  "A monk who left the monastery to test themselves against the deep. Unarmed, and enough.")
X("Bulezau", (9, 13), "Uncommon", "horned", "b", "red", "white",
  "A ram-headed demon of disease and hate, lashing a barbed tail.")
X("Deathlock", None, "Uncommon", "lich", "L", "magenta", "cyan",
  "A warlock's corpse that keeps casting for its patron, cold and patient.", evo=("deathlock_mastermind", 14))
X("Ogre Battering Ram", (10, 14), "Uncommon", "brute", "O", "red", "yellow",
  "An ogre that carries a tree-trunk ram and enjoys every door.")
X("Duergar Screamer", (10, 14), "Uncommon", "golem", "d", "white", "magenta",
  "A duergar welded into a drilling machine whose shriek shatters stone and bone.")
X("Giant Strider", (10, 14), "Uncommon", "bird", "s", "red", "yellow",
  "A great flightless bird of the fire-places, ridden by firenewts. It breathes heat.")
X("Neogi", None, "Rare", "spider", "n", "magenta", "yellow",
  "A spider-bodied eel-headed slaver that enslaves minds with a look.", evo=("neogi_master", 12))
X("Illusionist", None, "Uncommon", "mage", "p", "magenta", "cyan",
  "A mage of tricks and phantoms; most of what you're fighting isn't there.", evo=("conjurer", 13),
  schools=["dream"])
X("Enchanter", None, "Uncommon", "mage", "p", "cyan", "magenta",
  "A mage who wins arguments by making you agree.", evo=("abjurer", 13), schools=["dream"])
X("Transmuter", None, "Uncommon", "mage", "p", "green", "yellow",
  "A mage of change, carrying a stone that is always becoming something else.", evo=("evoker", 13),
  schools=["transmutation"])

# =========================================================== III. THE FORGE HALLS (11-15)
X("Iron Cobra", (11, 15), "Uncommon", "serpent", "S", "white", "yellow",
  "A clockwork snake with a poisoned bite, built to guard treasure and never tire.")
X("Stone Defender", (11, 15), "Uncommon", "golem", "G", "white", "cyan",
  "A stone sentinel that shoves intruders back and stands its ground.")
X("Oaken Bolter", (12, 16), "Uncommon", "golem", "G", "green", "yellow",
  "A wooden siege-construct that fires harpoons and drags you in.")
X("Yeth Hound", (11, 15), "Uncommon", "dog", "d", "magenta", "white",
  "A hound of the Wild Hunt with a man's face, whose baying fills the hearer with dread.")
X("Dybbuk", (11, 15), "Uncommon", "ghost", "f", "magenta", "green",
  "A demon spirit that steals corpses and walks around in them.")
X("Merregon", None, "Uncommon", "devil", "M", "red", "yellow",
  "A faceless devil-soldier in an iron mask, made from a mortal who followed bad orders.")
X("Barghest", (11, 15), "Rare", "dog", "B", "red", "magenta",
  "A fiendish wolf born among goblins, hungry for their souls and anyone else's.", ctype="Fiend")
X("Babau", (11, 15), "Uncommon", "horned", "b", "gray", "red",
  "A lean, horned demon with a gaze that weakens and acid sweat.")
X("Warlock of the Archfey", (11, 15), "Uncommon", "robed", "p", "green", "magenta",
  "A warlock bound to a fey lord, all charm and misdirection.")
X("Neogi Master", None, "Rare", "spider", "N", "magenta", "yellow",
  "An elder neogi, a slaver captain with spells and an iron will.")
X("Mindwitness", (12, 16), "Rare", "eye", "e", "magenta", "cyan",
  "A beholder-kin melded with a mind flayer, a living relay of thoughts.")
X("Tanarukk", (12, 16), "Uncommon", "brute", "t", "red", "yellow",
  "An orc with demon's blood, red-skinned and in love with fighting.", names="orc", peoples=False)
X("Banderhobb", (12, 16), "Rare", "toad", "B", "gray", "magenta",
  "A hulking shadow-toad made by hags, that swallows its victims and steps between shadows.")
X("Allip", (12, 16), "Uncommon", "ghost", "g", "cyan", "white",
  "The ghost of someone who learned a secret they shouldn't, gibbering it at you.")
X("Spawn of Kyuss", (12, 16), "Uncommon", "zombie", "Z", "green", "white",
  "A walking corpse full of green worms that crawl into the living.")
X("Orc Red Fang of Shargaas", (12, 16), "Uncommon", "rogue", "o", "gray", "red",
  "An orc assassin of the night-god, at home in perfect darkness.", names="orc", peoples=False)
X("Orc Blade of Ilneval", (12, 16), "Uncommon", "soldier", "o", "red", "yellow",
  "An orc war-leader devoted to the god of strategy.", names="orc", peoples=False)
X("Master Thief", (12, 16), "Uncommon", "rogue", "p", "yellow", "white",
  "A thief good enough to be down here on purpose, after a vault nobody's opened in years.")
X("Adult Oblex", None, "Uncommon", "jelly", "o", "yellow", "magenta",
  "An ooze that has eaten enough memories to wear people, badly.", evo=("elder_oblex", 15))
X("Star Spawn Mangler", None, "Rare", "tentacle", "m", "magenta", "cyan",
  "A many-armed horror from between the stars that strikes from nowhere.", evo=("star_spawn_hulk", 15))
X("Wood Woad", (12, 16), "Uncommon", "treant", "W", "green", "yellow",
  "A wooden warrior of an underground grove, shield and club, sworn to its garden.")
X("Warlock of the Great Old One", (13, 17), "Uncommon", "robed", "p", "magenta", "cyan",
  "A warlock whose patron dreams beyond the stars; it hears them most at night.")
X("Duergar Warlord", (14, 18), "Rare", "knight", "d", "red", "yellow",
  "A duergar general who grows to giant size and shouts orders into minds.", peoples=["duergar"])
X("Mouth of Grolantor", (14, 18), "Rare", "giant", "H", "yellow", "red",
  "A hill giant starved and maddened by its own clan's priests until it will eat anything.")
X("Annis Hag", (14, 18), "Rare", "hag", "h", "blue", "magenta",
  "A huge, iron-clawed hag who crushes bones in her hugs.", names="hag", peoples=False)
X("Bodak", (15, 19), "Rare", "zombie", "B", "gray", "red",
  "The remains of a worshipper of evil, whose gaze is death.")
X("White Abishai", (15, 19), "Uncommon", "devil", "a", "white", "red",
  "A dragon-winged devil serving Tiamat, born of a fanatic's devotion.", evo=("black_abishai", 12))
X("Gauth", (15, 19), "Rare", "eye", "e", "yellow", "magenta",
  "A lesser beholder-kin that feeds on magic, draining it out of anything it sees.")
X("Fire Elemental Myrmidon", (14, 18), "Rare", "knight", "F", "red", "yellow",
  "A fire elemental bound into armour and set to guard the forges.")
X("Earth Elemental Myrmidon", (14, 18), "Rare", "knight", "E", "yellow", "white",
  "An earth elemental bound into armour, with a maul it doesn't need.")
X("Air Elemental Myrmidon", (15, 19), "Rare", "knight", "A", "cyan", "white",
  "An air elemental bound into armour; lightning runs down its blade.")
X("Water Elemental Myrmidon", (15, 19), "Rare", "knight", "W", "blue", "cyan",
  "A water elemental bound into armour, with a trident and the weight of a flood.")
X("Korred", (15, 19), "Rare", "satyr", "k", "yellow", "green",
  "A hairy, hoofed fey of the stone, who dances and throws boulders and loves both.")
X("Venom Troll", (16, 20), "Rare", "troll", "T", "green", "yellow",
  "A troll that has eaten something poisonous and kept it. Its blood spits.")
X("Draegloth", (16, 20), "Rare", "horned", "D", "magenta", "red",
  "The demon child of a drow priestess, four-armed and holy to its people.")
X("Armanite", (16, 20), "Rare", "horned", "a", "red", "cyan",
  "A centaur-like demon of the Abyss's cavalry, crackling with lightning.")
X("Maurezhi", (16, 20), "Rare", "ghost", "m", "gray", "red",
  "A demon of the gnoll lord, that eats the dead and wears their faces.")
X("Black Abishai", None, "Rare", "devil", "a", "gray", "red",
  "A shadowy devil-assassin of Tiamat, who breathes acid in the dark.")
X("Dhergoloth", (16, 20), "Rare", "horned", "d", "yellow", "red",
  "A yugoloth mercenary that spins in a whirl of blades.")
X("Shadow Dancer", (16, 20), "Rare", "rogue", "e", "magenta", "cyan",
  "A shadar-kai of the Shadowfell who steps between shadows with chains.", peoples=["elf"])
X("Warlock of the Fiend", (16, 20), "Uncommon", "robed", "p", "red", "magenta",
  "A warlock bound to a fiend; the fire comes easy and the debt comes later.")
X("Sword Wraith Commander", None, "Rare", "ghost", "W", "white", "yellow",
  "The ghostly captain of a lost company, still calling the dead to fight.")

# =========================================================== IV. THE UNDERDARK REACHES (16-20)
X("Mind Flayer Psion", (17, 21), "Rare", "illithid", "I", "magenta", "cyan",
  "A mind flayer with an even sharper gift for the mind than its kin.", names="illithid", peoples=False)
X("Ulitharid", (19, 23), "Very Rare", "illithid", "I", "magenta", "yellow",
  "A mind flayer born larger, with six tentacles, born to lead the colony.", names="illithid", peoples=False)
X("Corpse Flower", (17, 21), "Rare", "vine", "C", "green", "red",
  "A huge flower that feeds on corpses, stuffs them into itself, and breathes rot.")
X("Shoosuva", (17, 21), "Rare", "dog", "S", "yellow", "red",
  "A hyena-demon of the gnoll lord, whose tail-sting paralyses.")
X("Howler", (17, 21), "Rare", "dog", "H", "magenta", "red",
  "A hound of the Abyss whose howl tears at the mind.")
X("Canoloth", (17, 21), "Rare", "dog", "c", "red", "yellow",
  "A yugoloth hound with a tongue like a harpoon, hired to guard and never fooled.")
X("Blackguard", (17, 21), "Rare", "knight", "p", "gray", "red",
  "A fallen paladin in black plate, serving something worse than they ever fought.")
X("Diviner", (17, 21), "Rare", "mage", "p", "cyan", "yellow",
  "A mage who has seen this fight already, and knows how it ends.", schools=["astral"])
X("Deathlock Mastermind", None, "Rare", "lich", "L", "magenta", "yellow",
  "A deathlock who learned to lead other dead, and to send shadows out to grab.")
X("Hydroloth", (18, 22), "Rare", "fiend", "h", "blue", "cyan",
  "A frog-like yugoloth that swims the River Styx and makes you forget who you are.")
X("Flind", (18, 22), "Rare", "gnoll", "G", "red", "yellow",
  "A gnoll lord with a three-headed flail whose every blow carries a curse.", ctype="Fiend",
  names="gnoll", peoples=False)
X("Drow House Captain", (18, 22), "Rare", "soldier", "e", "magenta", "white",
  "A drow commander of a noble house's soldiers, cold and very precise.", peoples=["drow"])
X("Gloom Weaver", (18, 22), "Rare", "mage", "e", "gray", "magenta",
  "A shadar-kai mage who weaves dread out of shadows.", peoples=["elf"])
X("Abjurer", None, "Rare", "mage", "p", "white", "cyan",
  "A mage of wards; you'll need to get through the shield before you get through them.", schools=["ward"])
X("Conjurer", None, "Rare", "mage", "p", "yellow", "magenta",
  "A mage who brings help, mostly in the form of things with teeth.", schools=["astral"])
X("Evoker", None, "Rare", "mage", "p", "red", "yellow",
  "A mage who solves every problem with fire, and has never yet been wrong.", schools=["pyromancy"])
X("Necromancer", (18, 22), "Rare", "lich", "p", "magenta", "green",
  "A mage of death, followed by their work.", schools=["necromancy"])
X("War Priest", (18, 22), "Rare", "priest", "p", "yellow", "red",
  "A priest of a war god in battle plate, with a mace and a blessing for each blow.")
X("Champion", (18, 22), "Rare", "knight", "p", "yellow", "white",
  "A legendary fighter come down to test themselves. They have not yet been tested enough.")
X("Rot Troll", (18, 22), "Rare", "troll", "T", "gray", "green",
  "A troll whose regeneration has gone wrong: it rots, and so does everything it touches.")
X("Death Kiss", (19, 23), "Very Rare", "eye", "E", "red", "magenta",
  "A beholder-kin with ten blood-drinking tentacles in place of eyestalks.")
X("Orthon", (19, 23), "Rare", "devil", "O", "red", "yellow",
  "A devil bounty hunter with an infernal crossbow, which never gives up a trail.")
X("Githyanki Gish", (19, 23), "Rare", "knight", "g", "yellow", "magenta",
  "A githyanki spell-blade, raiding from the Astral Sea.", names="gith", peoples=False)
X("Githzerai Enlightened", (19, 23), "Rare", "rogue", "g", "cyan", "yellow",
  "A githzerai monk who has made their own mind a fortress, and their body a weapon.",
  names="gith", peoples=False)
X("Elder Oblex", None, "Very Rare", "jelly", "O", "yellow", "magenta",
  "An ancient memory-eater that carries the shapes of everyone it has ever fed on.")
X("Star Spawn Hulk", None, "Very Rare", "hulk", "H", "magenta", "cyan",
  "A hulking star-born brute whose blows scramble the mind.")
X("Alhoon", (20, 24), "Very Rare", "illithid", "I", "gray", "magenta",
  "A mind flayer that turned to necromancy to cheat the elder brain of its mind.",
  names="illithid", peoples=False)
X("Stone Giant Dreamwalker", (20, 24), "Rare", "giant", "H", "white", "magenta",
  "A stone giant who walks in a waking dream, and turns those it touches to stone.")
X("Drow Shadowblade", (20, 24), "Very Rare", "rogue", "e", "gray", "magenta",
  "A drow assassin who steps from shadow to shadow and leaves darkness where it struck.", peoples=["drow"])
X("Soul Monger", (20, 24), "Very Rare", "mage", "e", "gray", "cyan",
  "A shadar-kai who feeds on souls and wears despair like a cloak.", peoples=["elf"])
X("Spirit Troll", (20, 24), "Very Rare", "ghost", "T", "cyan", "white",
  "The ghost of a troll that regenerated its own death. It walks through walls.")
X("Balhannoth", (20, 24), "Very Rare", "tentacle", "B", "gray", "magenta",
  "A huge, eyeless hunter that bends space around it and hides in it.")
X("Gray Render", (20, 24), "Rare", "troll", "R", "gray", "yellow",
  "A huge, loyal brute that adopts someone and follows them everywhere, killing everything else.")
X("Yagnoloth", (20, 24), "Very Rare", "fiend", "Y", "magenta", "yellow",
  "A yugoloth general with one great arm and one human-sized one, who negotiates before it kills.")
X("Alkilith", (20, 24), "Very Rare", "jelly", "A", "green", "magenta",
  "A demon of decay that spreads like fungus over doorways, opening a way into the Abyss.")
X("Githyanki Kith'rak", (21, 25), "Very Rare", "knight", "g", "yellow", "red",
  "A githyanki champion who has slain a red dragon, and wears its armour to prove it.",
  names="gith", peoples=False)

# =========================================================== V. THE ABYSSAL DEEP (21-25)
X("Oinoloth", (21, 25), "Very Rare", "fiend", "O", "green", "red",
  "A yugoloth of plague and war, who brings sickness wherever it walks.")
X("Wastrilith", (21, 25), "Very Rare", "serpent", "W", "blue", "green",
  "A great serpent-demon that fouls every water it swims in.")
X("Narzugon", (21, 25), "Very Rare", "knight", "N", "gray", "red",
  "A devil-knight on a nightmare, with a lance that leaves wounds that won't heal.")
X("Drow Arachnomancer", (21, 25), "Very Rare", "spider", "e", "magenta", "green",
  "A drow mage who becomes a giant spider at will.", peoples=["drow"])
X("Drow Inquisitor", (21, 25), "Very Rare", "priest", "e", "gray", "red",
  "A drow priestess who hunts heresy with spectral blades.", peoples=["drow"])
X("Duergar Despot", (21, 25), "Very Rare", "golem", "D", "red", "yellow",
  "A duergar tyrant who has rebuilt their own body as an engine of war.", peoples=["duergar"])
X("Archdruid", (21, 25), "Very Rare", "druid", "p", "green", "yellow",
  "A druid of a vast underground grove, who calls on the whole cavern to fight.")
X("Warlord", (21, 25), "Very Rare", "knight", "p", "red", "yellow",
  "A general who has led armies, and still knows how to lead one more.")
X("Star Spawn Seer", (22, 25), "Very Rare", "tentacle", "S", "magenta", "yellow",
  "A star spawn prophet that sees what's coming and bends reality to make it so.")
X("Dire Troll", (22, 25), "Very Rare", "troll", "T", "red", "yellow",
  "A huge, many-scarred troll that fear has never been able to stop.")
X("Nabassu", (22, 25), "Very Rare", "fiend", "N", "gray", "magenta",
  "A gargoyle-like demon that eats souls, and grows stronger with every one.")
X("Devourer", (22, 25), "Very Rare", "skeleton", "D", "magenta", "red",
  "A huge skeletal fiend with a soul trapped in its ribcage, eating it slowly.", ctype="Undead")
X("Neothelid", (23, 25), "Very Rare", "worm", "W", "magenta", "yellow",
  "A gargantuan worm grown from a tadpole that no elder brain claimed. It is hungry, and it is psychic.")
X("Fire Giant Dreadnought", (23, 25), "Very Rare", "giant", "H", "red", "yellow",
  "A fire giant war-engine in two shields like moving walls.")
X("Boneclaw", (23, 25), "Very Rare", "skeleton", "B", "white", "magenta",
  "A failed lich's remains, with claws that reach across a room from the shadows.")
X("Skull Lord", (23, 25), "Very Rare", "lich", "L", "yellow", "magenta",
  "Three skulls bound together in one undead body, each with its own spells.")
X("Green Abishai", (24, 25), "Very Rare", "devil", "a", "green", "yellow",
  "An abishai of seduction and lies.")
X("Githyanki Supreme Commander", (24, 25), "Very Rare", "knight", "g", "red", "yellow",
  "A githyanki general fresh from a raid across the planes.", names="gith", peoples=False)
X("Elder Brain", (24, 25), "Legendary", "brain", "B", "magenta", "cyan",
  "The pool-bound brain at the heart of a mind flayer colony, that thinks for all of them.")
X("Steel Predator", (24, 25), "Legendary", "golem", "S", "white", "red",
  "A clockwork hunter built to kill one target and never stop. It has a new target now.")
X("Retriever", (24, 25), "Legendary", "spider", "R", "white", "magenta",
  "A spider-legged construct of the demon lords that hunts down what it is sent for.")
X("Cadaver Collector", (24, 25), "Legendary", "golem", "C", "gray", "red",
  "A war-machine of Hell that collects the dead from battlefields and fights with their spirits.")

# =========================================================== deep guardians (the Endless Below)
X("Swarm of Cranium Rats", None, "Rare", "rat", "R", "magenta", "cyan",
  "A swarm of cranium rats thinking as one: it casts spells.")

# =========================================================== event-only creatures
X("Tortle", None, "Uncommon", "crab", "t", "green", "yellow",
  "A turtle-folk wanderer, steady and friendly, freed from slavers' chains.", names="tortle", peoples=False,
  event="captive")
X("Tortle Druid", None, "Rare", "druid", "t", "green", "cyan",
  "A tortle who carries the wild with them, freed from slavers' chains.", names="tortle", peoples=False,
  event="captive")
X("Giff", None, "Rare", "soldier", "g", "blue", "yellow",
  "A hippo-headed soldier of the space-ships, fond of muskets and military honour, taken by slavers.",
  names="giff", peoples=False, event="captive")
X("Deinonychus", None, "Uncommon", "lizard", "d", "green", "yellow",
  "A feathered hunting-lizard caught for the fighting pits.", event="captive")
X("Velociraptor", None, "Uncommon", "lizard", "v", "yellow", "green",
  "A small, quick, feathered raptor caught for the fighting pits.", event="captive")
X("Spring Eladrin", None, "Very Rare", "fairy", "e", "green", "yellow",
  "An eladrin of the spring court, stepped through a rift: joyful, quick and impossible to stay angry at.",
  event="rift", peoples=False)
X("Summer Eladrin", None, "Very Rare", "fairy", "e", "red", "yellow",
  "An eladrin of the summer court, stepped through a rift: fierce, blazing and spoiling for a fight.",
  event="rift", peoples=False)
X("Autumn Eladrin", None, "Very Rare", "fairy", "e", "yellow", "red",
  "An eladrin of the autumn court, stepped through a rift: calm, generous, and slow to anger.",
  event="rift", peoples=False)
X("Winter Eladrin", None, "Very Rare", "fairy", "e", "cyan", "white",
  "An eladrin of the winter court, stepped through a rift: sorrowful, cold and quiet.",
  event="rift", peoples=False)
X("Frost Salamander", None, "Very Rare", "serpent", "S", "cyan", "white",
  "A many-legged ice serpent from the elemental planes, fallen through a rift into the dark.", event="rift")


# =========================================================== the Endless Below: demon princes and archdevils
# guard_hp tuned so a party fit for floor 30 beats each about a third of the time, like the other deep guardians
LORD_HP = {"g_demogorgon": 0.5, "g_bael": 0.78, "g_orcus": 1.17, "g_moloch": 0.49, "g_baphomet": 0.6, "g_hutijin": 0.36,
           "g_yeenoghu": 1.42, "g_geryon": 0.47, "g_juiblex": 1.44, "g_zuggtmoy": 2.59, "g_zariel": 0.26,
           "g_grazzt": 1.46}
# Deep guardians only (floors 30, 35...), in the rotation with the Undervault's great guardians. Each comes
# with its own followers.
for _n, _sid, _glyph, _col, _gcol, _art, _min, _desc in (
    ("Demogorgon", "g_demogorgon", "&", "magenta", "red", "fiend",
     ["vrock|hezrou", "glabrezu|vrock", "nalfeshnee|hezrou"],
     "The two-headed Prince of Demons. Its two heads hate each other almost as much as they hate you."),
    ("Orcus", "g_orcus", "&", "gray", "magenta", "lich",
     ["skeleton|zombie", "ghast|wight", "nalfeshnee|bone_devil"],
     "The demon prince of undeath, leaning on a wand that ends life with a touch."),
    ("Baphomet", "g_baphomet", "&", "red", "yellow", "horned",
     ["minotaur", "minotaur|vrock", "glabrezu|minotaur"],
     "The Horned King, lord of beasts and labyrinths, whose charge breaks walls."),
    ("Yeenoghu", "g_yeenoghu", "&", "yellow", "red", "gnoll",
     ["gnoll_fang|gnoll_pack_lord", "shoosuva|maurezhi", "gnoll_demoniac|flind"],
     "The Gnoll Lord, endlessly hungry, followed by every gnoll that ever lived."),
    ("Juiblex", "g_juiblex", "&", "green", "yellow", "blob",
     ["gray_ooze|ochre_jelly", "black_pudding", "alkilith|ochre_jelly"],
     "The Faceless Lord: a mountain of hungry slime that eats everything, including itself."),
    ("Zuggtmoy", "g_zuggtmoy", "&", "green", "magenta", "mushroom",
     ["myconid_adult|violet_fungus", "violet_fungus_necrohulk|myconid_spore_servant", "myconid_sovereign"],
     "The Demon Queen of Fungi, whose spores make slaves of the living."),
    ("Graz'zt", "g_grazzt", "&", "magenta", "yellow", "devil",
     ["succubus|incubus", "glabrezu", "vrock|succubus"],
     "The Dark Prince, six-fingered and beautiful, who would rather make you a deal than kill you."),
    ("Fraz-Urb'luu", "g_frazurbluu", "&", "cyan", "magenta", "fiend",
     ["quasit|vrock", "glabrezu|hezrou", "nalfeshnee"],
     "The Prince of Deception: nothing you see near it is quite true."),
    ("Bael", "g_bael", "&", "red", "yellow", "devil",
     ["barbed_devil|horned_devil", "merregon|barbed_devil", "orthon|bone_devil"],
     "A duke of Hell who commands its legions, and keeps every promise to the letter."),
    ("Moloch", "g_moloch", "&", "red", "magenta", "horned",
     ["imp|barbed_devil", "horned_devil", "bone_devil|erinyes"],
     "A fallen archduke of Hell, scheming his way back to power one deal at a time."),
    ("Hutijin", "g_hutijin", "&", "magenta", "red", "devil",
     ["merregon|horned_devil", "pit_fiend", "erinyes|horned_devil"],
     "The Duke of Cania's right hand, a cruel general among pit fiends."),
    ("Geryon", "g_geryon", "&", "blue", "cyan", "devil",
     ["ice_devil|bone_devil", "ice_devil", "horned_devil|ice_devil"],
     "The Wild Beast of Hell, a huge winged serpent-devil with a stinging tail."),
    ("Titivilus", "g_titivilus", "&", "yellow", "magenta", "imp",
     ["imp|erinyes", "erinyes", "horned_devil|black_abishai"],
     "Hell's master of lies and propaganda; whatever it tells you, it isn't so."),
    ("Zariel", "g_zariel", "&", "yellow", "red", "angel",
     ["hell_hound|barbed_devil", "narzugon|horned_devil", "pit_fiend|narzugon"],
     "A fallen angel who rules Avernus, the first layer of Hell, and has never stopped fighting."),
):
    X(_n, None, "Legendary", _art, _glyph, _col, _gcol, _desc, sid=_sid, boss=True, deep=True, minions=_min,
      guard_hp=LORD_HP.get(_sid, 1.0))


# ---------------------------------------------------------------- field skills for some of the new creatures
FIELDS = {'gnoll_hunter': 'lookout', 'shadow_mastiff': 'lookout', 'archer': 'lookout', 'tortle_druid': 'mender', 'war_priest': 'mender', 'archdruid': 'mender', 'cranium_rat': 'essence_hunter', 'maw_demon': 'essence_hunter', 'barghest': 'essence_hunter', 'deep_rothe': 'pack_mule', 'ogre_howdah': 'pack_mule', 'male_steeder': 'pack_mule', 'giant_strider': 'pack_mule', 'diviner': 'omen_reader', 'berbalang': 'omen_reader', 'darkling_elder': 'omen_reader', 'mindwitness': 'omen_reader'}
for _r in EXTRA_ROSTER:
    if _r["id"] in FIELDS:
        _r["field"] = FIELDS[_r["id"]]
