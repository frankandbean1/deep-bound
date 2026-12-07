"""The bestiary of the Undervault.

Scores are STR DEX CON INT WIS CHA.  floors=(min, max) for wild appearances,
None if the form only appears through ascension (evolution).
Learnsets are "level:tech,tech level:tech" strings.
"""
from .core import RARITY_XP

SPECIES = {}
ORDER = []


def sp(id, name, glyph, color, gcolor, ctype, rarity, floors, scores, hd, ac, learn,
       abil, hidden, saves=(), res=(), vul=(), imm=(), cimm=(), evo=None, field=None,
       art="quad", desc="", wild=(), legres=0, boss=False, stage=1, hard=0):
    learnset = []
    for chunk in learn.split():
        lv, techs = chunk.split(":")
        for t in techs.split(","):
            learnset.append((int(lv), t))
    SPECIES[id] = dict(
        id=id, name=name, glyph=glyph, color=color, gcolor=gcolor, ctype=ctype, rarity=rarity,
        floors=floors, scores=list(scores), hd=hd, ac=ac, learnset=learnset, abilities=list(abil),
        hidden=hidden, saves=list(saves), res=list(res), vul=list(vul), imm=list(imm), cimm=list(cimm),
        evo=evo, field=field, art=art, desc=desc, wild=list(wild), legres=legres, boss=boss,
        stage=stage, xp=RARITY_XP[rarity] + 15 * (stage - 1) + (40 if boss else 0), hard=hard,
        prevo=None,
    )
    ORDER.append(id)


UNDEAD_CIMM = ("poisoned", "charmed", "frightened")
CONSTRUCT_CIMM = ("poisoned", "charmed", "frightened", "asleep", "dazed")
OOZE_CIMM = ("blinded", "charmed", "frightened", "prone")
INCORP_RES = ("bludgeoning", "piercing", "slashing")

# =========================================================== I. THE MOSSY CELLARS (1-5)
sp("ratling", "Ratling", "r", "white", "yellow", "Beast", "Common", (1, 8), [7, 15, 11, 3, 10, 5], 6, 12,
   "1:bite,quick_strike 4:dodge 7:venom_fang 10:rend", ["pack_tactics", "keen_senses"], "lucky",
   saves=["DEX"], evo={"to": "ratlord", "level": 12}, field="keen_nose", art="rat",
   desc="Cellar vermin that never travel alone. Each one makes the others braver.", wild=["pilfer", "reckless_attack"])
sp("ratlord", "Ratlord", "R", "white", "yellow", "Beast", "Uncommon", (11, 19), [14, 16, 14, 7, 12, 10], 8, 14,
   "1:bite,quick_strike 12:rend 14:howl 16:rage 19:reckless_attack", ["pack_tactics", "brute"], "rampage",
   saves=["DEX", "CON"], field="keen_nose", art="rat", stage=2,
   desc="A crowned rat the size of a hound, chewing on a stolen femur.")

sp("mossling", "Mossling", "m", "green", "magenta", "Plant", "Uncommon", (1, 6), [8, 10, 13, 8, 14, 10], 8, 12,
   "1:vine_lash,cure_wounds 3:entangle 6:spore_puff 9:barkskin 12:thorn_volley 16:moonbeam",
   ["verdant_mend", "thorny_body"], "regeneration", saves=["CON", "WIS"], res=["poison", "thunder"], vul=["fire"],
   evo={"to": "mossgrove", "level": 14}, field="healer", art="sprout",
   desc="A tuft of moss that learned to walk. Patient, kind, and very hard to kill.", wild=["bless", "thorn_whip"])
sp("mossgrove", "Mossgrove Warden", "M", "green", "magenta", "Plant", "Rare", None, [17, 8, 18, 10, 16, 12], 10, 15,
   "1:vine_lash,cure_wounds 14:earth_tremor 17:verdant_cataclysm 19:enlarge",
   ["verdant_mend", "thorny_body"], "regeneration", saves=["CON", "WIS"], res=["poison", "thunder", "bludgeoning"],
   vul=["fire"], field="healer", art="treant", stage=2,
   desc="An ancient walking mound of moss and root. Small creatures nest in its shoulders.")

sp("glimmerwisp", "Glimmerwisp", "w", "cyan", "yellow", "Fey", "Uncommon", (1, 9), [3, 16, 8, 12, 14, 14], 6, 13,
   "1:sacred_flame 3:faerie_fire 5:bless 8:blindness 11:guiding_bolt 14:cure_wounds 18:sunburst",
   ["luminous", "fey_ancestry"], "lucky", saves=["DEX", "WIS"], res=["radiant"], vul=["necrotic"], cimm=["blinded"],
   evo={"to": "lumen_seraph", "item": "sun_shard"}, field="light", art="wisp",
   desc="A drifting mote of light. Frail in a fight, but no one gets lost with one nearby.",
   wild=["magic_missile", "dodge"])
sp("lumen_seraph", "Lumen Seraph", "S", "yellow", "cyan", "Celestial", "Very Rare", None, [10, 18, 14, 14, 18, 18], 8, 16,
   "1:sacred_flame,guiding_bolt 1:radiant_smite 1:faerie_fire 1:cure_wounds 18:sunburst 20:sun_breath",
   ["luminous", "magic_resistance"], "lucky", saves=["DEX", "WIS", "CHA"], res=["radiant", "necrotic"],
   cimm=["blinded", "charmed"], field="light", art="angel", stage=2,
   desc="A glimmerwisp that swallowed a sliver of the sun. Its wings are made of morning.")

sp("gloop", "Gloop", "o", "green", "yellow", "Ooze", "Common", (1, 8), [10, 4, 16, 1, 6, 2], 10, 8,
   "1:acidic_touch,corrode 5:acid_spit 9:engulf 13:hibernate", ["amorphous", "acidic_body"], "regeneration",
   saves=["CON"], res=["acid"], cimm=OOZE_CIMM, evo={"to": "gulpcube", "level": 15}, field="forager", art="blob",
   desc="A grey-green slime that eats anything metal, including loose coins and armor.", wild=["hibernate"])
sp("gulpcube", "Gulpcube", "O", "green", "yellow", "Ooze", "Uncommon", (16, 25), [17, 4, 22, 2, 8, 2], 12, 9,
   "1:acidic_touch,corrode 15:engulf 17:false_life", ["amorphous", "acidic_body"], "regeneration",
   saves=["CON"], res=["acid", "bludgeoning"], cimm=OOZE_CIMM, field="forager", art="cube", stage=2,
   desc="A transparent cube of jelly. Bones and coins hang suspended inside.")

sp("shellback", "Shellback Beetle", "b", "yellow", "cyan", "Beast", "Common", (1, 7), [12, 8, 14, 2, 10, 4], 8, 16,
   "1:slam,shield 5:gore 8:second_wind 12:earth_tremor", ["thick_hide", "stalwart"], "sure_footed",
   saves=["CON"], evo={"to": "ironcarapace", "level": 10}, art="beetle",
   desc="A beetle with a shell like a cooking pot. Slow to anger, hard to crack.", wild=["goad"])
sp("ironcarapace", "Ironcarapace", "B", "yellow", "cyan", "Beast", "Uncommon", (10, 18), [16, 8, 17, 2, 10, 4], 10, 18,
   "1:slam,shield 10:stunning_strike 13:goad 16:harden 19:boulder_crash", ["thick_hide", "stalwart"], "sure_footed",
   saves=["CON", "STR"], res=["slashing"], art="beetle", stage=2,
   desc="Its shell has the sheen and weight of forged iron. Delvers use shed carapaces as shields.")

sp("duskbat", "Duskbat", "v", "blue", "red", "Beast", "Common", (1, 10), [6, 15, 10, 2, 12, 4], 6, 12,
   "1:bite,wing_buffet 4:thunderclap 8:vampiric_bite 11:dodge", ["echolocation", "flyby"], "vampiric",
   saves=["DEX"], cimm=["blinded"], evo={"to": "nightwing", "level": 13}, field="cartographer", art="bat",
   desc="Cave bats that map tunnels with their shrieks. A binder with one never gets lost.")
sp("nightwing", "Nightwing", "V", "blue", "red", "Beast", "Uncommon", (12, 20), [12, 18, 14, 4, 14, 8], 8, 15,
   "1:bite,wing_buffet 13:vampiric_touch 15:blur 18:keening_wail", ["echolocation", "vampiric"], "flyby",
   saves=["DEX"], res=["necrotic"], cimm=["blinded"], field="cartographer", art="bat", stage=2,
   desc="A man-sized bat with a taste for blood and a scream that turns legs to water.")

sp("puffcap", "Puffcap", "f", "magenta", "cyan", "Plant", "Uncommon", (2, 9), [4, 6, 12, 6, 14, 8], 6, 10,
   "1:spore_puff 3:sleep 6:stinking_cloud 10:hibernate 13:poison_breath", ["stench", "poison_skin"], "spellsurge",
   saves=["CON"], imm=["poison"], vul=["fire"], cimm=["poisoned"], evo={"to": "sporeking", "level": 16}, art="mushroom",
   desc="A mushroom that puffs sleep-spores when startled. Binders prize them: it can put a drake to bed.",
   wild=["lullaby"])
sp("sporeking", "Sporeking", "F", "magenta", "cyan", "Plant", "Rare", None, [10, 6, 18, 10, 16, 12], 10, 13,
   "1:spore_puff,sleep 16:hypnotic_pattern 18:verdant_cataclysm", ["stench", "poison_skin"], "spellsurge",
   saves=["CON", "WIS"], imm=["poison"], vul=["fire"], cimm=["poisoned"], art="mushroom", stage=2,
   desc="A towering fungal monarch wreathed in drifting, glittering spores.")

sp("burrowpup", "Burrowpup", "d", "yellow", "white", "Beast", "Common", (1, 6), [12, 12, 12, 3, 12, 7], 8, 13,
   "1:bite,quick_strike 5:pounce 9:rend 12:howl", ["keen_senses", "pack_tactics"], "charge",
   saves=["STR"], evo={"to": "tunnelhound", "level": 14}, field="treasure_sense", art="dog",
   desc="A mole-pawed pup that sniffs out buried treasure. Loyal to a fault.", wild=["rage"])
sp("tunnelhound", "Tunnelhound", "D", "yellow", "white", "Beast", "Uncommon", (10, 18), [17, 14, 16, 4, 14, 8], 10, 15,
   "1:bite,quick_strike 14:rage 16:reckless_attack 18:earth_tremor", ["keen_senses", "brute"], "charge",
   saves=["STR", "CON"], field="treasure_sense", art="dog", stage=2,
   desc="A huge digging hound. It can smell gold through ten feet of stone.")

sp("mimicling", "Mimicling", "c", "yellow", "magenta", "Monstrosity", "Rare", (2, 14), [14, 10, 14, 5, 12, 8], 8, 13,
   "1:bite,pilfer 5:constrict 9:acid_spit 13:mimic", ["adhesive", "false_appearance"], "opportunist",
   saves=["STR"], imm=["acid"], cimm=["prone"], evo={"to": "grand_mimic", "level": 15}, field="forager", art="chest",
   desc="It looks like a treasure chest. It is not a treasure chest. It does, however, love coins.",
   wild=["engulf"])
sp("grand_mimic", "Grand Mimic", "C", "yellow", "magenta", "Monstrosity", "Very Rare", None, [19, 10, 18, 8, 14, 10], 10, 15,
   "1:bite,pilfer 15:engulf 17:mimic 19:rend", ["adhesive", "false_appearance"], "opportunist",
   saves=["STR", "CON"], imm=["acid"], cimm=["prone"], field="forager", art="chest", stage=2,
   desc="A mimic the size of a wardrobe. Adventurers have mistaken it for a shop.")

sp("emberkit", "Emberkit", "k", "red", "cyan", "Elemental", "Uncommon", (2, 7), [8, 15, 11, 10, 11, 11], 6, 13,
   "1:fire_bolt,quick_strike 4:burning_hands 8:flame_fang 11:scorching_ray 15:fireball",
   ["heated_body", "swift"], "opportunist", saves=["DEX"], res=["fire"], vul=["cold"],
   evo={"to": "pyrevixen", "level": 14}, field="light", art="fox",
   desc="A fox with a tail of living flame. Playful, and terrible at hide and seek.", wild=["ignite", "haste"])
sp("pyrevixen", "Pyrevixen", "K", "red", "cyan", "Elemental", "Rare", None, [10, 18, 14, 14, 14, 14], 8, 15,
   "1:fire_bolt,quick_strike 14:fire_breath 16:elemental_ward 18:fireball 20:haste",
   ["heated_body", "swift"], "opportunist", saves=["DEX", "CHA"], imm=["fire"], vul=["cold"],
   field="light", art="fox", stage=2,
   desc="A nine-tailed fox of white-hot flame. Where it runs, the stone glows for an hour.")

sp("fangvine", "Fangvine", "p", "green", "red", "Plant", "Uncommon", (2, 9), [14, 8, 14, 3, 10, 5], 8, 12,
   "1:vine_lash 3:constrict 6:entangle 9:thorn_volley 13:venom_fang", ["false_appearance", "thorny_body"], "regeneration",
   saves=["STR"], res=["poison"], vul=["fire"], cimm=["blinded", "frightened"],
   evo={"to": "thornwarden", "item": "heartwood_seed"}, art="vine",
   desc="A carnivorous creeper that waits on cellar walls for something warm to wander by.")
sp("thornwarden", "Thornwarden", "P", "green", "red", "Plant", "Rare", None, [18, 8, 18, 6, 12, 8], 10, 15,
   "1:vine_lash,constrict 1:entangle 12:enlarge 15:verdant_cataclysm", ["thorny_body", "regeneration"], "brute",
   saves=["STR", "CON"], res=["poison", "piercing"], vul=["fire"], cimm=["blinded", "frightened"], art="treant", stage=2,
   desc="A hulking knot of thorn and heartwood that guards old groves.")

sp("bogtoad", "Bogtoad", "t", "green", "yellow", "Beast", "Common", (1, 7), [10, 12, 12, 3, 8, 4], 8, 11,
   "1:tongue_lash,poison_spray 6:constrict 10:acid_spit", ["poison_skin", "keen_senses"], "stench",
   saves=["CON"], res=["poison"], evo={"to": "bogking", "level": 12}, art="toad",
   desc="A warty cellar toad. Licking it is a bad idea, which is why it's mostly left alone.")
sp("bogking", "Bogking", "T", "green", "yellow", "Beast", "Uncommon", (12, 20), [16, 10, 18, 4, 10, 6], 10, 13,
   "1:tongue_lash,poison_spray 12:engulf 14:rage 17:poison_breath", ["poison_skin", "brute"], "stench",
   saves=["CON"], imm=["poison"], cimm=["poisoned"], art="toad", stage=2,
   desc="A toad as big as a cart, crowned in lily pads. It swallows its rivals whole.")

sp("pebblet", "Pebblet", "e", "white", "yellow", "Elemental", "Uncommon", (1, 6), [14, 6, 15, 4, 10, 6], 10, 15,
   "1:slam,shield 4:stone_toss 8:earth_tremor 11:stunning_strike 15:boulder_crash",
   ["stone_skin", "siege_monster"], "sure_footed", saves=["CON", "STR"], imm=["poison"], vul=["thunder"],
   cimm=["poisoned", "petrified"], evo={"to": "boulderkin", "level": 12}, art="rock",
   desc="A living pebble with a stubborn little face. It grows by eating gravel.", wild=["harden"])
sp("boulderkin", "Boulderkin", "E", "white", "yellow", "Elemental", "Rare", (14, 22), [18, 6, 18, 5, 10, 6], 10, 17,
   "1:slam,shield 12:enlarge 15:boulder_crash 18:twin_slam", ["stone_skin", "siege_monster"], "sure_footed",
   saves=["CON", "STR"], imm=["poison"], vul=["thunder"], cimm=["poisoned", "petrified"],
   evo={"to": "colossite", "item": "titan_core"}, art="golem", stage=2,
   desc="A boulder with arms. Its punches leave craters.")
sp("colossite", "Colossite", "G", "white", "yellow", "Elemental", "Very Rare", None, [22, 6, 22, 6, 12, 8], 12, 19,
   "1:slam,stone_toss 1:boulder_crash 1:twin_slam 20:verdant_cataclysm", ["stone_skin", "siege_monster"], "sure_footed",
   saves=["CON", "STR"], imm=["poison"], vul=["thunder"], cimm=["poisoned", "petrified", "frightened"],
   art="golem", stage=3, desc="A walking mountain. The ground forgets how to be still around it.")

sp("rustmite", "Rustmite", "x", "red", "cyan", "Monstrosity", "Rare", (3, 14), [12, 14, 12, 2, 13, 6], 8, 14,
   "1:corrode,bite 5:quick_strike 9:shatter 12:reckless_attack", ["metal_eater", "keen_senses"], "lucky",
   saves=["DEX"], field="lockpick", art="bug",
   desc="An insect with feathery antennae that turn iron to rust. Armored foes dread it; locks fear it more.")

sp("snickerimp", "Snickerimp", "i", "red", "green", "Fiend", "Rare", (2, 15), [6, 17, 13, 11, 12, 14], 6, 13,
   "1:pilfer,vicious_mockery 4:fire_bolt 7:blur 10:bane 14:scorching_ray",
   ["devils_sight", "magic_resistance"], "nimble_escape", saves=["DEX", "CHA"], res=["cold", "fire"],
   imm=["poison"], cimm=["poisoned"], field="lockpick", art="imp",
   desc="A giggling devilkin that picks pockets for fun. Teaches no one anything good.",
   wild=["eldritch_blast", "magic_missile"])

sp("webling", "Webling", "s", "white", "red", "Beast", "Common", (2, 10), [10, 15, 11, 2, 10, 4], 6, 13,
   "1:bite,web 5:venom_fang 10:rend", ["web_walker", "keen_senses"], "opportunist",
   saves=["DEX"], cimm=["restrained"], evo={"to": "weaver", "level": 11}, field="trapsense", art="spider",
   desc="A spider the size of a cat. Feels every footstep through its silk.")
sp("weaver", "Gloomweaver", "S", "white", "red", "Beast", "Uncommon", (10, 18), [14, 17, 14, 6, 12, 6], 8, 15,
   "1:bite,web 11:barbed_sting 14:poison_breath 17:blade_flurry", ["web_walker", "opportunist"], "keen_senses",
   saves=["DEX"], cimm=["restrained"], field="trapsense", art="spider", stage=2,
   desc="A spider as big as a pony that hums while it spins.")

sp("grubling", "Grubling", "g", "white", "magenta", "Beast", "Common", (1, 5), [4, 6, 10, 2, 6, 4], 6, 10,
   "1:wriggle 4:harden 7:dodge", ["lucky", "thick_hide"], "lucky",
   saves=["CON"], evo={"to": "chrysalith", "level": 10}, art="grub",
   desc="A pale, useless grub. Old binders say to never throw one back. Nobody listens.")
sp("chrysalith", "Chrysalith", "g", "yellow", "magenta", "Beast", "Uncommon", None, [6, 4, 18, 8, 14, 6], 10, 18,
   "1:wriggle,harden 10:hibernate 12:false_life", ["thick_hide", "verdant_mend"], "lucky",
   saves=["CON", "WIS"], res=["bludgeoning", "piercing", "slashing"], cimm=["prone"],
   evo={"to": "empress_moth", "item": "moonstone"}, art="cocoon", stage=2,
   desc="A hard, humming cocoon. Something inside is waiting for moonlight.")
sp("empress_moth", "Empress Moth", "Q", "magenta", "yellow", "Fey", "Very Rare", None, [10, 20, 16, 16, 20, 18], 10, 16,
   "1:sacred_flame,moonbeam 1:hypnotic_pattern 1:cure_wounds 1:wing_buffet 16:sunburst 19:prismatic_spray",
   ["flyby", "magic_resistance"], "lucky", saves=["DEX", "WIS", "CHA"], res=["radiant", "psychic"],
   cimm=["blinded"], field="light", art="moth", stage=3,
   desc="The grub's secret. Moon-pale wings dusted with dreams. Few believe it until they see one.")

sp("gazelisk", "Gazelisk", "L", "green", "yellow", "Monstrosity", "Very Rare", (3, 16), [18, 9, 18, 4, 13, 8], 10, 15,
   "1:bite,petrify_gaze 8:venom_fang 12:constrict 16:rend", ["brute", "stone_skin"], "savage",
   saves=["CON"], imm=["poison"], cimm=["petrified", "poisoned"], art="lizard", hard=1,
   desc="An eight-legged lizard whose stare turns flesh to stone. Lurks near the statues of its victims.")

sp("goldtail", "Goldtail", "u", "yellow", "white", "Beast", "Very Rare", (2, 22), [6, 20, 10, 8, 14, 16], 6, 16,
   "1:pilfer,dodge 3:quick_strike 8:blur 12:charm", ["skittish", "lucky"], "nimble_escape",
   saves=["DEX"], field="gold_sense", art="ferret",
   desc="A golden ferret that hoards coins in its cheeks. Bolts the moment it sees you.")

sp("broodmatron", "Broodmatron", "W", "magenta", "yellow", "Monstrosity", "Very Rare", None, [18, 16, 17, 8, 14, 10], 10, 16,
   "1:bite,web 1:venom_fang 1:rend 1:poison_breath", ["web_walker", "keen_senses"], "opportunist",
   saves=["DEX", "CON"], cimm=["restrained"], field="trapsense", art="spider", boss=True, legres=1,
   desc="Mother of every webling in the cellars. The Guild posts a standing bounty on her.")

# =========================================================== II. THE SUNKEN CRYPTS (6-10)
sp("rattlebones", "Rattlebones", "z", "white", "yellow", "Undead", "Common", (5, 13), [10, 14, 14, 6, 8, 5], 8, 13,
   "1:bone_shard,claw 5:shield 9:rend 12:grave_smite", ["reassemble", "stalwart"], "lucky",
   saves=["CON"], vul=["bludgeoning"], imm=["poison"], cimm=UNDEAD_CIMM,
   evo={"to": "boneknight", "level": 14}, art="skeleton",
   desc="A skeleton that won't stay down. It rattles when it laughs, and it laughs a lot.")
sp("boneknight", "Boneknight", "Z", "white", "yellow", "Undead", "Rare", (15, 23), [16, 12, 16, 8, 10, 8], 10, 17,
   "1:bone_shard,claw 14:grave_smite 16:shield_of_faith 19:stunning_strike", ["reassemble", "stalwart"], "brute",
   saves=["CON", "STR"], vul=["bludgeoning"], imm=["poison"], cimm=UNDEAD_CIMM, art="skeleton", stage=2,
   desc="A skeleton in rusted plate, still loyal to a kingdom long drowned.")

sp("shambler", "Shambler", "j", "green", "white", "Undead", "Common", (5, 13), [13, 6, 16, 3, 6, 5], 10, 8,
   "1:slam,constrict 6:vampiric_bite 10:howl", ["undead_fortitude", "stench"], "regeneration",
   saves=["CON", "WIS"], imm=["poison"], cimm=UNDEAD_CIMM, evo={"to": "gravegnaw", "level": 12}, art="zombie",
   desc="A slow corpse that keeps coming. Smells exactly how you'd expect.")
sp("gravegnaw", "Gravegnaw", "J", "green", "white", "Undead", "Uncommon", (12, 20), [15, 15, 13, 7, 10, 6], 8, 13,
   "1:slam,claw 12:paralyzing_claw 15:vampiric_bite 18:rend", ["stench", "opportunist"], "undead_fortitude",
   saves=["CON"], res=["necrotic"], imm=["poison"], cimm=UNDEAD_CIMM, art="zombie", stage=2,
   desc="A long-clawed ghoul. Its touch locks muscles in place.")

sp("rimeling", "Rimeling", "c", "cyan", "magenta", "Elemental", "Common", (6, 14), [8, 14, 13, 6, 12, 6], 6, 13,
   "1:ray_of_frost,rime_bite 5:dodge 9:frost_breath 12:elemental_ward", ["luminous", "swift"], "sure_footed",
   saves=["CON"], imm=["cold"], vul=["fire"], evo={"to": "frostmaw", "level": 14}, art="wisp",
   desc="A drifting knot of frost from the flooded crypts. It hums when it's happy.")
sp("frostmaw", "Frostmaw", "C", "cyan", "magenta", "Elemental", "Rare", (16, 24), [16, 14, 17, 6, 12, 8], 10, 16,
   "1:ray_of_frost,bite 14:frost_breath 16:rend 19:haste", ["brute", "stone_skin"], "menacing",
   saves=["CON", "STR"], imm=["cold"], vul=["fire"], cimm=["poisoned", "slowed"], art="quad", stage=2,
   desc="A wolf of packed ice. Its breath leaves the air glittering.")

sp("mournwisp", "Mournwisp", "w", "blue", "yellow", "Undead", "Uncommon", (6, 14), [1, 14, 10, 10, 12, 14], 6, 12,
   "1:chill_touch,cause_fear 6:vampiric_touch 10:keening_wail 13:death_knell",
   ["incorporeal", "shadowmeld"], "consume_life", saves=["DEX", "WIS"], res=["acid", "cold", "fire", "lightning", "thunder"],
   vul=["radiant"], imm=["necrotic", "poison"], cimm=UNDEAD_CIMM + ("prone", "restrained"),
   evo={"to": "keening_shade", "level": 15}, art="ghost",
   desc="The lingering grief of a drowned mourner. It weeps cold tears that never land.")
sp("keening_shade", "Keening Shade", "W", "blue", "yellow", "Undead", "Rare", (16, 25), [1, 16, 12, 12, 14, 18], 8, 14,
   "1:chill_touch,cause_fear 15:keening_wail 17:nightmare 19:hold",
   ["incorporeal", "consume_life"], "shadowmeld", saves=["DEX", "WIS", "CHA"],
   res=["acid", "cold", "fire", "lightning", "thunder"], vul=["radiant"], imm=["necrotic", "poison"],
   cimm=UNDEAD_CIMM + ("prone", "restrained"), art="ghost", stage=2,
   desc="A howling shade. Its wail has stopped hearts.")

sp("gravemoth", "Gravemoth", "a", "white", "magenta", "Beast", "Uncommon", (6, 13), [6, 16, 10, 3, 12, 6], 6, 13,
   "1:wing_buffet,bite 4:blindness 8:death_knell 11:dodge", ["flyby", "blinding_dust"], "lucky",
   saves=["DEX"], res=["necrotic"], art="moth",
   desc="A moth that feeds on grave candles. Its wings shed blinding bone dust.")

sp("wickling", "Wickling", "l", "yellow", "cyan", "Construct", "Uncommon", (6, 14), [4, 12, 12, 10, 14, 12], 6, 12,
   "1:produce_flame,death_knell 5:faerie_fire 9:burning_hands 13:false_life",
   ["heated_body", "luminous"], "spellsurge", saves=["WIS"], res=["fire"], vul=["cold"], cimm=CONSTRUCT_CIMM,
   evo={"to": "gloamchandelier", "level": 15}, field="light", art="candle",
   desc="A grave candle that got up and walked off. It is very proud of its flame.")
sp("gloamchandelier", "Gloamchandelier", "L", "yellow", "cyan", "Construct", "Rare", None, [8, 10, 16, 14, 16, 16], 8, 15,
   "1:produce_flame,death_knell 15:fireball 17:keening_wail 19:hypnotic_pattern",
   ["heated_body", "luminous"], "spellsurge", saves=["WIS", "CHA"], res=["fire", "necrotic"], vul=["cold"],
   cimm=CONSTRUCT_CIMM, field="light", art="candle", stage=2,
   desc="A haunted chandelier dripping with ghostfire. It sings dirges in a dozen voices.")

sp("tombhound", "Tombhound", "d", "white", "red", "Undead", "Uncommon", (6, 13), [14, 14, 13, 3, 12, 6], 8, 13,
   "1:bite,howl 5:pounce 9:hunters_mark 11:rend 13:necrotic_breath", ["pack_tactics", "keen_senses"], "undead_fortitude",
   saves=["CON"], imm=["poison"], cimm=UNDEAD_CIMM, field="keen_nose", art="dog",
   desc="A skeletal hound that still answers a dead master's whistle.")

sp("gloomshade", "Gloomshade", "h", "blue", "white", "Undead", "Rare", (7, 17), [8, 16, 14, 8, 12, 10], 8, 13,
   "1:chill_touch,enervate 6:blur 10:umbral_strike 14:blindness 17:false_life",
   ["shadowmeld", "incorporeal"], "opportunist", saves=["DEX"], res=["acid", "cold", "fire", "lightning"],
   vul=["radiant"], imm=["necrotic", "poison"], cimm=UNDEAD_CIMM + ("prone",), art="ghost",
   desc="A living shadow that drains the strength from whatever it touches.")

sp("ossuary", "Ossuary Golem", "G", "white", "yellow", "Construct", "Rare", (8, 17), [20, 6, 20, 3, 8, 3], 10, 15,
   "1:slam,bone_shard 8:stunning_strike 12:earth_tremor 15:twin_slam", ["siege_monster", "thick_hide"], "stalwart",
   saves=["CON"], res=["necrotic"], imm=["poison", "psychic"], cimm=CONSTRUCT_CIMM + ("paralyzed",), art="golem",
   desc="A thousand bones bound into one hulking guardian by a long-dead priest.")

sp("bloodmote", "Bloodmote", "V", "red", "white", "Undead", "Very Rare", (8, 22), [16, 18, 16, 11, 10, 14], 8, 15,
   "1:vampiric_bite,charm 8:rend 12:vampiric_touch 16:hypnotic_pattern 19:blur",
   ["regeneration", "vampiric"], "magic_resistance", saves=["DEX", "WIS"], res=["necrotic"], imm=["poison"],
   vul=["radiant"], cimm=UNDEAD_CIMM, art="vampire", hard=1,
   desc="A young vampire with old manners. It will be very polite while it drinks you.")

sp("hollow_abbot", "The Hollow Abbot", "A", "magenta", "yellow", "Undead", "Very Rare", None, [10, 14, 19, 16, 18, 18], 10, 17,
   "1:inflict_wounds,death_knell 1:hold 1:keening_wail 1:unholy_mend 1:bane",
   ["magic_resistance", "undead_fortitude"], "consume_life", saves=["WIS", "CHA"], res=["necrotic", "cold"],
   imm=["poison"], vul=["radiant"], cimm=UNDEAD_CIMM, art="lich", boss=True, legres=1,
   desc="The last priest of the drowned abbey, still saying mass for a congregation of bones.")

sp("vael", "Vael the Undying", "N", "magenta", "white", "Undead", "Legendary", (9, 99), [11, 16, 16, 20, 16, 16], 10, 17,
   "1:ray_of_frost,chill_touch 1:hold 1:cause_fear 1:shield 8:finger_of_death 12:power_word_stun 16:disintegrate",
   ["magic_resistance", "undead_fortitude"], "consume_life", saves=["CON", "INT", "WIS"],
   res=["cold", "lightning", "necrotic"], imm=["poison"], vul=["radiant"], cimm=UNDEAD_CIMM + ("paralyzed",),
   art="lich", legres=2, hard=2,
   desc="An archmage who outlived death. Some say Vael wants to be bound, to finally rest.")

# =========================================================== III. THE EMBERFORGE HALLS (11-15)
sp("cinderling", "Cinderling", "c", "red", "white", "Elemental", "Common", (10, 18), [8, 15, 12, 6, 10, 7], 6, 13,
   "1:fire_bolt,ignite 5:burning_hands 9:scorching_ray 13:fire_breath", ["heated_body", "swift"], "death_burst",
   saves=["DEX"], imm=["fire", "poison"], vul=["cold"], cimm=["poisoned"],
   evo={"to": "blazeheart", "level": 14}, field="light", art="flame",
   desc="A flicker of living flame that escaped the old forges.")
sp("blazeheart", "Blazeheart", "C", "red", "white", "Elemental", "Rare", (17, 25), [12, 17, 16, 8, 12, 10], 8, 15,
   "1:fire_bolt,ignite 14:fireball 16:fire_breath 18:haste", ["heated_body", "death_burst"], "swift",
   saves=["DEX", "CON"], imm=["fire", "poison"], vul=["cold"], cimm=["poisoned", "restrained"],
   field="light", art="flame", stage=2,
   desc="A roaring pillar of fire with a molten core.")

sp("cogbug", "Cogbug", "q", "cyan", "yellow", "Construct", "Common", (10, 18), [10, 12, 12, 4, 10, 3], 8, 15,
   "1:shocking_grasp,shield 5:quick_strike 9:claw 12:shatter", ["thick_hide", "overclock"], "lucky",
   saves=["CON"], imm=["poison", "psychic"], cimm=CONSTRUCT_CIMM, evo={"to": "clockwork_mantis", "level": 15},
   field="lockpick", art="beetle",
   desc="A clockwork beetle built to clean the forges. It still tidies things, aggressively.")
sp("clockwork_mantis", "Clockwork Mantis", "Q", "cyan", "yellow", "Construct", "Rare", None, [16, 18, 14, 6, 12, 4], 8, 17,
   "1:shocking_grasp,quick_strike 15:blade_flurry 17:stunning_strike 19:haste", ["overclock", "savage"], "thick_hide",
   saves=["DEX"], imm=["poison", "psychic"], cimm=CONSTRUCT_CIMM, field="lockpick", art="mantis", stage=2,
   desc="Scything brass forearms and a ticking heart. Extremely precise.")

sp("slagmander", "Slagmander", "n", "red", "yellow", "Elemental", "Uncommon", (10, 17), [14, 12, 15, 4, 10, 6], 10, 14,
   "1:bite,ember_spit 6:fire_breath 10:tail_sweep 14:rage", ["heated_body", "brute"], "regeneration",
   saves=["CON"], imm=["fire"], vul=["cold"], evo={"to": "magma_drake", "item": "ember_core"}, art="lizard",
   desc="A salamander that bathes in slag. Its footprints smoke.")
sp("magma_drake", "Magma Drake", "N", "red", "yellow", "Dragon", "Very Rare", None, [19, 12, 19, 8, 12, 12], 10, 17,
   "1:bite,ember_spit 1:fire_breath 1:tail_sweep 15:rend 18:frightful_presence", ["heated_body", "brute"], "menacing",
   saves=["CON", "DEX"], imm=["fire"], vul=["cold"], art="dragon", stage=2,
   desc="The slagmander's true shape: a squat drake with lava running in its veins.")

sp("hollowplate", "Hollowplate", "H", "white", "yellow", "Construct", "Uncommon", (10, 18), [15, 11, 15, 3, 8, 3], 8, 18,
   "1:slam,shield 5:twin_slam 9:stunning_strike 12:goad 14:second_wind", ["stalwart", "thick_hide"], "reassemble",
   saves=["CON"], imm=["poison", "psychic"], cimm=CONSTRUCT_CIMM + ("blinded", "paralyzed"),
   evo={"to": "bulwark", "level": 16}, art="armor",
   desc="An empty suit of armor still guarding a forge that went cold centuries ago.")
sp("bulwark", "Bulwark Sentinel", "H", "cyan", "yellow", "Construct", "Rare", None, [19, 10, 18, 3, 10, 3], 10, 20,
   "1:slam,shield 16:shield_of_faith 18:boulder_crash 20:goad", ["stalwart", "thick_hide"], "reassemble",
   saves=["CON", "STR"], imm=["poison", "psychic"], cimm=CONSTRUCT_CIMM + ("blinded", "paralyzed"),
   art="armor", stage=2, desc="A tower shield with legs. Nothing gets past it. Nothing.")

sp("gargrin", "Gargrin", "g", "white", "red", "Elemental", "Uncommon", (10, 19), [15, 11, 16, 6, 11, 7], 8, 15,
   "1:claw,bite 6:wing_buffet 10:pounce 14:stunning_strike", ["false_appearance", "stone_skin"], "keen_senses",
   saves=["CON"], imm=["poison"], cimm=["petrified", "poisoned"], field="trapsense", art="gargoyle",
   desc="A grinning gargoyle that sits so still you'll swear it's a statue. Until it isn't.")

sp("sootmeph", "Sootmeph", "i", "white", "red", "Elemental", "Common", (10, 17), [5, 14, 10, 9, 11, 10], 6, 12,
   "1:claw,soot_cloud 4:fire_bolt 8:volatile_burst 11:blur", ["death_burst", "devils_sight"], "lucky",
   saves=["DEX"], imm=["fire", "poison"], cimm=["poisoned"], art="imp",
   desc="A sooty little imp of smoke. It sulks, swears, and occasionally explodes.")

sp("voltwisp", "Voltwisp", "w", "yellow", "cyan", "Elemental", "Uncommon", (10, 18), [4, 17, 10, 10, 12, 10], 6, 14,
   "1:shocking_grasp,quick_strike 5:thunderwave 9:lightning_bolt 13:storm_lash", ["static_body", "swift"], "luminous",
   saves=["DEX"], imm=["lightning", "poison"], res=["thunder"], cimm=["poisoned", "paralyzed"],
   evo={"to": "tempest_djinn", "item": "storm_shard"}, field="light", art="wisp",
   desc="A crackling ball of lightning that lives in the forge's old lightning rods.")
sp("tempest_djinn", "Tempest Djinn", "J", "yellow", "cyan", "Elemental", "Very Rare", None, [16, 20, 16, 14, 14, 16], 8, 17,
   "1:shocking_grasp,storm_lash 1:thunderwave 1:lightning_bolt 1:haste 18:lightning_breath",
   ["static_body", "swift"], "magic_resistance", saves=["DEX", "WIS"], imm=["lightning", "poison", "thunder"],
   cimm=["poisoned", "paralyzed", "prone"], field="light", art="djinn", stage=2,
   desc="A storm with a face. It laughs in thunderclaps.")

sp("brassjaw", "Brassjaw", "d", "yellow", "cyan", "Construct", "Rare", (11, 19), [17, 12, 17, 4, 10, 6], 10, 17,
   "1:bite,fire_breath 8:pounce 12:rend 15:howl", ["heated_body", "keen_senses"], "charge",
   saves=["CON"], imm=["fire", "poison", "psychic"], cimm=CONSTRUCT_CIMM, field="treasure_sense", art="dog",
   desc="A clockwork hound with a furnace for a belly. It sniffs out metal.")

sp("emberwyrmling", "Emberwyrmling", "n", "red", "yellow", "Dragon", "Very Rare", (11, 24), [17, 12, 16, 12, 11, 15], 10, 17,
   "1:bite,fire_breath 6:claw 10:frightful_presence 14:wing_buffet 17:fireball",
   ["menacing", "brute"], "magic_resistance", saves=["DEX", "CON", "CHA"], imm=["fire"],
   evo={"to": "elder_emberwyrm", "level": 18}, art="dragon", hard=1,
   desc="A young red dragon, arrogant and sulky. It will be enormous one day, and it knows it.")
sp("elder_emberwyrm", "Elder Emberwyrm", "D", "red", "yellow", "Dragon", "Legendary", None, [23, 10, 21, 14, 13, 19], 12, 19,
   "1:bite,fire_breath 1:claw 1:frightful_presence 1:fireball 18:rend", ["menacing", "brute"], "magic_resistance",
   saves=["DEX", "CON", "WIS", "CHA"], imm=["fire"], art="dragon", stage=2, legres=1,
   desc="A dragon in its terrible prime. Its scales are hot enough to forge on.")

sp("forgefather", "The Forgefather", "F", "yellow", "cyan", "Construct", "Very Rare", None, [22, 9, 20, 8, 12, 6], 12, 19,
   "1:slam,twin_slam 1:fire_breath 1:stunning_strike 1:shield 1:earth_tremor", ["siege_monster", "magic_resistance"],
   "overclock", saves=["CON", "STR"], imm=["fire", "poison", "psychic"], cimm=CONSTRUCT_CIMM + ("paralyzed",),
   art="golem", boss=True, legres=1,
   desc="The great automaton that ran the Emberforge. It is still waiting for its next order.")

sp("aurelion", "Aurelion, the Sunwyrm", "A", "yellow", "white", "Celestial", "Legendary", (12, 99), [21, 14, 20, 16, 18, 20], 12, 19,
   "1:bite,sun_breath 1:guiding_bolt 1:cure_wounds 8:sunburst 12:frightful_presence 16:radiant_smite",
   ["magic_resistance", "luminous"], "menacing", saves=["DEX", "CON", "WIS", "CHA"], imm=["radiant", "fire"],
   cimm=["blinded", "charmed", "frightened"], field="light", art="dragon", legres=2, hard=2,
   desc="A golden dragon of the sun, imprisoned beneath the earth for a crime no one remembers.")

# =========================================================== IV. THE FEYWILD RIFT (16-20)
sp("pixling", "Pixling", "y", "magenta", "cyan", "Fey", "Common", (15, 22), [3, 18, 10, 14, 13, 15], 6, 15,
   "1:vicious_mockery,faerie_fire 4:sleep 8:blur 12:charm 15:hypnotic_pattern", ["fey_ancestry", "magic_resistance"], "lucky",
   saves=["DEX", "CHA"], art="fairy", desc="A rude little fairy. Will put you to sleep and draw on your face.",
   wild=["eldritch_blast", "magic_missile"])

sp("thornhart", "Thornhart", "h", "green", "yellow", "Fey", "Uncommon", (15, 22), [16, 14, 14, 4, 13, 8], 10, 14,
   "1:gore,entangle 6:pounce 10:thorn_volley 14:cure_wounds", ["charge", "stalwart"], "verdant_mend",
   saves=["STR", "WIS"], evo={"to": "elderhart", "level": 17}, art="deer",
   desc="A stag with antlers of living briar. It charges anything that threatens the grove.")
sp("elderhart", "Elderhart", "H", "green", "yellow", "Fey", "Rare", None, [20, 14, 18, 8, 16, 12], 10, 16,
   "1:gore,entangle 17:moonbeam 18:earth_tremor 20:verdant_cataclysm", ["charge", "verdant_mend"], "stalwart",
   saves=["STR", "WIS"], art="deer", stage=2,
   desc="The grove's old king. Flowers bloom where it steps.")

sp("lullabaa", "Lullabaa", "b", "white", "magenta", "Fey", "Uncommon", (15, 22), [8, 10, 14, 8, 14, 14], 8, 12,
   "1:slam,lullaby 6:psychic_needle 10:hypnotic_pattern 14:hibernate", ["binding_aura", "fey_ancestry"], "telepathic",
   saves=["WIS"], art="sheep",
   desc="A dream-sheep with wool like clouds. Binders swear by them: everything is easier to bind when you're sleepy.")

sp("flickerfox", "Flickerfox", "k", "cyan", "magenta", "Fey", "Rare", (15, 24), [10, 19, 12, 10, 14, 12], 8, 15,
   "1:bite,quick_strike 5:blur 9:hunters_mark 13:phase_strike", ["blink", "swift"], "opportunist",
   saves=["DEX"], art="fox", desc="A fox that is never quite where it appears to be.")

sp("moonmoth", "Moonmoth", "a", "blue", "yellow", "Fey", "Uncommon", (15, 21), [5, 16, 10, 10, 15, 12], 6, 13,
   "1:sacred_flame,wing_buffet 5:moonbeam 9:cure_wounds 13:blindness", ["flyby", "luminous"], "magic_resistance",
   saves=["DEX", "WIS"], res=["radiant"], field="light", art="moth",
   desc="A moth that glows like the full moon. It heals what it lands on.")

sp("lurelight", "Lurelight", "o", "yellow", "blue", "Undead", "Rare", (16, 25), [1, 22, 10, 13, 14, 11], 6, 18,
   "1:shocking_grasp,blur 6:vampiric_touch 10:lightning_bolt", ["incorporeal", "consume_life"], "luminous",
   saves=["DEX"], res=["acid", "cold", "fire", "necrotic", "thunder"], imm=["lightning", "poison"],
   cimm=UNDEAD_CIMM + ("prone", "restrained"), field="light", art="wisp",
   desc="A will-o'-the-wisp that leads delvers into pits, then feeds on their fading lives.")

sp("pipesong", "Pipesong", "f", "green", "magenta", "Fey", "Uncommon", (15, 22), [12, 16, 11, 12, 10, 14], 8, 14,
   "1:gore,vicious_mockery 5:charm 9:inspiring_tune 13:hypnotic_pattern", ["binding_aura", "magic_resistance"], "lucky",
   saves=["DEX", "CHA"], art="satyr",
   desc="A goat-legged piper. Its songs make monsters forget why they were angry.")

sp("thoughtleech", "Thoughtleech", "l", "magenta", "green", "Aberration", "Rare", (16, 25), [6, 12, 12, 18, 15, 10], 8, 13,
   "1:psychic_needle,leech 6:mind_blast 11:hold 15:nightmare", ["telepathic", "magic_resistance"], "opportunist",
   saves=["INT", "WIS"], res=["psychic"], art="worm",
   desc="A glistening worm that feeds on thoughts. It knows what you'll do next.")

sp("starhorn", "Starhorn", "U", "white", "yellow", "Celestial", "Very Rare", (16, 25), [18, 14, 15, 11, 17, 16], 10, 16,
   "1:gore,cure_wounds 5:radiant_smite 9:shield_of_faith 13:sunburst 17:blur", ["magic_resistance", "verdant_mend"], "charge",
   saves=["WIS", "CHA"], res=["radiant"], imm=["poison"], cimm=["charmed", "paralyzed", "poisoned"], art="deer", hard=1,
   desc="A horned steed of starlight. It only allows the pure of heart to bind it. (It's not very strict about it.)")

sp("prismwing", "Prismwing", "n", "magenta", "cyan", "Dragon", "Very Rare", (16, 25), [6, 20, 13, 14, 12, 16], 6, 16,
   "1:bite,euphoria_breath 5:chromatic_orb 9:blur 13:hypnotic_pattern 17:prismatic_spray", ["blink", "magic_resistance"],
   "lucky", saves=["DEX", "CHA"], art="dragon", wild=["magic_missile"], hard=1,
   desc="A tiny dragon with butterfly wings that shift through every color. Mischievous beyond reason.")

sp("thorn_queen", "The Thorn Queen", "Q", "green", "magenta", "Fey", "Very Rare", None, [14, 18, 20, 16, 18, 20], 10, 17,
   "1:eldritch_blast,entangle 1:moonbeam 1:thorn_volley 1:hold 1:verdant_cataclysm", ["magic_resistance", "fey_ancestry"], "verdant_mend",
   saves=["DEX", "WIS", "CHA"], res=["poison", "psychic"], art="fairy", boss=True, legres=1,
   desc="Monarch of the Rift, crowned in brambles. She collects binders the way they collect monsters.")

sp("sylvanthe", "Sylvanthe, Heart of the Wood", "Y", "green", "yellow", "Fey", "Legendary", (16, 99),
   [16, 18, 20, 18, 22, 20], 10, 18,
   "1:entangle,moonbeam 1:cure_wounds 1:hypnotic_pattern 8:thorn_volley 14:verdant_cataclysm",
   ["verdant_mend", "magic_resistance"], "fey_ancestry", saves=["CON", "WIS", "CHA"], res=["poison", "psychic", "radiant"],
   cimm=["charmed", "frightened"], field="healer", art="treant", legres=2, hard=2,
   desc="The living soul of every forest that ever grew. It dreams in seasons.")

# =========================================================== V. THE ABYSSAL DEEP (21-25)
sp("cindermaw", "Cindermaw", "d", "red", "magenta", "Fiend", "Uncommon", (20, 99), [17, 12, 14, 6, 13, 6], 8, 15,
   "1:bite,fire_breath 6:pounce 10:rend", ["pack_tactics", "keen_senses"], "brute",
   saves=["DEX"], imm=["fire"], field="keen_nose", art="dog",
   desc="A hellhound pup with smoke for breath. It is a very good boy, by fiend standards.")

sp("gremspawn", "Gremspawn", "i", "green", "magenta", "Fiend", "Common", (20, 99), [5, 17, 10, 7, 10, 10], 6, 13,
   "1:claw,cause_fear 5:blur 9:barbed_sting", ["magic_resistance", "nimble_escape"], "devils_sight",
   saves=["DEX"], res=["cold", "fire", "lightning"], imm=["poison"], cimm=["poisoned"], art="imp",
   desc="A spiteful little demon that cackles from the shadows.")

sp("babblemaw", "Babblemaw", "o", "magenta", "green", "Aberration", "Uncommon", (20, 99), [10, 8, 16, 3, 10, 6], 10, 9,
   "1:bite,maddening_gibber 6:blindness 10:engulf", ["gibbering", "amorphous"], "regeneration",
   saves=["CON"], cimm=["prone"], art="blob",
   desc="A heap of eyes and mouths, all talking at once. None of them are saying anything good.")

sp("oculoth", "Oculoth", "e", "magenta", "yellow", "Aberration", "Rare", (20, 99), [3, 14, 14, 16, 14, 12], 8, 14,
   "1:eye_ray,psychic_needle 5:blindness 9:hold 13:mind_blast", ["all_seeing", "telepathic"], "magic_resistance",
   saves=["WIS"], cimm=["blinded", "prone"], art="eye",
   desc="A floating eye with a crown of stalks. Each one fires something different.")

sp("voidjelly", "Voidjelly", "o", "blue", "magenta", "Ooze", "Rare", (20, 99), [14, 6, 18, 6, 10, 4], 10, 10,
   "1:acidic_touch,psychic_needle 6:engulf 10:mind_blast", ["amorphous", "acidic_body"], "telepathic",
   saves=["CON"], res=["acid", "psychic", "cold"], cimm=OOZE_CIMM, art="blob",
   desc="A jelly of starless black that dissolves flesh and memory alike.")

sp("hookfiend", "Hookfiend", "B", "red", "white", "Fiend", "Rare", (21, 99), [16, 15, 16, 10, 12, 10], 10, 16,
   "1:rend,barbed_sting 6:cause_fear 10:hold", ["devils_sight", "magic_resistance"], "savage",
   saves=["STR", "CON"], res=["cold", "slashing"], imm=["fire", "poison"], cimm=["poisoned"], art="devil",
   desc="A bony devil hung with hooks. It collects trophies from every binder it beats.")

sp("umbraldrake", "Umbraldrake", "D", "blue", "magenta", "Dragon", "Very Rare", (21, 99), [19, 14, 18, 12, 13, 17], 10, 18,
   "1:bite,necrotic_breath 6:rend 10:frightful_presence 14:umbral_strike", ["shadowmeld", "menacing"], "brute",
   saves=["DEX", "CON", "CHA"], imm=["necrotic"], res=["poison"], art="dragon", hard=1,
   desc="A dragon that fell into the dark and was changed by it. It breathes shadow.")

sp("maw_of_deep", "The Maw of the Deep", "M", "magenta", "yellow", "Aberration", "Very Rare", None, [22, 10, 24, 18, 18, 18], 12, 18,
   "1:mind_blast,engulf 1:eye_ray 1:rend 1:nightmare", ["magic_resistance", "telepathic"], "regeneration",
   saves=["CON", "INT", "WIS"], res=["psychic", "acid"], cimm=["prone", "frightened"], art="eye", boss=True, legres=2,
   desc="The thing at the bottom. Everything in the Undervault fled downward from it, once.")

sp("malgareth", "Malgareth, the Ashen Duke", "M", "red", "yellow", "Fiend", "Legendary", (21, 99), [24, 14, 24, 18, 16, 22], 12, 19,
   "1:rend,fire_breath 1:frightful_presence 1:hold 1:fireball 10:power_word_stun", ["magic_resistance", "menacing"],
   "devils_sight", saves=["STR", "CON", "WIS", "CHA"], res=["cold"], imm=["fire", "poison"], cimm=["poisoned", "frightened"],
   art="devil", legres=2, hard=2,
   desc="A duke of the Nine Ashes, sealed below the world. He offers deals. Do not take them.")

sp("unblinking", "The Unblinking", "E", "magenta", "white", "Aberration", "Legendary", (21, 99), [10, 14, 20, 22, 22, 20], 12, 18,
   "1:eye_ray,mind_blast 1:hold 1:disintegrate 1:nightmare 10:power_word_stun", ["all_seeing", "telepathic"],
   "magic_resistance", saves=["INT", "WIS", "CHA"], res=["psychic"], cimm=["blinded", "prone", "charmed"], art="eye",
   legres=2, hard=2, desc="An eye the size of a house that has never once closed. It has seen your future.")

# =========================================================== SECOND WAVE
# ---------------------------------------------------------- I. Mossy Cellars
sp("sludgeling", "Sludgeling", "o", "cyan", "yellow", "Ooze", "Common", (1, 7), [9, 5, 15, 1, 6, 3], 10, 8,
   "1:acidic_touch,mitosis 5:corrode 8:acid_spit 11:engulf", ["amorphous", "adaptive"], "salvager",
   saves=["CON"], res=["acid"], cimm=OOZE_CIMM, evo={"to": "sludgemother", "level": 13}, field="scavenger", art="jelly",
   desc="A dripping puddle that splits in two when frightened. Both halves come back later.", wild=["hibernate"])
sp("sludgemother", "Sludgemother", "O", "cyan", "yellow", "Ooze", "Uncommon", (14, 22), [15, 5, 20, 2, 8, 4], 12, 9,
   "1:acidic_touch,mitosis 13:engulf 15:devour 18:acid_spit", ["amorphous", "adaptive"], "salvager",
   saves=["CON"], res=["acid", "poison"], cimm=OOZE_CIMM, field="scavenger", art="jelly", stage=2,
   desc="A heaving pool of sludge with a dozen little sludgelings riding in it.")

sp("herbling", "Herbling", "h", "green", "yellow", "Plant", "Common", (1, 6), [5, 10, 12, 8, 14, 9], 6, 11,
   "1:thorn_whip,cure_wounds 4:spore_puff 7:purify 10:pollen_burst", ["verdant_mend", "photosynth"], "lucky",
   saves=["WIS"], res=["poison"], vul=["fire"], evo={"to": "mandrake", "level": 12}, field="herbalist", art="sprout",
   desc="A bundle of cellar herbs that pulled itself out of the ground. It leaves useful leaves wherever it naps.",
   wild=["bless"])
sp("mandrake", "Mandrake", "H", "green", "yellow", "Plant", "Rare", None, [10, 10, 16, 10, 16, 14], 8, 13,
   "1:thorn_whip,cure_wounds 12:mandrake_shriek 14:rot_spores 17:verdant_cataclysm", ["verdant_mend", "photosynth"],
   "lucky", saves=["WIS", "CON"], res=["poison"], vul=["fire"], field="herbalist", art="mandrake", stage=2,
   desc="A root with a screaming face. Delvers stuff wax in their ears before binding one.")

sp("gumsnail", "Gumsnail", "s", "yellow", "cyan", "Beast", "Common", (1, 8), [8, 3, 16, 2, 10, 5], 10, 17,
   "1:wriggle,harden 5:acid_spit 9:hibernate 13:shield", ["salvager", "adhesive"], "thick_hide",
   saves=["CON"], res=["acid"], cimm=["prone"], art="snail",
   desc="A slow, sticky snail. Binders keep one around: it glues failed vessels back together.")

sp("hoardling", "Hoardling", "n", "yellow", "magenta", "Dragon", "Very Rare", (2, 14), [10, 14, 13, 12, 10, 14], 8, 15,
   "1:bite,pilfer 4:avarice_breath 8:claw 12:frightful_presence", ["dragons_hoard", "lucky"], "sticky_fingers",
   saves=["DEX", "CHA"], res=["fire"], evo={"to": "hoardwyrm", "level": 15}, field="scavenger", art="dragon", hard=1,
   desc="A dragon no bigger than a cat, curled on a nest of stolen coins. The more gold you carry, the braver it gets.")
sp("hoardwyrm", "Hoardwyrm", "N", "yellow", "magenta", "Dragon", "Very Rare", None, [18, 12, 18, 14, 12, 18], 10, 17,
   "1:bite,pilfer 1:avarice_breath 15:rend 17:frightful_presence 19:fireball", ["dragons_hoard", "lucky"],
   "sticky_fingers", saves=["DEX", "CON", "CHA"], res=["fire"], imm=["poison"], field="scavenger", art="dragon",
   stage=2, desc="A gilded wyrm armored in fused coins. It can tell the weight of your purse from across a cavern.")

sp("lanternfly", "Lanternfly", "a", "yellow", "white", "Beast", "Uncommon", (1, 9), [3, 16, 8, 4, 14, 8], 6, 13,
   "1:wing_buffet,faerie_fire 5:dodge 9:blindness 12:sacred_flame", ["luminous", "flyby"], "lucky",
   saves=["DEX"], cimm=["blinded"], field="gleam_sense", art="moth",
   desc="A beetle whose tail-lamp flickers brighter near anything Gleaming. Shiny hunters carry one everywhere.")

sp("cave_newt", "Cave Newt", "t", "white", "magenta", "Beast", "Common", (1, 7), [9, 14, 11, 4, 12, 5], 6, 12,
   "1:bite,tongue_lash 4:quick_strike 8:acid_spit 11:dodge", ["keen_senses", "swift"], "regeneration",
   saves=["DEX"], evo={"to": "grottolotl", "level": 12}, field="pathfinder", art="lizard",
   desc="A pale, blind little newt that always knows which way is down.")
sp("grottolotl", "Grottolotl", "T", "magenta", "white", "Beast", "Uncommon", (13, 20), [14, 14, 16, 6, 14, 10], 10, 14,
   "1:bite,tongue_lash 12:second_wind 14:rend 16:cure_wounds 18:tail_sweep", ["keen_senses", "regeneration"], "swift",
   saves=["DEX", "CON"], res=["acid"], field="pathfinder", art="lizard", stage=2,
   desc="A frilled, smiling cave salamander. Cut off a limb and it grows two.")

sp("mold_monarch", "The Mold Monarch", "K", "green", "magenta", "Plant", "Very Rare", None, [17, 8, 20, 12, 16, 16], 10, 16,
   "1:slam,sleep 1:stinking_cloud 1:poison_breath 1:rot_spores 1:constrict", ["stench", "poison_skin"], "regeneration",
   saves=["CON", "WIS"], imm=["poison"], vul=["fire"], cimm=["poisoned"], art="mushroom", boss=True, legres=1,
   desc="A bloated fungal king on a throne of rot. Half the cellar's mushrooms are its children, and all of them are listening.")

# ---------------------------------------------------------- II. Sunken Crypts
sp("censerling", "Censerling", "l", "yellow", "white", "Celestial", "Uncommon", (6, 14), [6, 10, 12, 10, 15, 13], 8, 13,
   "1:sacred_flame,bless 4:turn_undead 8:cure_wounds 11:purify 14:guiding_bolt", ["radiant_aura", "luminous"],
   "binding_aura", saves=["WIS"], res=["radiant"], cimm=["blinded"], evo={"to": "sanctum_bell", "level": 15},
   field="light", art="censer",
   desc="A swinging incense burner that still says its prayers. The dead in the crypts hate the smell.")
sp("sanctum_bell", "Sanctum Bell", "L", "yellow", "white", "Celestial", "Rare", None, [14, 8, 18, 10, 18, 16], 10, 17,
   "1:sacred_flame,bless 15:lay_on_hands 17:dispel 19:sunburst", ["radiant_aura", "luminous"], "binding_aura",
   saves=["WIS", "CHA"], res=["radiant", "necrotic"], cimm=["blinded", "frightened"], field="light", art="bell", stage=2,
   desc="A great bronze chapel bell that rings on its own. Every toll burns the restless dead.")

sp("skullcrab", "Skullcrab", "x", "white", "yellow", "Beast", "Common", (6, 13), [12, 10, 14, 2, 10, 4], 8, 16,
   "1:claw,shield 5:bite 9:harden 12:rend", ["false_appearance", "thick_hide"], "sticky_fingers",
   saves=["CON"], res=["necrotic"], field="scavenger", art="crab",
   desc="A hermit crab that lives in a stolen skull. It picks through grave goods for shiny things.")

sp("carrion_swarm", "Carrion Swarm", "m", "white", "green", "Beast", "Common", (6, 14), [6, 14, 10, 1, 10, 2], 8, 11,
   "1:bite,quick_strike 5:venom_fang 9:blade_flurry", ["swarm", "keen_senses"], "opportunist",
   saves=["DEX"], cimm=["charmed", "frightened", "prone", "restrained"], art="bug",
   desc="A hissing carpet of crypt beetles. Swords pass right through it; fire does not.")

sp("embalmer_ooze", "Embalmer Ooze", "o", "magenta", "cyan", "Ooze", "Uncommon", (6, 14), [13, 5, 17, 3, 8, 3], 10, 9,
   "1:acidic_touch,rot_spores 6:engulf 10:mitosis 13:poison_breath", ["adaptive", "amorphous"], "regeneration",
   saves=["CON"], res=["necrotic", "acid"], imm=["poison"], cimm=OOZE_CIMM + ("poisoned",), art="jelly",
   desc="Old embalming fluid that got up and wandered off. It preserves whatever it eats - for later.")

sp("gravecrow", "Gravecrow", "v", "white", "red", "Beast", "Uncommon", (6, 14), [6, 16, 10, 8, 14, 8], 6, 13,
   "1:bite,pilfer 4:wing_buffet 8:death_knell 11:cause_fear 14:blur", ["sticky_fingers", "flyby"], "jinx",
   saves=["DEX", "WIS"], res=["necrotic"], evo={"to": "omen_raven", "level": 15}, field="pathfinder", art="bird",
   desc="A black crow that steals coins from the eyes of the dead. It knows every way out of the crypts.")
sp("omen_raven", "Omen Raven", "V", "magenta", "red", "Beast", "Rare", (17, 25), [10, 18, 14, 12, 16, 14], 8, 15,
   "1:bite,pilfer 15:death_knell 16:nightmare 18:bane 20:keening_wail", ["jinx", "flyby"], "sticky_fingers",
   saves=["DEX", "WIS", "CHA"], res=["necrotic"], field="pathfinder", art="bird", stage=2,
   desc="A raven whose shadow falls a moment before it does. Bad luck follows it like a smell.")

sp("poppet", "Poppet", "p", "magenta", "yellow", "Construct", "Rare", (7, 16), [4, 14, 10, 12, 14, 14], 6, 12,
   "1:vicious_mockery,voodoo_link 5:bane 9:psychic_needle 13:cause_fear 16:nightmare", ["martyr", "reassemble"], "jinx",
   saves=["WIS", "CHA"], imm=["poison"], vul=["fire"], cimm=CONSTRUCT_CIMM, art="doll",
   desc="A stitched cloth doll with button eyes and a pincushion heart. Whatever it feels, its enemy feels too.")

sp("bonewyrm", "Bonewyrm", "D", "white", "magenta", "Dragon", "Very Rare", (8, 20), [17, 12, 17, 10, 12, 14], 10, 16,
   "1:bite,necrotic_breath 6:claw 10:frightful_presence 13:grave_smite 17:rend", ["undead_fortitude", "menacing"],
   "consume_life", saves=["CON", "WIS"], imm=["necrotic", "poison"], vul=["radiant"], cimm=UNDEAD_CIMM,
   field="warden", art="dragon", hard=1,
   desc="The rattling skeleton of a drake that died on its hoard and refused to leave it.")

sp("drowned_knight", "The Drowned Knight", "K", "blue", "yellow", "Undead", "Very Rare", None, [18, 10, 18, 10, 12, 14], 10, 18,
   "1:grave_smite,shield 1:stunning_strike 1:rend 1:cause_fear 1:unholy_mend", ["undead_fortitude", "stalwart"],
   "blood_frenzy", saves=["STR", "CON"], res=["necrotic", "cold"], imm=["poison"], vul=["radiant"], cimm=UNDEAD_CIMM,
   art="armor", boss=True, legres=1,
   desc="A knight who swore to hold the crypt gate until relieved. Nobody came. He is still holding it.")

# ---------------------------------------------------------- III. Emberforge Halls
sp("chainling", "Chainling", "i", "red", "yellow", "Fiend", "Uncommon", (10, 18), [13, 13, 13, 8, 10, 10], 8, 14,
   "1:claw,goad 5:hellfire_chains 9:cause_fear 12:barbed_sting 15:reckless_attack", ["devils_sight", "blood_frenzy"],
   "magic_resistance", saves=["STR", "CON"], res=["cold"], imm=["fire", "poison"], cimm=["poisoned"],
   evo={"to": "chain_devil", "level": 16}, art="imp",
   desc="A little devil wrapped in rattling chains, escaped from some forgotten forge-prison.")
sp("chain_devil", "Chain Devil", "I", "red", "yellow", "Fiend", "Rare", None, [18, 15, 18, 10, 12, 14], 10, 16,
   "1:claw,hellfire_chains 16:rend 18:hold 20:frightful_presence", ["devils_sight", "blood_frenzy"], "magic_resistance",
   saves=["STR", "CON"], res=["cold", "slashing"], imm=["fire", "poison"], cimm=["poisoned"], art="devil", stage=2,
   desc="A towering devil of hooks and chain. It drags its victims into the dark, slowly.")

sp("scrapling", "Scrapling", "q", "white", "cyan", "Construct", "Common", (10, 18), [10, 10, 13, 6, 10, 4], 8, 14,
   "1:slam,pilfer 4:shield 8:stone_toss 12:twin_slam", ["salvager", "overclock"], "sticky_fingers",
   saves=["CON"], imm=["poison", "psychic"], cimm=CONSTRUCT_CIMM, evo={"to": "scrap_titan", "level": 16},
   field="scavenger", art="golem",
   desc="A rattling heap of forge scrap that collects more scrap. It is never, ever finished.")
sp("scrap_titan", "Scrap Titan", "Q", "white", "cyan", "Construct", "Rare", None, [20, 6, 20, 6, 10, 4], 12, 17,
   "1:slam,pilfer 16:boulder_crash 18:stunning_strike 20:devour", ["salvager", "overclock"], "sticky_fingers",
   saves=["CON", "STR"], res=["piercing"], imm=["poison", "psychic"], cimm=CONSTRUCT_CIMM, field="scavenger",
   art="golem", stage=2,
   desc="A walking junkyard the size of a house. Somewhere inside it, the first scrapling still steers.")

sp("glasswing", "Glasswing", "g", "cyan", "magenta", "Elemental", "Rare", (11, 20), [6, 18, 10, 12, 14, 12], 6, 15,
   "1:wing_buffet,crystal_lance 5:blur 9:faerie_fire 13:chromatic_orb 17:prismatic_spray", ["spell_mirror", "flyby"],
   "luminous", saves=["DEX"], res=["fire", "radiant"], vul=["thunder", "bludgeoning"], imm=["poison"],
   cimm=["poisoned"], art="bird",
   desc="A bird of blown forge-glass. Spells that strike it come back the way they came.")

sp("slag_ooze", "Slag Ooze", "o", "red", "yellow", "Ooze", "Uncommon", (11, 19), [15, 4, 18, 2, 8, 3], 12, 9,
   "1:acidic_touch,ember_spit 6:engulf 10:mitosis 14:fire_breath", ["heated_body", "amorphous"], "adaptive",
   saves=["CON"], res=["acid"], imm=["fire"], vul=["cold"], cimm=OOZE_CIMM, art="jelly",
   desc="A glowing puddle of molten slag that crawls toward heat. It cools into a crust when it sleeps.")

sp("cinderfeather", "Cinderfeather", "f", "red", "yellow", "Elemental", "Very Rare", (12, 22), [8, 17, 12, 10, 14, 15], 8, 15,
   "1:fire_bolt,wing_buffet 4:ignite 8:cure_wounds 12:fire_breath 16:fireball", ["heated_body", "swift"], "rebirth",
   saves=["DEX", "WIS"], imm=["fire"], vul=["cold"], evo={"to": "phoenix", "item": "eternal_flame"}, field="light",
   art="bird", hard=1,
   desc="A fledgling firebird wrapped in sparks. Legends say that, given the right flame, it will never die again.")
sp("phoenix", "Sunfire Phoenix", "F", "yellow", "red", "Celestial", "Legendary", None, [14, 20, 16, 14, 18, 20], 10, 17,
   "1:fire_bolt,fire_breath 1:cure_wounds 1:sun_breath 1:fireball 18:starfall", ["rebirth", "luminous"], "rebirth",
   saves=["DEX", "WIS", "CHA"], imm=["fire", "radiant"], cimm=["blinded", "frightened"], field="light", art="bird",
   stage=2, legres=1,
   desc="Rebirth in feathered flame. It has died a thousand times and remembers every one.")

sp("smeltmaw", "Smeltmaw, the Furnace Wyrm", "W", "red", "yellow", "Dragon", "Very Rare", None, [20, 10, 20, 10, 12, 14], 12, 18,
   "1:bite,fire_breath 1:claw 1:tail_sweep 1:frightful_presence 1:flame_fang", ["heated_body", "brute"], "menacing",
   saves=["DEX", "CON"], imm=["fire"], vul=["cold"], art="dragon", boss=True, legres=1,
   desc="A wyrm that crawled into the great furnace to sleep and has been smelting ever since.")

# ---------------------------------------------------------- IV. Feywild Rift
sp("wishpuff", "Wishpuff", "w", "white", "yellow", "Plant", "Common", (15, 23), [3, 16, 10, 8, 14, 12], 6, 13,
   "1:pollen_burst,dodge 5:faerie_fire 9:bless 12:purify", ["jinx", "lucky"], "flyby",
   saves=["DEX"], vul=["fire"], art="puff",
   desc="A drifting dandelion clock. Make a wish on one and it makes sure nothing goes right for your enemies.")

sp("sprite_swarm", "Sprite Swarm", "y", "cyan", "yellow", "Fey", "Uncommon", (15, 22), [4, 18, 10, 12, 12, 14], 8, 12,
   "1:vicious_mockery,quick_strike 5:faerie_fire 9:magic_missile 13:hypnotic_pattern", ["swarm", "fey_ancestry"],
   "blink", saves=["DEX", "CHA"], cimm=["charmed", "prone", "restrained"], art="fairy",
   desc="A hundred giggling sprites flying in formation. Hit one and the rest laugh at you.")

sp("changeling", "Changeling", "c", "magenta", "white", "Fey", "Rare", (16, 24), [10, 16, 14, 14, 12, 18], 8, 15,
   "1:mimic,eldritch_blast 1:vicious_mockery 5:charm 9:siphon_magic 13:blur 16:phase_strike", ["adaptive", "fey_ancestry"], "spell_mirror",
   saves=["DEX", "CHA"], art="fairy",
   desc="A Fey with a borrowed face. It copies whatever you do, a little better each time.")

sp("astral_owl", "Astral Owl", "O", "blue", "yellow", "Celestial", "Uncommon", (15, 23), [8, 15, 12, 14, 17, 12], 8, 14,
   "1:sacred_flame,guiding_bolt 5:dispel 9:purify 12:moonbeam 16:hold", ["all_seeing", "keen_senses"], "magic_resistance",
   saves=["WIS", "INT"], res=["radiant"], cimm=["blinded"], field="pathfinder", art="owl",
   desc="A star-feathered owl that sees through every glamour. Lost delvers follow its hoots home.")

sp("dream_eater", "Dream Eater", "e", "magenta", "cyan", "Aberration", "Uncommon", (15, 23), [10, 10, 14, 14, 14, 10], 8, 12,
   "1:leech,dream_eat 6:lullaby 9:psychic_needle 13:hypnotic_pattern", ["telepathic", "opportunist"], "consume_life",
   saves=["WIS"], res=["psychic"], evo={"to": "nightmare_tapir", "item": "dream_pearl"}, art="tapir",
   desc="A snuffling, trunked thing that eats dreams. It is gentle, unless you're asleep.")
sp("nightmare_tapir", "Nightmare Tapir", "E", "magenta", "cyan", "Aberration", "Rare", None, [16, 12, 18, 16, 16, 12], 10, 15,
   "1:leech,dream_eat 1:lullaby 16:nightmare 18:mind_blast", ["telepathic", "opportunist"], "consume_life",
   saves=["WIS", "INT"], res=["psychic"], cimm=["asleep", "frightened"], art="tapir", stage=2,
   desc="A dream eater grown fat on nightmares. It breathes out the ones it doesn't like.")

sp("gloomrose", "Gloomrose", "r", "magenta", "red", "Plant", "Rare", (16, 24), [8, 12, 14, 12, 16, 18], 8, 14,
   "1:vine_lash,charm 5:pollen_burst 9:rot_spores 13:entangle 17:verdant_cataclysm", ["thorny_body", "binding_aura"],
   "regeneration", saves=["CON", "CHA"], res=["poison", "psychic"], vul=["fire"], art="vine",
   desc="A black rose that sings. Monsters that hear it lie down among its thorns, and some never get up.")

sp("erlking", "The Erlking", "K", "green", "yellow", "Fey", "Very Rare", None, [18, 18, 19, 14, 18, 18], 10, 17,
   "1:gore,hunters_mark 1:pounce 1:rend 1:thorn_volley 1:phase_strike", ["blood_frenzy", "charge"], "keen_senses",
   saves=["DEX", "WIS", "CHA"], res=["poison"], cimm=["charmed", "frightened"], art="deer", boss=True, legres=1,
   desc="The antlered master of the Wild Hunt. He rides down binders for sport and keeps their vessels as trophies.")

# ---------------------------------------------------------- V. Abyssal Deep & Endless Below
sp("shoggling", "Shoggling", "o", "green", "magenta", "Ooze", "Rare", (20, 99), [16, 8, 20, 6, 10, 4], 12, 10,
   "1:acidic_touch,maddening_gibber 6:engulf 10:mitosis 14:devour", ["amorphous", "regeneration"], "adaptive",
   saves=["CON"], res=["acid", "psychic"], cimm=OOZE_CIMM, art="tentacle",
   desc="A bubbling mass of eyes and pseudopods that hums a tune nobody taught it.")

sp("grasping_dark", "Grasping Dark", "X", "blue", "white", "Aberration", "Uncommon", (20, 99), [16, 12, 14, 6, 12, 6], 10, 13,
   "1:constrict,umbral_strike 6:blindness 10:enervate 14:engulf", ["shadowmeld", "adhesive"], "chilling_aura",
   saves=["STR"], res=["necrotic", "cold"], vul=["radiant"], cimm=["prone", "blinded"], art="tentacle",
   desc="A knot of shadowy tentacles that reaches out of cracks in the floor.")

sp("soul_broker", "Soul Broker", "B", "magenta", "yellow", "Fiend", "Very Rare", (21, 99), [10, 14, 16, 18, 16, 20], 10, 16,
   "1:eldritch_blast,siphon_magic 1:charm 6:hold 10:soul_swap 14:finger_of_death", ["magic_resistance", "sticky_fingers"],
   "jinx", saves=["WIS", "CHA"], res=["cold", "fire"], imm=["poison"], cimm=["poisoned", "charmed"], art="devil", hard=1,
   desc="A smiling fiend in a velvet coat. It will trade anything for anything, and it always comes out ahead.")

sp("astral_wyrm", "Astral Wyrm", "n", "blue", "white", "Dragon", "Very Rare", (22, 99), [18, 14, 18, 16, 16, 18], 10, 18,
   "1:bite,crystal_lance 6:frightful_presence 10:starfall 14:haste", ["magic_resistance", "luminous"], "spell_mirror",
   saves=["DEX", "CON", "WIS"], res=["radiant", "cold", "force"], art="dragon", hard=1,
   desc="A dragon of night sky. Constellations wheel slowly across its hide.")

sp("fallen_seraph", "Fallen Seraph", "S", "white", "red", "Celestial", "Very Rare", (21, 99), [18, 16, 16, 14, 16, 18], 10, 17,
   "1:radiant_smite,umbral_strike 1:cause_fear 8:lay_on_hands 12:inflict_wounds 16:keening_wail",
   ["blood_frenzy", "magic_resistance"], "radiant_aura", saves=["WIS", "CHA"], res=["radiant", "necrotic"],
   cimm=["charmed", "frightened"], field="warden", art="angel", hard=1,
   desc="An angel that followed something into the Deep and never came back up. One wing is still white.")

sp("chronoveil", "Chronoveil, the Hour-Serpent", "H", "cyan", "yellow", "Dragon", "Legendary", (22, 99),
   [16, 20, 18, 20, 20, 18], 10, 18,
   "1:bite,temporal_shift 1:hold 1:crystal_lance 8:siphon_magic 12:power_word_stun 16:disintegrate",
   ["sovereign", "wellspring"], "jinx", saves=["DEX", "INT", "WIS", "CHA"], res=["force", "psychic"],
   cimm=["slowed", "paralyzed"], art="serpent", legres=2, hard=2,
   desc="A serpent of clockwork and starlight, forever eating its own tail. It remembers tomorrow.")

sp("solenne", "Solenne, the Last Dawn", "L", "yellow", "white", "Celestial", "Legendary", (26, 99),
   [18, 16, 20, 18, 22, 22], 12, 19,
   "1:sacred_flame,radiant_smite 1:lay_on_hands 1:dispel 1:sunburst 10:starfall 16:sun_breath",
   ["sovereign", "radiant_aura"], "rebirth", saves=["CON", "WIS", "CHA"], res=["necrotic"], imm=["radiant"],
   cimm=["blinded", "charmed", "frightened"], field="light", art="angel", legres=2, hard=2,
   desc="The last light at the bottom of the world. Only the deepest delvers have seen her, and none have bound her - yet.")

sp("zarvoth", "Zarvoth, Lord of Chains", "Z", "red", "yellow", "Fiend", "Very Rare", None, [22, 12, 24, 16, 16, 20], 12, 19,
   "1:hellfire_chains,rend 1:hold 1:frightful_presence 1:fire_breath 1:finger_of_death", ["magic_resistance", "blood_frenzy"],
   "devils_sight", saves=["STR", "CON", "WIS", "CHA"], res=["cold"], imm=["fire", "poison"],
   cimm=["poisoned", "frightened", "charmed"], art="devil", boss=True, legres=2,
   desc="The jailer of the Deep, wrapped in a thousand chains - one for every binder who tried to bind him.")

# ---------------------------------------------------------------- derived links
for _sid, _s in SPECIES.items():
    if _s["evo"]:
        SPECIES[_s["evo"]["to"]]["prevo"] = _sid

# Each guardian floor rolls one of two guardians whenever the floor is generated.
BOSSES = {5: ["broodmatron", "mold_monarch"], 10: ["hollow_abbot", "drowned_knight"], 15: ["forgefather", "smeltmaw"],
          20: ["thorn_queen", "erlking"], 25: ["maw_of_deep", "zarvoth"]}
STARTERS = ["emberkit", "mossling", "pebblet"]

BIOMES = [
    (1, 5, "The Mossy Cellars", "green"),
    (6, 10, "The Sunken Crypts", "blue"),
    (11, 15, "The Emberforge Halls", "red"),
    (16, 20, "The Feywild Rift", "magenta"),
    (21, 25, "The Abyssal Deep", "magenta"),
]


def biome_for(floor):
    for lo, hi, name, color in BIOMES:
        if lo <= floor <= hi:
            return name, color
    return "The Endless Below", "red"


def get(sid):
    return SPECIES[sid]
