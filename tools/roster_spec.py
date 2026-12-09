"""The new bestiary, written by hand: everything about each creature that isn't a number from its stat
block. tools/roster.py merges this with tools/data/creatures.json (scores, AC, hit dice, saves,
resistances, challenge rating, gear) and writes the result into deepbound/data/species.toml.

R(id, Monster Manual name, glyph, colour, gleaming colour, rarity, floors, portrait,
  learnset, [ability, ability], hidden ability, **extras)

floors: (lo, hi) where it roams wild, or None if it only comes from promotion (or is a guardian).
extras: name (if ours differs), field, wild, evo (to, level[, bond]) or (to, {"item": id}), arms,
        kit, names, titles, minions + boss=True for guardians, desc (in our own words).
"""

ROSTER = []


def R(sid, mm, glyph, color, gcolor, rarity, floors, art, learn, abilities, hidden, **kw):
    ROSTER.append(dict(id=sid, mm=mm, glyph=glyph, color=color, gcolor=gcolor, rarity=rarity, floors=floors,
                       art=art, learnset=learn, abilities=list(abilities), hidden=hidden, **kw))


# =========================================================== I. THE UPPER WARRENS (1-5)
R("rat", "Rat", "r", "yellow", "white", "Common", (1, 2), "rat",
  "1:bite 3:quick_strike 6:wriggle", ["pack_tactics", "keen_senses"], "sticky_fingers", evo=("giant_rat", 3),
  desc="An ordinary cellar rat. Where there is one, there are more; and some of them grow.")
R("bat", "Bat", "b", "white", "magenta", "Common", (1, 2), "bat",
  "1:bite 3:wing_buffet 6:quick_strike", ["echolocation", "flyby"], "skittish", evo=("giant_bat", 3),
  desc="A small bat that squeaks its way through the dark. It bites when cornered.")
R("spider", "Spider", "s", "white", "green", "Common", (1, 2), "spider",
  "1:bite 3:venom_fang 6:web", ["web_walker", "swift"], "opportunist", evo=("giant_wolf_spider", 4),
  desc="A hand-sized spider. Its bite stings, and it will not stay this small.")
R("scorpion", "Scorpion", "s", "yellow", "red", "Common", (1, 3), "bug",
  "1:venom_fang 4:quick_strike 7:claw", ["poison_skin", "sure_footed"], "opportunist",
  desc="A scorpion as long as your hand, tail raised. Mind where you put your fingers.")
R("lizard", "Lizard", "l", "green", "white", "Common", (1, 2), "lizard",
  "1:bite 4:quick_strike", ["sure_footed", "keen_senses"], "adaptive", evo=("giant_lizard", 3),
  desc="A cave lizard sunning itself on a warm pipe. It grows big on the Undervault's leavings.")
R("frog", "Frog", "f", "green", "yellow", "Common", (1, 2), "toad",
  "1:bite 3:tongue_lash", ["sure_footed", "adhesive"], "lucky", evo=("giant_frog", 3),
  desc="A pale cave frog with a long, sticky tongue.")
R("giant_crab", "Giant Crab", "c", "red", "cyan", "Common", (1, 4), "crab",
  "1:claw 4:harden 7:constrict", ["thick_hide", "sure_footed"], "stalwart",
  desc="A crab the size of a dog, from the underground lakes. Its shell turns blades.")
R("commoner", "Commoner", "p", "white", "yellow", "Common", (1, 3), "robed",
  "1:weapon_attack 4:dodge 7:goad", ["stalwart", "lucky"], "martyr", arms=["club"],
  evo=("guard", {"level": 3, "alt": ["bandit", "warrior_infantry"]}),
  desc="A miner, a scavenger, a lost pilgrim: an ordinary person in the wrong place. Give them time.")
R("giant_rat", "Giant Rat", "r", "white", "yellow", "Common", (1, 4), "rat",
  "1:bite,quick_strike 4:dodge 7:venom_fang 11:rend", ["pack_tactics", "keen_senses"], "sticky_fingers",
  field="keen_nose", wild=["pilfer"],
  evo=("wererat", {"item": "moonstone"}),
  desc="A rat the size of a dog, and never the only one. It goes for the ankles.")
R("swarm_of_rats", "Swarm of Rats", "r", "yellow", "white", "Common", (2, 5), "rat",
  "1:bite,wriggle 6:rend 10:venom_fang", ["swarm", "pack_tactics"], "blood_frenzy",
  desc="A squealing carpet of rats that pours over anything that falls.")
R("giant_bat", "Giant Bat", "b", "magenta", "cyan", "Common", (2, 5), "bat",
  "1:bite,wing_buffet 5:dodge 9:quick_strike 13:rend", ["echolocation", "flyby"], "keen_senses",
  field="pathfinder", desc="It hunts by shrieks you can feel in your teeth, and never flies into a wall.")
R("swarm_of_bats", "Swarm of Bats", "b", "blue", "cyan", "Common", (2, 5), "bat",
  "1:bite,wing_buffet 6:blood_drain 10:howl", ["swarm", "echolocation"], "flyby",
  desc="A whirling cloud of leathery wings that blinds and bites.")
R("giant_centipede", "Giant Centipede", "c", "yellow", "red", "Common", (2, 4), "bug",
  "1:bite,venom_fang 5:wriggle 9:barbed_sting 13:rend", ["poison_skin", "sure_footed"], "web_walker",
  desc="A hundred legs and one bad temper. Its bite numbs, then burns.")
R("giant_fire_beetle", "Giant Fire Beetle", "B", "red", "yellow", "Common", (1, 3), "beetle",
  "1:bite 4:harden 7:ember_spit 11:ignite", ["luminous", "thick_hide"], "heated_body",
  field="light", desc="Two glands on its back glow like coals. Miners keep them as lanterns.")
R("giant_wolf_spider", "Giant Wolf Spider", "s", "white", "yellow", "Common", (2, 5), "spider",
  "1:bite,venom_fang 5:pounce 9:web 13:rend", ["web_walker", "swift"], "opportunist",
  desc="It spins no web. It runs you down instead.")
R("giant_lizard", "Giant Lizard", "l", "green", "yellow", "Common", (2, 5), "lizard",
  "1:bite 4:harden 8:tail_sweep 12:rend", ["sure_footed", "thick_hide"], "regeneration",
  desc="Slow to anger and slower to let go. Duergar ride them up the cave walls.")
R("giant_weasel", "Giant Weasel", "w", "white", "magenta", "Common", (1, 4), "ferret",
  "1:bite,quick_strike 5:dodge 9:pilfer 13:rend", ["keen_senses", "nimble_escape"], "sticky_fingers",
  field="treasure_sense", desc="All teeth and curiosity. It steals anything that shines, and bolts with it.")
R("venomous_snake", "Venomous Snake", "s", "green", "yellow", "Common", (1, 4), "serpent",
  "1:bite,venom_fang 6:dodge 10:barbed_sting", ["poison_skin", "keen_senses"], "swift",
  desc="Small, quick and patient. One bite is usually enough.")
R("giant_frog", "Giant Frog", "f", "green", "cyan", "Common", (2, 5), "toad",
  "1:bite,tongue_lash 5:engulf 9:dodge", ["sure_footed", "adhesive"], "swallow",
  field="herbalist", desc="It swallows rats whole, and sometimes tries the same with goblins.")
R("stirge", "Stirge", "x", "red", "yellow", "Common", (1, 4), "moth",
  "1:blood_drain,quick_strike 6:dodge 10:vampiric_bite", ["flyby", "vampiric"], "blood_frenzy",
  desc="A bat-winged mosquito the size of a cat. It drinks until it bursts.")
R("swarm_of_insects", "Swarm of Insects", "i", "yellow", "green", "Common", (3, 6), "bug",
  "1:wriggle,venom_fang 6:fetid_cloud 10:barbed_sting", ["swarm", "poison_skin"], "blinding_dust",
  desc="A humming, stinging cloud that gets into armour and eyes.")
R("kobold_warrior", "Kobold Warrior", "k", "yellow", "red", "Common", (1, 5), "kobold",
  "1:weapon_attack 3:dodge 6:goad 9:pilfer 12:extra_attack", ["pack_tactics", "nimble_escape"], "lucky",
  field="trapsense", names="kobold", arms=["dagger"],
  desc="Small, scaly and devoted to dragons. Alone it's nothing; in a pack it sets traps and stabs ankles.")
R("winged_kobold", "Winged Kobold", "k", "cyan", "yellow", "Uncommon", (2, 5), "kobold",
  "1:weapon_attack 3:acid_spit 7:dodge 10:wing_buffet 14:extra_attack", ["pack_tactics", "flyby"], "lucky",
  names="kobold", arms=["shortsword"],
  desc="A kobold born with wings, which its kin take as a sign. It spits like its draconic idols.")
R("goblin_minion", "Goblin Minion", "g", "green", "white", "Common", (1, 4), "goblin",
  "1:weapon_attack 4:dodge 7:pilfer 11:blade_flurry", ["nimble_escape", "sticky_fingers"], "lucky",
  names="goblin", arms=["dagger"], field="forager", evo=("goblin_warrior", 5),
  desc="The smallest goblin in the warren, armed with whatever it stole last.")
R("goblin_warrior", "Goblin Warrior", "g", "green", "yellow", "Common", (2, 5), "goblin",
  "1:weapon_attack 4:dodge 7:pilfer 10:extra_attack 14:blade_flurry", ["nimble_escape", "sticky_fingers"],
  "opportunist", names="goblin", arms=["scimitar", "leather", "shield"], evo=("goblin_boss", 10),
  desc="Sneaky, spiteful and quicker than it looks. It fights dirty and runs away clean.")
R("grimlock", "Grimlock", "G", "white", "cyan", "Common", (3, 6), "brute",
  "1:weapon_attack 4:bone_shard 7:reckless_attack 11:extra_attack", ["echolocation", "keen_senses"],
  "sure_footed", kit="armed", arms=["club"],
  desc="Eyeless cave folk who hunt by sound and smell, and swing bone cudgels in the dark.")
R("troglodyte", "Troglodyte", "T", "green", "white", "Common", (2, 5), "lizard",
  "1:claw,bite 5:harden 9:rend 13:reckless_attack", ["stench", "thick_hide"], "brute",
  desc="A lizard-man whose musk makes eyes water at twenty paces.")
R("flumph", "Flumph", "F", "cyan", "magenta", "Uncommon", (1, 5), "jelly",
  "1:acidic_touch,stench_spray 5:dodge 8:psychic_needle 12:cure_wounds", ["telepathic", "flyby"], "luminous",
  field="warden", desc="A gentle, glowing jellyfish of the deep that reads minds and means well.")
R("skeleton", "Skeleton", "z", "white", "cyan", "Common", (2, 5), "skeleton",
  "1:weapon_attack 4:bone_shard 7:shield 10:extra_attack 14:grave_smite", ["reassemble", "stalwart"], "savage",
  arms=["shortsword"], evo=("flaming_skeleton", {"item": "ember_core"}),
  desc="Old bones bound to old orders. It doesn't tire, doesn't fear, and doesn't stop.")
R("zombie", "Zombie", "Z", "green", "white", "Common", (2, 5), "zombie",
  "1:slam 4:constrict 8:bite 12:twin_slam", ["undead_fortitude", "sure_footed"], "rampage",
  desc="It shambles, it moans, and it gets back up again.")
R("crawling_claw", "Crawling Claw", "c", "white", "magenta", "Common", (1, 4), "bug",
  "1:claw,wriggle 5:constrict 9:quick_strike", ["sure_footed", "reassemble"], "jinx",
  desc="A severed hand that scuttles about on its fingertips, still looking for its owner's enemies.")
R("shadow", "Shadow", "S", "blue", "magenta", "Uncommon", (3, 6), "ghost",
  "1:enervate,chill_touch 5:dodge 9:blur 13:umbral_strike", ["shadowmeld", "amorphous"], "consume_life",
  desc="A darkness with a hunger. Its touch saps the strength from your limbs.")
R("shrieker_fungus", "Shrieker Fungus", "m", "magenta", "yellow", "Common", (1, 4), "fungus",
  "1:thunderclap,spore_puff 6:howl 10:mandrake_shriek", ["false_appearance", "sure_footed"], "echolocation",
  evo=("violet_fungus", {"item": "heartwood_seed"}),
  desc="A man-high mushroom that screams when anything comes near. Other things come to see why.")
R("violet_fungus", "Violet Fungus", "m", "magenta", "green", "Common", (2, 5), "fungus",
  "1:rotting_touch,vine_lash 5:entangle 9:rot_spores 13:twin_slam", ["false_appearance", "verdant_mend"],
  "thorny_body", evo=("violet_fungus_necrohulk", 14), desc="It waits among ordinary mushrooms, then lashes out with rotting tendrils.")
R("gas_spore", "Gas Spore Fungus", "o", "white", "yellow", "Uncommon", (3, 6), "puff",
  "1:vile_slime,spore_puff 6:fetid_cloud 10:volatile_burst", ["death_burst", "false_appearance"], "flyby",
  name="Gas Spore", desc="A floating bladder of spores that looks like something far worse. Don't pop it.")
R("myconid_sprout", "Myconid Sprout", "m", "green", "yellow", "Common", (1, 4), "mushroom",
  "1:slam,spore_puff 4:dodge 8:cure_wounds", ["verdant_mend", "telepathic"], "lucky",
  field="herbalist", evo=("myconid_adult", 5),
  desc="A young mushroom-person. It speaks in spores and dreams of the great circle.")
R("myconid_adult", "Myconid Adult", "M", "green", "magenta", "Common", (3, 6), "mushroom",
  "1:slam,spore_puff 5:pacifying_spores 9:cure_wounds 13:rot_spores", ["verdant_mend", "telepathic"], "martyr",
  field="herbalist", evo=("myconid_sovereign", 12),
  desc="Peaceful, patient and slow. Its spores calm a fight, or end one.")
R("gray_ooze", "Gray Ooze", "j", "white", "cyan", "Common", (3, 6), "blob",
  "1:acidic_touch,corrode 5:acid_spit 9:engulf", ["amorphous", "metal_eater"], "acidic_body",
  desc="A puddle of wet stone that eats through iron. Watch where you step.")
R("darkmantle", "Darkmantle", "d", "magenta", "cyan", "Common", (3, 6), "tentacle",
  "1:slam,soot_cloud 5:constrict 9:umbral_strike", ["false_appearance", "echolocation"], "shadowmeld",
  desc="It hangs like a stalactite, then drops, wraps your head and snuffs out the light.")
R("piercer", "Piercer", "p", "white", "yellow", "Common", (3, 6), "rock",
  "1:bite,pounce 6:harden 10:gore", ["false_appearance", "thick_hide"], "charge",
  desc="A stalactite with teeth. It falls on whoever stands beneath it.")
R("rust_monster", "Rust Monster", "R", "red", "yellow", "Uncommon", (3, 6), "beetle",
  "1:bite,corrode 5:dodge 9:acid_spit 13:rend", ["metal_eater", "keen_senses"], "adaptive",
  field="treasure_sense", desc="Every adventurer's nightmare: it smells iron, and it's hungry.")
R("animated_broom", "Animated Broom", "/", "yellow", "white", "Uncommon", (2, 4), "doll",
  "1:slam,quick_strike 5:wing_buffet 9:dodge", ["flyby", "swift"], "jinx",
  field="scavenger", desc="A wizard's chore-broom that kept sweeping long after the wizard was gone.")
R("animated_flying_sword", "Animated Flying Sword", "/", "cyan", "yellow", "Uncommon", (2, 5), "sword",
  "1:slash,quick_strike 4:dodge 7:blade_flurry 11:rend 15:valiant_strike", ["savage", "flyby"], "spell_mirror",
  name="Flying Sword", evo=("animated_armor", 9),
  desc="A haunted blade that fights by itself. Whatever possessed it still wants to win.")
R("homunculus", "Homunculus", "h", "green", "cyan", "Rare", (1, 4), "imp",
  "1:quick_strike,lullaby 4:dodge 7:venom_fang 10:shield 14:sleep", ["telepathic", "flyby"], "salvager",
  field="herbalist", desc="A tiny winged servant grown in an alchemist's flask. Fiercely loyal to its maker.")
R("pseudodragon", "Pseudodragon", "d", "red", "yellow", "Rare", (2, 5), "dragon",
  "1:bite,barbed_sting 4:lullaby 7:dodge 10:blur 14:valiant_strike", ["magic_resistance", "flyby"],
  "binding_aura", field="gleam_sense",
  desc="A cat-sized dragon with a sleepy sting, prized by wizards as a familiar.")
R("lemure", "Lemure", "L", "red", "magenta", "Common", (2, 5), "blob",
  "1:vile_slime,slam 6:harden 10:fetid_cloud", ["reassemble", "stalwart"], "regeneration",
  evo=("spined_devil", 8), desc="The lowest wretch of Hell: a melting lump of a damned soul. It can be promoted.")
R("manes", "Manes", "n", "red", "yellow", "Common", (2, 5), "imp",
  "1:claw,bite 5:rend 9:fetid_cloud", ["savage", "death_burst"], "stench", evo=("dretch", 6),
  desc="A wretched little demon, all claws and spite. When it dies it bursts into reeking vapour.")
R("dretch", "Dretch", "n", "green", "yellow", "Common", (3, 6), "imp",
  "1:claw,fetid_cloud 5:bite 9:rend", ["stench", "blood_frenzy"], "regeneration",
  desc="A pot-bellied demon that stinks of rot. It hates everything, itself included.")
R("bandit", "Bandit", "p", "yellow", "white", "Common", (1, 5), "soldier",
  "1:weapon_attack,pilfer 4:dodge 8:extra_attack 12:goad 16:blade_flurry", ["sticky_fingers", "nimble_escape"],
  "lucky", field="lockpick", arms=["scimitar", "leather"], evo=("bandit_captain", 8),
  desc="A cutpurse gone underground, where nobody asks questions.")
R("cultist", "Cultist", "p", "magenta", "red", "Common", (1, 5), "robed",
  "1:weapon_attack 4:bane 12:cause_fear", ["stalwart", "opportunist"],
  "martyr", arms=["sickle", "leather"], evo=("cultist_fanatic", 8),
  schools=['cult_grave', 'cult_venom', 'cult_flame', 'cult_madness', 'cult_hex'],
  desc="A hooded devotee of something that should stay asleep. Fanatical, and expendable.")
R("warrior_infantry", "Warrior Infantry", "p", "white", "yellow", "Common", (1, 5), "soldier",
  "1:weapon_attack 3:shield_bash 6:goad 10:extra_attack 14:second_wind", ["pack_tactics", "stalwart"], "charge",
  arms=["spear", "chain_shirt"], evo=("warrior_veteran", 10),
  desc="A sellsword in a chain shirt. Steady in a line, and better with friends.")
R("guard", "Guard", "p", "cyan", "yellow", "Common", (2, 5), "soldier",
  "1:weapon_attack 3:shield_bash 6:shield 10:extra_attack 14:second_wind", ["stalwart", "keen_senses"], "martyr",
  arms=["spear", "chain_shirt", "shield"], evo=("guard_captain", 11),
  desc="A watchman with a spear and shield, posted down here by someone who wanted the dark kept out.")
R("priest_acolyte", "Priest Acolyte", "p", "yellow", "white", "Common", (2, 5), "priest",
  "1:weapon_attack 3:cure_wounds 9:shield_of_faith",
  ["radiant_aura", "stalwart"], "wellspring", field="healer", arms=["mace", "chain_shirt"],
  evo=("priest", 8), schools=['life', 'light', 'war', 'grave_domain', 'tempest'],
  desc="A young cleric on a first pilgrimage into the dark. Its prayers mend and burn.")
R("scout", "Scout", "p", "green", "yellow", "Common", (3, 5), "archer",
  "1:weapon_attack 3:hunters_mark 6:dodge 9:extra_attack 13:thorn_volley", ["keen_senses", "swift"],
  "opportunist", field="pathfinder", arms=["longbow", "leather"], evo=("scout_captain", 10),
  desc="A tracker who maps the tunnels and shoots from the shadows.")
R("tough", "Tough", "p", "red", "yellow", "Common", (3, 6), "brute",
  "1:weapon_attack 4:reckless_attack 7:goad 10:extra_attack 14:rage", ["pack_tactics", "brute"], "rampage",
  arms=["mace", "leather"], evo=("tough_boss", 10),
  desc="A thug with a mace and a short temper, hired for muscle rather than brains.")
R("mastiff", "Mastiff", "d", "yellow", "white", "Common", (1, 4), "dog",
  "1:bite,pounce 5:howl 9:unyielding_stand 13:rend", ["keen_senses", "pack_tactics"], "martyr", field="warden",
  desc="A heavy war dog. It will stand between you and anything.")
R("wolf", "Wolf", "d", "white", "cyan", "Common", (2, 5), "dog",
  "1:bite,pounce 5:howl 9:rend 13:cause_fear", ["pack_tactics", "keen_senses"], "swift", field="keen_nose",
  evo=("dire_wolf", 9), desc="A lean grey hunter that wandered in after the goblins and stayed for the rats.")

# =========================================================== II. THE SUNKEN CRYPTS (6-10)
R("ghoul", "Ghoul", "z", "green", "yellow", "Common", (6, 10), "zombie",
  "1:bite,paralyzing_claw 5:claw 9:rend 13:vampiric_bite", ["blood_frenzy", "undead_fortitude"], "stench",
  evo=("ghast", 10), desc="A corpse-eater whose claws freeze the living stiff.")
R("lacedon_ghoul", "Lacedon Ghoul", "z", "cyan", "white", "Common", (6, 10), "zombie",
  "1:bite,paralyzing_claw 5:rime_bite 9:ray_of_frost 13:rend", ["blood_frenzy", "sure_footed"], "stench",
  name="Lacedon", desc="A drowned ghoul that hunts the flooded crypts, cold to the bone.")
R("ghast", "Ghast", "Z", "magenta", "yellow", "Uncommon", (8, 10), "zombie",
  "1:bite,paralyzing_claw 5:rend 9:vampiric_bite 13:cause_fear 17:twin_slam", ["stench", "blood_frenzy"],
  "undead_fortitude", evo=("ghast_gravecaller", 15, 2),
  desc="A ghoul lord, cunning and foul. Its stench alone turns stomachs.")
R("specter", "Specter", "W", "blue", "white", "Common", (6, 10), "ghost",
  "1:life_drain,chill_touch 5:blur 9:vampiric_touch 13:keening_wail", ["incorporeal", "shadowmeld"],
  "consume_life", desc="A spirit with nothing left but hatred of the living.")
R("poltergeist", "Poltergeist", "W", "magenta", "cyan", "Uncommon", (8, 10), "ghost",
  "1:telekinetic_thrust,stone_toss 5:blur 9:twin_slam 13:keening_wail", ["incorporeal", "blink"], "jinx",
  field="lockpick", desc="An invisible, furious spirit that throws the furniture.")
R("will_o_wisp", "Will-o'-Wisp", "w", "yellow", "cyan", "Rare", (7, 10), "wisp",
  "1:shocking_grasp 5:dodge 9:storm_lash 13:vampiric_touch", ["incorporeal", "luminous"], "consume_life",
  field="light", desc="A pale light that leads the lost to their deaths and feeds on their last breath.")
R("wight", "Wight", "W", "white", "red", "Rare", (8, 10), "lich",
  "1:weapon_attack,life_drain 5:extra_attack 9:grave_smite 13:cause_fear", ["menacing", "consume_life"],
  "vampiric", names="dark", arms=["longsword", "studded_leather"],
  desc="A dead warrior that kept its will and its sword. It commands the lesser dead.")
R("minotaur_skeleton", "Minotaur Skeleton", "Z", "white", "yellow", "Common", (7, 10), "horned",
  "1:gore,slam 5:pounce 9:reckless_attack 13:rend", ["charge", "reassemble"], "brute",
  desc="The bones of a bull-headed brute, still charging down corridors it died in.")
R("ogre_zombie", "Ogre Zombie", "Z", "green", "yellow", "Common", (7, 10), "brute",
  "1:slam 5:twin_slam 9:constrict 13:earth_tremor", ["undead_fortitude", "brute"], "stench",
  desc="A dead ogre. Slower than a live one, and much harder to put down.")
R("warhorse_skeleton", "Warhorse Skeleton", "u", "white", "cyan", "Common", (6, 9), "deer",
  "1:slam,pounce 5:reckless_attack 9:earth_tremor", ["charge", "reassemble"], "swift",
  desc="A knight's charger that kept galloping after its rider fell.")
R("swarm_of_crawling_claws", "Swarm of Crawling Claws", "c", "white", "red", "Uncommon", (9, 10), "bug",
  "1:claw,constrict 5:rend 9:enervate", ["swarm", "reassemble"], "blood_frenzy",
  desc="Dozens of severed hands crawling as one, grasping at anything warm.")
R("mummy", "Mummy", "M", "yellow", "white", "Rare", (9, 10), "mummy",
  "1:rotting_touch,slam 5:cause_fear 9:rot_spores 13:twin_slam", ["undead_fortitude", "menacing"], "stalwart",
  evo=("mummy_lord", 17), desc="A wrapped and preserved priest of a forgotten tomb. One glare freezes the heart.")
R("flaming_skeleton", "Flaming Skeleton", "z", "red", "yellow", "Uncommon", (9, 10), "skeleton",
  "1:ember_spit,slam 5:fire_bolt 9:scorching_ray 13:fireball", ["death_burst", "heated_body"], "luminous",
  field="light", desc="Bones wreathed in fire that never consumes them. It explodes when it falls.")
R("gelatinous_cube", "Gelatinous Cube", "C", "cyan", "yellow", "Uncommon", (8, 10), "cube",
  "1:acidic_touch,engulf 6:acid_spit 10:hibernate", ["false_appearance", "acidic_body"], "swallow",
  field="scavenger", desc="A nearly invisible block of jelly that sweeps the halls clean of everything, "
                          "adventurers included.")
R("ochre_jelly", "Ochre Jelly", "j", "yellow", "red", "Common", (8, 10), "blob",
  "1:acidic_touch,corrode 5:mitosis 9:acid_spit 13:engulf", ["amorphous", "acidic_body"], "regeneration",
  desc="A yellow ooze that splits in two when you cut it.")
R("black_pudding", "Black Pudding", "j", "magenta", "red", "Rare", (9, 10), "blob",
  "1:acidic_touch,corrode 5:mitosis 9:engulf 13:acid_spit", ["amorphous", "metal_eater"], "regeneration",
  desc="A heap of black slime that dissolves wood, metal and flesh alike.")
R("mimic", "Mimic", "&", "yellow", "red", "Rare", (8, 10), "chest",
  "1:bite,constrict 5:pilfer 9:acid_spit 13:mimic", ["adhesive", "false_appearance"], "shapechanger",
  desc="That chest has teeth. It also has a tongue, and it's sticky.")
R("gibbering_mouther", "Gibbering Mouther", "G", "magenta", "green", "Rare", (7, 10), "blob",
  "1:bite,maddening_gibber 5:blindness 9:devour 13:engulf", ["gibbering", "adhesive"], "regeneration",
  desc="A mass of mouths and eyes that never stops babbling. Listening too long is dangerous.")
R("grick", "Grick", "g", "white", "green", "Common", (8, 10), "worm",
  "1:bite,constrict 5:dodge 9:rend 13:gore", ["shadowmeld", "sure_footed"], "chameleon_skin",
  evo=("grick_ancient", 14), desc="A worm with a beak and four tentacles that lies in wait on cave ledges.")
R("nothic", "Nothic", "N", "cyan", "magenta", "Uncommon", (7, 10), "eye",
  "1:claw,rotting_gaze 5:psychic_needle 9:blindness 13:dream_eat", ["all_seeing", "telepathic"], "true_sight",
  field="cartographer", desc="A one-eyed wretch that was once a wizard. It sees your secrets and wants them.")
R("swarm_of_stirges", "Swarm of Stirges", "x", "red", "magenta", "Common", (7, 10), "moth",
  "1:blood_drain,quick_strike 5:vampiric_bite 9:rend", ["swarm", "vampiric"], "flyby",
  desc="A cloud of blood-drinking stirges. They drain a mule dry in a minute.")
R("hobgoblin_warrior", "Hobgoblin Warrior", "h", "red", "yellow", "Common", (5, 9), "soldier",
  "1:weapon_attack 3:goad 6:shield_bash 9:extra_attack 13:bless", ["martial_advantage", "stalwart"], "martyr",
  names="hobgoblin", arms=["longsword", "half_plate", "shield"], evo=("hobgoblin_captain", 12),
  desc="A disciplined goblinoid soldier in good armour. Where there's one, there's a squad.")
R("hobgoblin_captain", "Hobgoblin Captain", "H", "red", "yellow", "Uncommon", (8, 10), "soldier",
  "1:weapon_attack,bless 5:extra_attack 9:inspiring_tune 13:goad", ["stalwart", "opportunist"], "martial_advantage",
  names="hobgoblin", arms=["greatsword", "half_plate"],
  evo=("hobgoblin_warlord", 16), desc="It leads from the front and expects its soldiers to keep up.")
R("bugbear_warrior", "Bugbear Warrior", "B", "yellow", "red", "Common", (7, 10), "brute",
  "1:weapon_attack,constrict 4:pounce 8:extra_attack 12:reckless_attack", ["false_appearance", "brute"],
  "charge", names="bugbear", arms=["light_hammer", "hide"], evo=("bugbear_stalker", 10),
  desc="Big, hairy and silent. It grabs people from the dark and drags them off.")
R("bugbear_stalker", "Bugbear Stalker", "B", "magenta", "yellow", "Uncommon", (9, 10), "brute",
  "1:weapon_attack,constrict 5:extra_attack 9:stunning_strike 13:rend", ["false_appearance", "brute"],
  "shadowmeld", names="bugbear", arms=["morningstar", "chain_shirt"],
  desc="A bugbear that hunts for sport. You won't hear it coming.")
R("goblin_boss", "Goblin Boss", "g", "yellow", "magenta", "Uncommon", (7, 9), "goblin",
  "1:weapon_attack 4:dodge 7:extra_attack 11:goad 15:blade_flurry", ["nimble_escape", "pack_tactics"],
  "sticky_fingers", names="goblin", arms=["scimitar", "chain_shirt", "shield"],
  desc="The biggest, meanest goblin around, and it never lets the others forget it.")
R("goblin_hexer", "Goblin Hexer", "g", "magenta", "cyan", "Rare", (8, 10), "goblin",
  "1:psychic_needle,faerie_fire 5:blindness 9:hunters_mark 13:hypnotic_pattern", ["jinx", "nimble_escape"],
  "spellsurge", names="goblin",
  desc="A goblin with a stick full of curses and a cackle to match.")
R("gnoll_warrior", "Gnoll Warrior", "n", "yellow", "red", "Common", (6, 10), "gnoll",
  "1:bite,weapon_attack 5:howl 9:extra_attack 13:reckless_attack", ["rampage", "blood_frenzy"], "pack_tactics",
  names="gnoll", arms=["spear"], evo=("gnoll_pack_lord", 9),
  desc="A hyena-headed raider touched by a demon lord. It laughs while it kills.")
R("gnoll_pack_lord", "Gnoll Pack Lord", "n", "red", "yellow", "Uncommon", (8, 10), "gnoll",
  "1:bite,weapon_attack 5:howl 9:extra_attack 13:rage", ["rampage", "pack_tactics"], "blood_frenzy",
  names="gnoll", arms=["whip"],
  evo=("gnoll_fang", 14), desc="The leader of a gnoll pack, driving its kin into a killing frenzy.")
R("hyena", "Hyena", "d", "yellow", "white", "Common", (6, 8), "dog",
  "1:bite,quick_strike 5:howl 9:rend", ["pack_tactics", "keen_senses"], "blood_frenzy", field="keen_nose",
  desc="A cackling scavenger that follows gnoll packs for the leftovers.")
R("giant_hyena", "Giant Hyena", "D", "yellow", "red", "Common", (7, 10), "dog",
  "1:bite,pounce 5:howl 9:rend 13:devour", ["rampage", "pack_tactics"], "blood_frenzy",
  desc="A hyena the size of a pony, and just as hungry as the small ones.")
R("worg", "Worg", "D", "magenta", "white", "Common", (6, 10), "dog",
  "1:bite,pounce 5:howl 9:rend 13:cause_fear", ["keen_senses", "pack_tactics"], "menacing",
  desc="A clever, evil wolf from the Feywild that goblins ride to war.")
R("ogre", "Ogre", "O", "green", "yellow", "Uncommon", (8, 10), "troll",
  "1:weapon_attack,stone_toss 5:reckless_attack 9:extra_attack 13:earth_tremor", ["brute", "stalwart"],
  "rampage", names="giant", arms=["greatclub"],
  desc="A huge, dim and always hungry brute. It hits like a falling wall.")
R("ogrillon_ogre", "Ogrillon Ogre", "O", "white", "yellow", "Common", (7, 9), "troll",
  "1:weapon_attack 5:reckless_attack 9:extra_attack 13:rage", ["brute", "stalwart"], "charge",
  name="Ogrillon", names="giant", arms=["battleaxe"],
  desc="Half ogre, half something smaller. Smarter than its father, which isn't saying much.")
R("giant_spider", "Giant Spider", "S", "white", "magenta", "Common", (7, 10), "spider",
  "1:bite,web 5:venom_fang 9:rend 13:barbed_sting", ["web_walker", "keen_senses"], "opportunist",
  field="trapsense", desc="A spider as big as a horse, sitting at the heart of a web that fills the hall.")
R("giant_toad", "Giant Toad", "F", "green", "yellow", "Common", (7, 9), "toad",
  "1:bite,tongue_lash 5:engulf 9:poison_spray 13:devour", ["adhesive", "sure_footed"], "swallow",
  desc="It swallows whole anything smaller than itself, which is most things.")
R("giant_constrictor_snake", "Giant Constrictor Snake", "S", "green", "yellow", "Uncommon", (8, 10), "serpent",
  "1:bite,constrict 5:tail_sweep 9:devour 13:rend", ["brute", "sure_footed"], "thick_hide",
  name="Giant Constrictor", desc="Thirty feet of muscle that squeezes until nothing moves.")
R("swarm_of_venomous_snakes", "Swarm of Venomous Snakes", "s", "green", "red", "Common", (8, 10), "serpent",
  "1:bite,venom_fang 5:barbed_sting 9:poison_spray", ["swarm", "poison_skin"], "blood_frenzy",
  name="Snake Swarm", desc="A writhing nest of vipers. Every step is a bite.")
R("crocodile", "Crocodile", "C", "green", "white", "Common", (6, 9), "lizard",
  "1:bite,constrict 5:tail_sweep 9:devour", ["thick_hide", "sure_footed"], "false_appearance",
  desc="It lies in the flooded crypts like a log, until it doesn't.")
R("death_dog", "Death Dog", "D", "red", "yellow", "Common", (7, 10), "dog",
  "1:bite,venom_fang 5:rend 9:howl 13:devour", ["all_seeing", "blood_frenzy"], "rampage",
  desc="A two-headed hound whose bite carries a wasting sickness.")
R("animated_armor", "Animated Armor", "A", "cyan", "yellow", "Uncommon", (7, 10), "armor",
  "1:slam,twin_slam 5:harden 9:unyielding_stand 13:stunning_strike", ["thick_hide", "stalwart"], "reassemble",
  evo=("helmed_horror", 16), desc="An empty suit of plate that still stands its post, and still swings.")
R("rug_of_smothering", "Animated Rug of Smothering", "R", "magenta", "yellow", "Uncommon", (7, 10), "jelly",
  "1:constrict,slam 5:engulf 9:soot_cloud", ["false_appearance", "adhesive"], "charge",
  name="Rug of Smothering", desc="A fine carpet that rolls up whoever walks on it, and squeezes.")
R("imp", "Imp", "i", "red", "yellow", "Rare", (7, 10), "imp",
  "1:barbed_sting,fire_bolt 5:blur 9:charm 13:scorching_ray", ["magic_resistance", "devils_sight"], "flyby",
  names="fiend", desc="A tiny devil that serves as a familiar, a spy and a tempter. Its sting burns.")
R("quasit", "Quasit", "i", "green", "magenta", "Rare", (7, 10), "imp",
  "1:claw,cause_fear 5:blur 9:venom_fang 13:hypnotic_pattern", ["magic_resistance", "nimble_escape"], "jinx",
  names="fiend", desc="A cowardly little demon that turns invisible, scratches, and runs.")
R("spined_devil", "Spined Devil", "i", "red", "magenta", "Uncommon", (8, 10), "devil",
  "1:quick_strike,thorn_volley 5:barbed_sting 9:fire_bolt 13:hellfire_chains", ["magic_resistance", "flyby"],
  "devils_sight", names="fiend",
  evo=("bearded_devil", 12), desc="A small winged devil that flings burning spines from its tail. A lemure that earned a promotion.")
R("myconid_spore_servant", "Myconid Spore Servant", "M", "white", "green", "Common", (7, 10), "mushroom",
  "1:slam,spore_puff 5:twin_slam 9:constrict", ["stalwart", "sure_footed"], "martyr",
  name="Spore Servant", desc="A corpse animated by myconid spores. It serves without a word.")
R("myconid_sovereign", "Myconid Sovereign", "M", "yellow", "magenta", "Uncommon", (8, 10), "mushroom",
  "1:slam,pacifying_spores 5:cure_wounds 9:rot_spores 13:euphoria_breath 17:verdant_cataclysm",
  ["telepathic", "verdant_mend"], "martyr", field="herbalist",
  desc="The great mushroom at the heart of a myconid circle, wise and very old.")
R("green_hag", "Green Hag", "H", "green", "magenta", "Rare", (9, 10), "hag",
  "1:claw,poison_spray 5:charm 9:voodoo_link 13:nightmare", ["shadowmeld", "magic_resistance"], "jinx",
  names="hag", kit="full", evo=("night_hag", {"item": "dream_pearl"}),
  desc="A wicked crone of the swamps who mimics voices to lure the lost.")
R("wererat", "Wererat", "r", "magenta", "yellow", "Rare", (7, 10), "rat",
  "1:bite,weapon_attack 5:venom_fang 9:pilfer 13:rend", ["pack_tactics", "shapechanger"], "sticky_fingers",
  arms=["hand_crossbow"], kit="full",
  desc="A thief who is sometimes a rat, and sometimes something in between.")
R("cultist_fanatic", "Cultist Fanatic", "p", "magenta", "red", "Uncommon", (7, 10), "robed",
  "1:weapon_attack 4:hold 12:cause_fear",
  ["stalwart", "consume_life"], "martyr", arms=["holy_symbol", "leather"],
  evo=("death_cultist", {"level": 15, "alt": ["fiend_cultist", "elemental_cultist", "aberrant_cultist"]}), schools=['cult_grave', 'cult_venom', 'cult_flame', 'cult_madness', 'cult_hex'],
  desc="A cult's true believer. It wields a blade of its patron's power and bends wills with a word.")
R("bandit_captain", "Bandit Captain", "p", "yellow", "red", "Uncommon", (8, 10), "soldier",
  "1:weapon_attack 4:goad 7:extra_attack 11:blade_flurry 15:dodge", ["sticky_fingers", "nimble_escape"],
  "opportunist", arms=["scimitar", "studded_leather"],
  evo=("bandit_deceiver", 15), desc="The one the bandits fear more than you. Quick with a blade and quicker with a lie.")
R("priest", "Priest", "p", "yellow", "white", "Uncommon", (8, 10), "priest",
  "1:weapon_attack 4:cure_wounds 10:turn_undead",
  ["radiant_aura", "stalwart"], "wellspring", field="healer", arms=["mace", "chain_shirt"],
  evo=("archpriest", 18), schools=['life', 'light', 'war', 'grave_domain', 'tempest'],
  desc="A cleric who came down to cleanse the crypts. Undead give it a wide berth.")
R("mage_apprentice", "Mage Apprentice", "p", "blue", "cyan", "Uncommon", (7, 10), "mage",
  "1:magic_missile 6:shield",
  ["spellsurge", "spell_mirror"], "wellspring", arms=["arcane_wand"], evo=("mage", 12),
  schools=['pyromancy', 'cryomancy', 'storm', 'necromancy', 'venom', 'dream', 'ward', 'transmutation'],
  desc="A wizard's student, sent down for components. It has been practising.")
R("spy", "Spy", "p", "white", "magenta", "Uncommon", (7, 10), "rogue",
  "1:weapon_attack,vicious_mockery 4:dodge 7:pilfer 10:extra_attack", ["nimble_escape", "opportunist"],
  "lucky", field="lockpick", arms=["shortsword"],
  evo=("spy_master", 16), desc="Nobody's quite sure who it works for. It strikes where you're weakest.")
R("berserker", "Berserker", "p", "red", "yellow", "Uncommon", (8, 10), "brute",
  "1:weapon_attack 4:rage 8:reckless_attack 12:extra_attack", ["blood_frenzy", "brute"], "rampage",
  arms=["greataxe", "hide"], evo=("berserker_commander", 14), desc="A warrior who fights harder the more it bleeds.")
R("vampire_familiar", "Vampire Familiar", "p", "magenta", "red", "Rare", (9, 10), "robed",
  "1:weapon_attack,vampiric_bite 5:paralyzing_claw 9:extra_attack 13:dodge", ["vampiric", "nimble_escape"],
  "consume_life", arms=["dagger"], evo=("vampire_spawn", 13, 2),
  desc="A living servant of a vampire, half-turned and hoping for the rest.")

# =========================================================== promotions (no wild floors yet)
R("vampire_spawn", "Vampire Spawn", "V", "red", "magenta", "Rare", (17, 20), "vampire",
  "1:vampiric_bite,claw 5:dodge 9:rend 13:umbral_strike", ["vampiric", "regeneration"], "consume_life",
  names="dark", evo=("vampire_nightbringer", 16), desc="A vampire's thrall, freshly turned and hungry.")
R("guard_captain", "Guard Captain", "P", "cyan", "yellow", "Uncommon", (12, 15), "knight",
  "1:weapon_attack 4:extra_attack 8:shield_bash 12:bless 16:valiant_strike", ["stalwart", "martyr"], "binding_aura",
  arms=["longsword", "breastplate", "shield"], desc="A veteran of the watch who has seen everything twice.")
R("warrior_veteran", "Warrior Veteran", "P", "white", "yellow", "Uncommon", (12, 15), "soldier",
  "1:weapon_attack 4:extra_attack 8:second_wind 12:stunning_strike 16:reckless_attack", ["stalwart", "savage"],
  "charge", arms=["greatsword", "splint"], evo=("warrior_commander", 17), desc="A soldier who has survived a dozen wars by being better than the enemy.")
R("scout_captain", "Scout Captain", "P", "green", "yellow", "Uncommon", (12, 15), "archer",
  "1:weapon_attack,hunters_mark 4:extra_attack 8:dodge 12:thorn_volley", ["keen_senses", "opportunist"], "swift",
  field="pathfinder", arms=["longbow", "studded_leather"], desc="A tracker who never misses twice.")
R("tough_boss", "Tough Boss", "P", "red", "yellow", "Uncommon", (12, 15), "brute",
  "1:weapon_attack 4:extra_attack 8:goad 12:rage 16:earth_tremor", ["pack_tactics", "brute"], "rampage",
  arms=["warhammer", "chain_mail"], desc="The thug the other thugs answer to.")
R("mage", "Mage", "P", "blue", "magenta", "Rare", (14, 15), "mage",
  "1:magic_missile 5:shield 13:dispel",
  ["spellsurge", "spell_mirror"], "wellspring", arms=["arcane_wand"],
  evo=("archmage", 17), schools=['pyromancy', 'cryomancy', 'storm', 'necromancy', 'venom', 'dream', 'ward', 'transmutation'],
  desc="A full wizard, with a wand and a temper. Its fireballs end arguments.")
R("dire_wolf", "Dire Wolf", "D", "white", "cyan", "Uncommon", None, "dog",
  "1:bite,pounce 5:howl 9:rend 13:devour", ["pack_tactics", "keen_senses"], "charge", field="keen_nose",
  desc="A wolf as big as a horse, from older and colder times.")
R("ghast_gravecaller", "Ghast Gravecaller", "Z", "magenta", "red", "Rare", (18, 20), "lich",
  "1:paralyzing_claw,rotting_touch 5:cause_fear 9:vampiric_touch 13:keening_wail", ["stench", "undead_fortitude"],
  "menacing", names="dark", desc="A ghast that learned to call the dead, and leads them to feast.")

# =========================================================== guardians
R("g_black_wyrmling", "Black Dragon Wyrmling", "D", "blue", "magenta", "Rare", None, "dragon",
  "1:bite,acid_breath 3:wing_buffet 6:rend 10:frightful_presence", ["dragons_hoard", "sure_footed"], "menacing",
  boss=True, guard_hp=0.92, names="dragon", minions=["kobold_warrior|winged_kobold", "kobold_warrior", "winged_kobold|kobold_warrior|giant_lizard"],
  desc="A young black dragon, already cruel, worshipped by the kobolds of the warrens as a god.")
R("g_goblin_boss", "Goblin Boss", "G", "yellow", "red", "Rare", None, "goblin",
  "1:weapon_attack 3:extra_attack 5:goad 9:dodge 13:blade_flurry", ["nimble_escape", "pack_tactics"],
  "sticky_fingers", boss=True, guard_hp=0.78, names="goblin", arms=["scimitar", "chain_shirt", "shield"],
  minions=["goblin_warrior|goblin_minion", "worg|wolf", "bugbear_warrior|goblin_warrior"],
  desc="The self-crowned king of the goblin warrens, sitting on a throne of stolen junk.")
R("g_ghast_gravecaller", "Ghast Gravecaller", "Z", "magenta", "red", "Rare", None, "lich",
  "1:paralyzing_claw,rotting_touch 5:cause_fear 9:vampiric_touch 13:keening_wail", ["stench", "undead_fortitude"],
  "menacing", boss=True, guard_hp=0.94, names="dark", minions=["ghast", "ghoul|lacedon_ghoul", "ghast|ghoul"],
  desc="Master of the sunken crypts. It calls the hungry dead to its table.")
R("g_minotaur", "Minotaur of Baphomet", "M", "red", "yellow", "Rare", None, "horned",
  "1:gore,weapon_attack 5:reckless_attack 9:extra_attack 13:earth_tremor", ["charge", "keen_senses"], "brute",
  boss=True, guard_hp=0.63, kit="armed", names="giant", arms=["glaive"], minions=["minotaur_skeleton", "minotaur_skeleton|ogre_zombie"],
  name="Minotaur", desc="A bull-headed servant of the demon lord of beasts, lord of a labyrinth of crypts.")

# =========================================================== III. THE FORGE HALLS (11-15)
R("gargoyle", "Gargoyle", "G", "white", "magenta", "Common", (11, 14), "gargoyle",
  "1:claw,rend 5:harden 9:wing_buffet 13:stone_toss", ["stone_skin", "false_appearance"], "flyby",
  desc="A grinning stone statue that was never a statue. It waits on ledges for something to break.")
R("magmin", "Magmin", "m", "red", "yellow", "Common", (11, 13), "flame",
  "1:ignite,ember_spit 5:flame_fang 9:fire_bolt", ["death_burst", "heated_body"], "luminous", field="light",
  desc="A giggling little lump of living magma that sets fire to everything it touches.")
R("magma_mephit", "Magma Mephit", "e", "red", "yellow", "Common", (11, 13), "mephit",
  "1:claw,fire_breath 5:ignite 9:flame_fang", ["death_burst", "heated_body"], "flyby",
  desc="A sulky imp of molten rock that dribbles lava and spits fire.")
R("steam_mephit", "Steam Mephit", "e", "white", "cyan", "Common", (11, 13), "mephit",
  "1:claw,steam_breath 5:blur 9:dodge", ["death_burst", "flyby"], "blink",
  desc="A hissing, self-pitying mephit wrapped in scalding vapour.")
R("smoke_mephit", "Smoke Mephit", "e", "blue", "white", "Common", (11, 13), "mephit",
  "1:claw,soot_cloud 5:dodge 9:blur", ["death_burst", "flyby"], "shadowmeld",
  desc="A lazy mephit of soot and ash that blinds you, then laughs about it.")
R("dust_mephit", "Dust Mephit", "e", "yellow", "white", "Common", (11, 13), "mephit",
  "1:claw,soot_cloud 5:sleep 9:dodge", ["death_burst", "flyby"], "blinding_dust",
  desc="A morbid little mephit of grit and dust that loves funerals.")
R("mud_mephit", "Mud Mephit", "e", "green", "yellow", "Common", (11, 13), "mephit",
  "1:slam,mud_breath 5:harden 9:twin_slam", ["death_burst", "sure_footed"], "adhesive",
  desc="A slimy, clingy mephit that wants friends and smothers them with mud.")
R("salamander_fire_snake", "Salamander Fire Snake", "s", "red", "yellow", "Common", (11, 14), "serpent",
  "1:bite,ember_spit 5:flame_fang 9:ignite", ["heated_body", "swift"], "luminous", name="Fire Snake",
  evo=("salamander", 13), desc="A salamander hatchling: a serpent of living flame, already hot to the touch.")
R("salamander", "Salamander", "S", "red", "magenta", "Uncommon", (13, 15), "serpent",
  "1:weapon_attack,constrict 5:flame_fang 9:extra_attack 13:fire_breath", ["heated_body", "brute"], "luminous",
  kit="armed", arms=["spear"], evo=("salamander_inferno_master", 19), desc="A serpent-bodied fire elemental with a burning spear. Its coils sear.")
R("azer_sentinel", "Azer Sentinel", "a", "yellow", "red", "Common", (11, 14), "soldier",
  "1:weapon_attack,ember_spit 5:harden 9:extra_attack 13:flame_fang", ["heated_body", "stalwart"], "luminous",
  kit="full", arms=["warhammer"], names="dwarf", evo=("azer_pyromancer", 14), field="light",
  desc="A dwarf-like smith of the Plane of Fire with a beard of flame. Proud, honest and very hot.")
R("azer_pyromancer", "Azer Pyromancer", "a", "red", "yellow", "Uncommon", (14, 15), "mage",
  "1:fire_bolt,weapon_attack 5:burning_hands 9:scorching_ray 13:fireball", ["heated_body", "spellsurge"],
  "luminous", kit="full", arms=["holy_symbol"], names="dwarf", field="light",
  desc="An azer who has mastered the forge's deeper fires, and throws them.")
R("hell_hound", "Hell Hound", "d", "red", "yellow", "Uncommon", (12, 15), "dog",
  "1:bite,flame_fang 5:fire_breath 9:howl 13:rend", ["pack_tactics", "heated_body"], "keen_senses",
  field="keen_nose", desc="A black hound from the Nine Hells that breathes fire and never loses a scent.")
R("fire_elemental", "Fire Elemental", "E", "red", "yellow", "Uncommon", (13, 15), "flame",
  "1:ignite,flame_fang 5:fire_bolt 9:scorching_ray 13:fireball", ["heated_body", "incorporeal"], "luminous",
  field="light", desc="A roaring column of living fire, hungry for anything that burns.")
R("earth_elemental", "Earth Elemental", "E", "yellow", "green", "Uncommon", (13, 15), "rock",
  "1:slam,stone_toss 5:twin_slam 9:earth_tremor 13:boulder_crash", ["stone_skin", "siege_monster"], "stalwart",
  desc="A walking hill of stone that swims through rock as a fish swims through water.")
R("xorn", "Xorn", "X", "yellow", "red", "Uncommon", (13, 15), "rock",
  "1:bite,claw 5:rend 9:devour 13:earth_tremor", ["stone_skin", "metal_eater"], "all_seeing",
  field="treasure_sense", desc="A three-armed, three-eyed mouth that eats gold and gems. It can smell your purse.")
R("galeb_duhr", "Galeb Duhr", "g", "white", "yellow", "Rare", (14, 15), "rock",
  "1:slam,stone_toss 5:earth_tremor 9:boulder_crash 13:harden", ["stone_skin", "false_appearance"], "charge",
  desc="A boulder with stubby limbs that sings slow songs and rolls down on trespassers.")
R("flesh_golem", "Flesh Golem", "F", "yellow", "green", "Uncommon", (13, 15), "golem",
  "1:slam,twin_slam 5:rage 9:stunning_strike 13:earth_tremor", ["magic_resistance", "brute"], "adaptive",
  evo=("clay_golem", {"item": "storm_shard"}),
  desc="A stitched-together giant of corpses, bound by a mad wizard. Lightning makes it stronger.")
R("clay_golem", "Clay Golem", "F", "white", "yellow", "Rare", (15, 15), "golem",
  "1:slam,twin_slam 5:haste 9:stunning_strike 13:earth_tremor", ["magic_resistance", "stone_skin"], "adaptive",
  evo=("stone_golem", {"item": "titan_core"}),
  desc="A temple guardian of sacred clay. It drinks acid and never tires.")
R("stone_golem", "Stone Golem", "F", "white", "magenta", "Very Rare", (15, 15), "golem",
  "1:slam,crystal_lance 5:slow_spell 9:twin_slam 13:boulder_crash", ["magic_resistance", "stone_skin"], "stalwart",
  desc="A carved giant of stone that slows time around it and crushes what it catches.")
R("helmed_horror", "Helmed Horror", "A", "magenta", "yellow", "Uncommon", (13, 15), "armor",
  "1:weapon_attack 4:extra_attack 8:shield 12:valiant_strike", ["magic_resistance", "spell_mirror"], "stalwart",
  kit="full", arms=["longsword", "shield"],
  desc="An empty suit of armour with a will of its own and a sword that cuts through spells.")
R("shield_guardian", "Shield Guardian", "A", "cyan", "yellow", "Rare", (14, 15), "golem",
  "1:slam,unyielding_stand 5:shield 9:twin_slam 13:harden", ["regeneration", "martyr"], "overclock",
  desc="A hulking construct bound to an amulet. It takes the blows meant for its master.")
R("basilisk", "Basilisk", "l", "green", "yellow", "Uncommon", (12, 15), "lizard",
  "1:bite,petrify_gaze 5:venom_fang 9:rend", ["petrifying_gaze", "thick_hide"], "sure_footed",
  desc="An eight-legged lizard whose gaze stiffens flesh into stone. Its lair is full of statues.")
R("gorgon", "Gorgon", "B", "cyan", "yellow", "Rare", (13, 15), "horned",
  "1:gore,pounce 5:petrifying_breath 9:reckless_attack 13:earth_tremor", ["charge", "thick_hide"], "stone_skin",
  desc="An iron bull that breathes a green gas, turning whoever it tramples to stone.")
R("brazen_gorgon", "Brazen Gorgon", "B", "red", "yellow", "Very Rare", (15, 15), "horned",
  "1:gore,flame_fang 5:petrifying_breath 9:fire_breath 13:earth_tremor", ["charge", "heated_body"], "thick_hide",
  desc="A gorgon of glowing brass, hot as a forge, that charges and melts what it hits.")
R("minotaur", "Minotaur of Baphomet", "M", "red", "yellow", "Uncommon", (12, 15), "horned",
  "1:gore,weapon_attack 5:reckless_attack 9:extra_attack 13:earth_tremor", ["charge", "keen_senses"], "brute",
  kit="armed", names="giant", arms=["glaive"], name="Minotaur",
  desc="A bull-headed servant of the demon lord of beasts. It never loses its way in a maze.")
R("ettin", "Ettin", "O", "yellow", "red", "Uncommon", (12, 15), "ettin",
  "1:weapon_attack 5:extra_attack 9:reckless_attack 13:earth_tremor", ["two_heads", "brute"], "all_seeing",
  names="giant", arms=["battleaxe"], desc="A two-headed giant whose heads argue about everything except smashing you.")
R("troll", "Troll", "T", "green", "yellow", "Uncommon", (13, 15), "troll",
  "1:claw,bite 5:rend 9:reckless_attack 13:devour", ["regeneration", "keen_senses"],
  "rampage", kit="trinket", desc="A rubbery, ravenous giant that grows back whatever you cut off. Bring fire.")
R("stone_giant", "Stone Giant", "O", "white", "cyan", "Rare", (14, 15), "giant",
  "1:weapon_attack,stone_toss 5:extra_attack 9:boulder_crash 13:earth_tremor", ["stone_skin", "keen_senses"],
  "stalwart", names="giant", arms=["greatclub"],
  desc="A grey, solemn giant of the deep places who thinks the surface world is a dream.")
R("fire_giant", "Fire Giant", "O", "red", "yellow", "Very Rare", (15, 15), "giant",
  "1:weapon_attack,stone_toss 5:extra_attack 9:fire_breath 13:boulder_crash", ["heated_body", "brute"], "stalwart",
  names="giant", arms=["greatsword"], desc="A master smith and soldier, soot-black and burning. It forges and it conquers.")
R("cyclops_sentry", "Cyclops Sentry", "O", "yellow", "white", "Rare", (14, 15), "cyclops",
  "1:weapon_attack,stone_toss 5:earth_tremor 9:extra_attack 13:boulder_crash", ["brute", "keen_senses"], "stalwart",
  name="Cyclops", names="giant", arms=["greatclub"], desc="A one-eyed giant who glimpses a little of what's about to happen.")
R("bulette_pup", "Bulette Pup", "w", "yellow", "white", "Common", (11, 14), "worm",
  "1:bite,pounce 5:harden 9:rend", ["thick_hide", "charge"], "brute", evo=("bulette", 12),
  desc="A young landshark, already all armour plate and appetite.")
R("bulette", "Bulette", "W", "yellow", "red", "Uncommon", (13, 15), "worm",
  "1:bite,pounce 5:boulder_crash 9:devour 13:earth_tremor", ["thick_hide", "charge"], "brute",
  desc="The landshark: it bursts up through the floor and swallows whatever's standing on it.")
R("red_dragon_wyrmling", "Red Dragon Wyrmling", "D", "red", "yellow", "Rare", (13, 15), "dragon",
  "1:bite,fire_breath 3:rend 7:wing_buffet 11:frightful_presence", ["dragons_hoard", "heated_body"], "menacing",
  names="dragon", field="gold_sense", evo=("young_red_dragon", 15), desc="A young red dragon, vain and vicious, already sleeping on a pile of coins.")
R("half_dragon", "Half-Dragon", "D", "magenta", "yellow", "Rare", (13, 15), "dragon",
  "1:claw,fire_breath 5:rend 9:extra_attack 13:frightful_presence", ["dragons_hoard", "stalwart"], "charge",
  kit="full", names="dragon", desc="Born of a dragon and someone braver than wise. Scaled, proud and breathing fire.")
R("gnoll_fang", "Gnoll Fang of Yeenoghu", "n", "magenta", "red", "Uncommon", (12, 15), "gnoll",
  "1:bite,weapon_attack 5:venom_fang 9:extra_attack 13:rage", ["rampage", "blood_frenzy"], "pack_tactics",
  name="Gnoll Fang", names="gnoll", arms=["flail"], evo=("gnoll_demoniac", 17),
  desc="A gnoll chosen by the demon lord of gnolls, its bite dripping with abyssal venom.")
R("hobgoblin_warlord", "Hobgoblin Warlord", "H", "magenta", "yellow", "Rare", (14, 15), "knight",
  "1:weapon_attack,bless 5:extra_attack 9:inspiring_tune 13:goad 17:valiant_strike", ["stalwart", "binding_aura"],
  "martyr", names="hobgoblin", arms=["longsword", "plate", "shield"],
  desc="A hobgoblin general in full plate who has never lost a battle it chose to fight.")
R("werewolf", "Werewolf", "d", "yellow", "white", "Uncommon", (12, 15), "dog",
  "1:bite,weapon_attack 5:pounce 9:howl 13:rend", ["pack_tactics", "regeneration"], "shapechanger",
  kit="full", arms=["longbow"], desc="A cursed hunter who becomes the wolf under no moon at all down here.")
R("wereboar", "Wereboar", "B", "red", "white", "Uncommon", (12, 15), "brute",
  "1:gore,weapon_attack 5:reckless_attack 9:rend 13:rage", ["charge", "regeneration"],
  "relentless", kit="full", arms=["javelin"], desc="A short-tempered brute who becomes a boar, and a worse-tempered one.")
R("knight", "Knight", "P", "white", "yellow", "Uncommon", (12, 15), "knight",
  "1:weapon_attack 4:shield 7:extra_attack 11:valiant_strike 15:bless", ["stalwart", "martyr"], "charge",
  titles=["Sir", "Dame"], arms=["greatsword", "plate"], evo=("questing_knight", 17),
  desc="A sworn knight in plate, come down to prove something to someone.")
R("gladiator", "Gladiator", "P", "red", "yellow", "Uncommon", (13, 15), "soldier",
  "1:weapon_attack,shield_bash 5:extra_attack 9:goad 13:valiant_strike", ["stalwart", "opportunist"], "rampage",
  arms=["spear", "studded_leather", "shield"], desc="A pit fighter who learned to win in front of a crowd. Nobody's watching now.")
R("bandit_deceiver", "Bandit Deceiver", "P", "magenta", "yellow", "Rare", (14, 15), "rogue",
  "1:weapon_attack,blinding_flash 5:extra_attack 9:hold 13:blur", ["nimble_escape", "opportunist"], "sticky_fingers",
  arms=["dagger"], field="lockpick", evo=("bandit_crime_lord", 18), desc="A con artist with a trick wand and a dozen faces.")

# =========================================================== IV. THE UNDERDARK REACHES (16-20)
R("drider", "Drider", "S", "magenta", "white", "Uncommon", (18, 20), "spider",
  "1:rend,poison_spray 5:faerie_fire 9:soot_cloud 13:web",
  ["web_walker", "fey_ancestry"], "shadowmeld",
  desc="A drow cursed into a spider's body by its goddess. Bitter, proud and lethal.")
R("phase_spider", "Phase Spider", "S", "cyan", "magenta", "Uncommon", (16, 19), "spider",
  "1:bite,venom_fang 5:phase_strike 9:paralyzing_claw 13:rend", ["blink", "web_walker"], "true_sight",
  desc="A spider that steps out of the Ethereal Plane, bites, and steps back in.")
R("ettercap", "Ettercap", "c", "green", "magenta", "Common", (16, 18), "mantis",
  "1:bite,web 5:venom_fang 9:claw 13:rend", ["web_walker", "keen_senses"], "poison_skin", field="trapsense",
  desc="A spider-keeper with a nasty bite, which herds giant spiders like goats.")
R("hook_horror", "Hook Horror", "H", "white", "yellow", "Common", (16, 19), "horned",
  "1:rend,claw 5:pounce 9:reckless_attack 13:twin_slam", ["echolocation", "keen_senses"], "brute",
  desc="A vulture-headed brute with hooks for hands. You'll hear it clacking before you see it.")
R("quaggoth", "Quaggoth", "Q", "white", "red", "Common", (16, 18), "brute",
  "1:claw,rend 5:rage 9:reckless_attack", ["blood_frenzy", "stalwart"], "rampage", evo=("quaggoth_thonot", 14),
  desc="A white-furred savage of the Underdark, often in drow service.")
R("quaggoth_thonot", "Quaggoth Thonot", "Q", "magenta", "white", "Uncommon", (17, 20), "brute",
  "1:claw,psychic_needle 5:rend 9:blur 13:rage", ["blood_frenzy", "telepathic"], "rampage",
  desc="A quaggoth touched by psionics, which makes it no less furious.")
R("grell", "Grell", "g", "magenta", "cyan", "Common", (16, 19), "tentacle",
  "1:bite,paralyzing_claw 5:constrict 9:rend", ["flyby", "echolocation"], "opportunist",
  desc="A floating brain with a beak and paralysing tentacles that hunts in the dark.")
R("cloaker", "Cloaker", "C", "blue", "magenta", "Rare", (19, 20), "bat",
  "1:engulf,claw 5:cause_fear 9:blur 13:umbral_strike", ["false_appearance", "shadowmeld"], "echolocation",
  desc="It looks like a black leather cloak. Then it wraps around your head.")
R("roper", "Roper", "R", "white", "yellow", "Uncommon", (17, 20), "rock",
  "1:bite,constrict 5:enervate 9:devour 13:twin_slam", ["false_appearance", "stone_skin"], "adhesive",
  desc="A stalagmite with a mouth and six sticky tentacles that drain your strength.")
R("chuul", "Chuul", "C", "green", "yellow", "Uncommon", (17, 20), "crab",
  "1:constrict,paralyzing_claw 5:twin_slam 9:rend", ["thick_hide", "sure_footed"], "adhesive",
  desc="A giant lobster-thing with paralysing face tentacles, servant of older horrors.")
R("otyugh", "Otyugh", "O", "green", "white", "Common", (17, 19), "blob",
  "1:bite,constrict 5:stunning_strike 9:venom_fang 13:twin_slam", ["stench", "telepathic"], "regeneration",
  field="scavenger", desc="A three-legged garbage eater that lives in middens and spreads disease.")
R("grick_ancient", "Grick Ancient", "g", "yellow", "white", "Uncommon", (18, 20), "worm",
  "1:bite,constrict 5:rend 9:gore 13:devour", ["shadowmeld", "brute"], "opportunist",
  desc="A grick grown huge and old, the lurker every smaller grick fears.")
R("violet_fungus_necrohulk", "Violet Fungus Necrohulk", "M", "magenta", "green", "Rare", (18, 20), "fungus",
  "1:rotting_touch,slam 5:rot_spores 9:constrict 13:fetid_cloud", ["verdant_mend", "stalwart"], "consume_life",
  name="Fungus Necrohulk", desc="A violet fungus that swallowed corpses until it could walk.")
R("water_weird", "Water Weird", "j", "cyan", "blue", "Uncommon", (16, 19), "serpent",
  "1:constrict,rime_bite 5:engulf 9:ray_of_frost", ["incorporeal", "false_appearance"], "adaptive",
  desc="A serpent of water bound to guard a pool. Lean too close and it drowns you.")
R("doppelganger", "Doppelganger", "P", "white", "magenta", "Rare", (16, 20), "doll",
  "1:slam,mimic 5:cause_fear 9:psychic_needle 13:dazzling_trick", ["telepathic", "blink"], "shapechanger",
  desc="It could be anyone. Right now it's pretending to be your friend.")
R("ghost", "Ghost", "W", "white", "cyan", "Uncommon", (17, 20), "ghost",
  "1:vampiric_touch,chill_touch 5:cause_fear 9:charm 13:keening_wail", ["incorporeal", "blink"], "consume_life",
  desc="The soul of someone with unfinished business. It might be yours now.")
R("wraith", "Wraith", "W", "magenta", "white", "Uncommon", (17, 20), "ghost",
  "1:life_drain,chill_touch 5:umbral_strike 9:vampiric_touch 13:keening_wail", ["incorporeal", "consume_life"],
  "menacing", names="dark", desc="Pure malice in a ragged shape. Those it kills rise as its specters.")
R("revenant", "Revenant", "Z", "red", "white", "Uncommon", (17, 20), "zombie",
  "1:slam,hold 5:twin_slam 9:cause_fear 13:valiant_strike", ["regeneration", "reassemble"], "stalwart",
  names="human", evo=("graveyard_revenant", 15),
  desc="A corpse that rose for revenge and will not rest until it gets it.")
R("graveyard_revenant", "Graveyard Revenant", "Z", "magenta", "red", "Rare", (19, 20), "zombie",
  "1:slam,constrict 5:hold 9:twin_slam 13:keening_wail", ["regeneration", "reassemble"], "menacing",
  names="human", evo=("haunting_revenant", 19), desc="A revenant that took the whole graveyard with it.")
R("bone_naga", "Bone Naga", "N", "white", "yellow", "Uncommon", (17, 19), "naga",
  "1:bite,charm 5:lightning_bolt 9:psychic_needle 13:hold", ["undead_fortitude", "magic_resistance"], "spellsurge",
  names="dark", desc="The skeleton of a naga raised to keep guarding, and still casting.")
R("spirit_naga", "Spirit Naga", "N", "magenta", "red", "Rare", (19, 20), "naga",
  "1:bite,necrotic_ray 5:charm 9:lightning_bolt 13:hold", ["reassemble", "magic_resistance"], "spellsurge",
  names="fiend", desc="A wicked serpent-sorcerer that comes back every time you kill it.")
R("banshee", "Banshee", "W", "cyan", "white", "Rare", (17, 20), "ghost",
  "1:chill_touch,cause_fear 5:keening_wail 9:vampiric_touch", ["incorporeal", "menacing"], "consume_life",
  names="elf", desc="The spirit of a vain elf, whose wail can stop a heart.")
R("flameskull", "Flameskull", "z", "red", "yellow", "Uncommon", (17, 20), "candle",
  "1:fire_bolt,magic_missile 5:blur 9:scorching_ray 13:fireball", ["magic_resistance", "rebirth"], "luminous",
  field="light", desc="A burning skull that guards a wizard's lair long after the wizard is gone.")
R("juvenile_shadow_dragon", "Juvenile Shadow Dragon", "D", "blue", "magenta", "Rare", (17, 20), "dragon",
  "1:bite,necrotic_breath 4:rend 8:blur 12:frightful_presence",
  ["shadowmeld", "dragons_hoard"], "menacing", names="dragon", evo=("shadow_dragon", 18),
  name="Young Shadow Dragon", desc="A dragon born in the Shadowfell, made of darkness and spite.")
R("black_dragon_wyrmling", "Black Dragon Wyrmling", "D", "blue", "magenta", "Rare", (16, 19), "dragon",
  "1:bite,acid_breath 3:wing_buffet 6:rend 10:frightful_presence", ["dragons_hoard", "sure_footed"], "menacing",
  names="dragon", field="gold_sense", evo=("young_black_dragon", 14), desc="A young black dragon lurking in an underground lake.")
R("fomorian", "Fomorian", "O", "magenta", "green", "Rare", (19, 20), "giant",
  "1:weapon_attack,nightmare 5:extra_attack 9:earth_tremor 13:boulder_crash", ["brute", "menacing"], "stalwart",
  names="giant", arms=["greatclub"], desc="A twisted giant of the deep, cursed with ugliness and the evil eye.")
R("shadow_demon", "Shadow Demon", "S", "magenta", "blue", "Uncommon", (17, 20), "ghost",
  "1:umbral_strike,claw 5:blur 9:cause_fear", ["incorporeal", "shadowmeld"],
  "consume_life", names="fiend", desc="A demon whose body was destroyed, leaving only its shadow and its hate.")
R("night_hag", "Night Hag", "H", "magenta", "red", "Rare", (18, 20), "hag",
  "1:claw,magic_missile 5:nightmare 9:voodoo_link 13:dream_eat", ["magic_resistance", "shadowmeld"], "jinx",
  kit="full", names="hag", desc="A hag who rides your dreams and trades in souls.")
R("nightmare", "Nightmare", "u", "red", "magenta", "Uncommon", (16, 20), "deer",
  "1:slam,flame_fang 5:ignite 9:pounce 13:fire_breath", ["heated_body", "charge"], "luminous",
  desc="A black horse of the lower planes with flaming hooves and smoking nostrils.")
R("cambion", "Cambion", "c", "red", "yellow", "Rare", (17, 20), "devil",
  "1:claw,fire_bolt 5:charm 9:scorching_ray 13:hold",
  ["magic_resistance", "devils_sight"], "flyby", kit="full", names="tiefling",
  desc="The child of a fiend and a mortal, ambitious, charming and cruel.")
R("assassin", "Assassin", "P", "blue", "magenta", "Rare", (19, 20), "rogue",
  "1:weapon_attack,venom_fang 5:extra_attack 9:dodge 13:stunning_strike", ["opportunist", "nimble_escape"],
  "savage", arms=["shortsword", "studded_leather"], field="lockpick",
  desc="A killer for hire who never fights fair and rarely needs a second blow.")
R("berserker_commander", "Berserker Commander", "P", "red", "magenta", "Uncommon", (19, 20), "brute",
  "1:weapon_attack,rage 5:extra_attack 9:reckless_attack 13:howl", ["blood_frenzy", "brute"], "rampage",
  arms=["greataxe", "hide"], desc="A warlord who leads by being the first into the fight and the last out.")
R("death_cultist", "Death Cultist", "P", "white", "magenta", "Rare", (19, 20), "robed",
  "1:weapon_attack,inflict_wounds 5:keening_wail 9:extra_attack 13:finger_of_death", ["consume_life", "stalwart"],
  "martyr", arms=["glaive", "splint"], desc="A priest of death whose scythe harvests souls for its god.")
R("fiend_cultist", "Fiend Cultist", "P", "red", "magenta", "Rare", (19, 20), "robed",
  "1:weapon_attack 5:extra_attack 13:hellfire_chains", ["devils_sight", "stalwart"],
  "martyr", arms=["greataxe", "breastplate"], schools=['cult_flame', 'cult_hex'],
  desc="A fiend's chosen, wielding hellfire and an axe.")
R("elemental_cultist", "Elemental Cultist", "P", "yellow", "red", "Rare", (19, 20), "robed",
  "1:weapon_attack 5:extra_attack 9:elemental_ward", ["adaptive", "stalwart"],
  "martyr", arms=["flail", "chain_mail"], schools=['cult_flame', 'cryomancy', 'storm', 'cult_venom'],
  desc="A zealot of the elemental princes, whose fists crackle with stolen power.")
R("aberrant_cultist", "Aberrant Cultist", "P", "green", "magenta", "Rare", (19, 20), "robed",
  "1:constrict 9:mind_blast 13:dispel", ["telepathic", "stalwart"], "martyr",
  schools=['cult_madness', 'cult_venom'],
  desc="A cultist of things from beyond the stars, sprouting tentacles of its own.")
R("gnoll_demoniac", "Gnoll Demoniac", "n", "red", "magenta", "Rare", (19, 20), "gnoll",
  "1:abyssal_strike,bite 5:rot_spores 9:rage 13:fetid_cloud",
  ["rampage", "blood_frenzy"], "menacing", names="gnoll", desc="A gnoll filled with the demon lord's hunger. It devours.")

# =========================================================== promotions into the deep (no wild floors yet)
R("young_red_dragon", "Young Red Dragon", "D", "red", "yellow", "Very Rare", (24, 25), "dragon",
  "1:bite,fire_breath 4:rend 8:wing_buffet 12:frightful_presence 16:fireball", ["dragons_hoard", "heated_body"],
  "menacing", names="dragon", evo=("adult_red_dragon", 18), desc="A red dragon come into its strength: greedy, arrogant and burning.")
R("young_black_dragon", "Young Black Dragon", "D", "blue", "green", "Very Rare", (23, 25), "dragon",
  "1:bite,acid_breath 4:rend 8:wing_buffet 12:frightful_presence", ["dragons_hoard", "sure_footed"], "menacing",
  names="dragon", evo=("adult_black_dragon", 18), desc="A black dragon grown cruel and cunning, lord of a drowned cavern.")
R("shadow_dragon", "Shadow Dragon", "D", "magenta", "blue", "Very Rare", (24, 25), "dragon",
  "1:bite,necrotic_breath 4:rend 8:blur 12:frightful_presence 16:umbral_strike", ["shadowmeld", "dragons_hoard"],
  "menacing", names="dragon", desc="A great dragon of the Shadowfell that drinks light itself.")
R("warrior_commander", "Warrior Commander", "P", "yellow", "white", "Rare", (24, 25), "knight",
  "1:weapon_attack,bless 4:extra_attack 8:inspiring_tune 12:valiant_strike 16:goad", ["stalwart", "binding_aura"],
  "martyr", arms=["greatsword", "plate"], desc="A general who has led armies and walked away from every battlefield.")
R("archmage", "Archmage", "P", "magenta", "cyan", "Very Rare", (24, 25), "mage",
  "1:magic_missile 4:shield 10:dispel 14:disintegrate",
  ["magic_resistance", "spellsurge"], "spell_mirror", arms=["arcane_wand"],
  evo=("lich", {"item": "phylactery"}), schools=['pyromancy', 'cryomancy', 'storm', 'necromancy', 'venom', 'dream', 'ward', 'transmutation', 'astral'],
  desc="One of the greatest wizards alive. Its spells rewrite the rules of a fight.")
R("vampire_nightbringer", "Vampire Nightbringer", "V", "magenta", "red", "Very Rare", (23, 25), "vampire",
  "1:vampiric_bite,umbral_strike 4:dodge 8:rend 12:charm 16:blur", ["vampiric", "shadowmeld"], "consume_life",
  names="dark", evo=("vampire", 18), desc="A vampire that has learned to walk inside the shadows themselves.")
R("haunting_revenant", "Haunting Revenant", "Z", "white", "magenta", "Very Rare", (23, 25), "ghost",
  "1:slam,telekinetic_thrust 5:keening_wail 9:hold 13:boulder_crash", ["regeneration", "incorporeal"], "menacing",
  names="human", desc="A revenant that became the haunted house it died in.")
R("questing_knight", "Questing Knight", "P", "yellow", "white", "Very Rare", (24, 25), "knight",
  "1:weapon_attack,bless 4:extra_attack 8:valiant_strike 12:radiant_smite 16:lay_on_hands", ["stalwart", "radiant_aura"],
  "martyr", titles=["Sir", "Dame"], arms=["greatsword", "plate"],
  desc="A knight on a holy quest that has taken it to the bottom of the world.")

# =========================================================== guardians (floors 15 and 20)
R("g_fire_giant", "Fire Giant", "O", "red", "yellow", "Very Rare", None, "giant",
  "1:weapon_attack,stone_toss 5:fire_breath 9:boulder_crash 16:extra_attack", ["heated_body", "brute"], "stalwart",
  boss=True, guard_hp=0.43, names="giant", arms=["greatsword"], minions=["hell_hound", "hell_hound|salamander_fire_snake", "azer_sentinel|magmin"],
  desc="The forge-lord of the halls, who works the great anvil with slaves and hounds.")
R("g_young_red_dragon", "Young Red Dragon", "D", "red", "yellow", "Very Rare", None, "dragon",
  "1:bite,fire_breath 4:rend 8:wing_buffet 12:frightful_presence", ["dragons_hoard", "heated_body"], "menacing",
  boss=True, guard_hp=0.91, names="dragon", minions=["salamander_fire_snake|magmin", "magma_mephit|smoke_mephit", "salamander_fire_snake"],
  desc="A young red dragon that took the forge halls for a lair, and their gold for a bed.")
R("g_aboleth", "Aboleth", "A", "cyan", "magenta", "Legendary", None, "tentacle",
  "1:constrict,psychic_needle 5:charm 9:mind_blast 13:dream_eat", ["telepathic", "regeneration"], "sovereign",
  boss=True, guard_hp=0.81, names="dark", minions=["chuul", "chuul|grell", "quaggoth|water_weird"],
  desc="An ancient fish-thing from before the gods, dreaming in a black lake and enslaving whatever wades in.")
R("g_drow_priestess", "Fiend Cultist", "P", "magenta", "red", "Very Rare", None, "robed",
  "1:weapon_attack,scorching_ray 5:extra_attack 9:faerie_fire 13:hellfire_chains", ["devils_sight", "stalwart"],
  "martyr", boss=True, guard_hp=1.42, peoples=["drow"], arms=["greataxe", "breastplate"], name="Drow High Priestess",
  minions=["drider", "phase_spider|giant_spider", "drider|drider"],
  desc="A high priestess of the drow, served by driders who failed her goddess.")

# =========================================================== more guardians (each floor rolls one of three)
R("g_bugbear_chief", "Bugbear Stalker", "B", "magenta", "yellow", "Rare", None, "brute",
  "1:weapon_attack,constrict 4:extra_attack 8:stunning_strike 12:rend", ["false_appearance", "brute"],
  "shadowmeld", boss=True, guard_hp=0.43, names="bugbear", arms=["morningstar", "chain_shirt"], name="Bugbear Chief",
  minions=["goblin_warrior|goblin_minion", "bugbear_warrior|goblin_warrior", "wolf|giant_weasel"],
  desc="A bugbear who rules the warrens by snatching anyone who disagrees.")
R("g_wight_lord", "Wight", "W", "white", "red", "Rare", None, "lich",
  "1:weapon_attack,life_drain 5:extra_attack 9:grave_smite 13:cause_fear", ["menacing", "consume_life"],
  "vampiric", boss=True, guard_hp=0.54, names="dark", arms=["longsword", "studded_leather"], name="Wight Lord",
  minions=["skeleton|zombie", "specter|ghoul", "warhorse_skeleton|minotaur_skeleton"],
  desc="A dead warlord who still commands, and the crypts are full of its soldiers.")
R("g_hobgoblin_warlord", "Hobgoblin Warlord", "H", "magenta", "yellow", "Very Rare", None, "knight",
  "1:weapon_attack,bless 5:extra_attack 9:inspiring_tune 13:goad", ["stalwart", "binding_aura"], "martyr",
  boss=True, guard_hp=0.88, names="hobgoblin", arms=["longsword", "plate", "shield"],
  minions=["hobgoblin_captain", "hobgoblin_warrior|bugbear_warrior", "hobgoblin_warrior|worg"],
  desc="A hobgoblin general holding the forge halls with an army that never breaks ranks.")
R("g_death_priest", "Death Cultist", "P", "white", "magenta", "Very Rare", None, "priest",
  "1:weapon_attack,inflict_wounds 5:keening_wail 9:extra_attack 13:finger_of_death", ["consume_life", "stalwart"],
  "martyr", boss=True, guard_hp=0.92, arms=["glaive", "splint"], name="Death Priest",
  minions=["wraith|specter", "ghast|ghoul", "flameskull|banshee"],
  desc="The high priest of a death cult, harvesting the Underdark for its god.")

# =========================================================== V. THE ABYSSAL DEEP (21-25)
R("bearded_devil", "Bearded Devil", "i", "red", "yellow", "Common", (21, 24), "devil",
  "1:weapon_attack,venom_fang 5:extra_attack 9:frightful_presence 13:hellfire_chains", ["magic_resistance",
  "devils_sight"], "stalwart", kit="armed", arms=["glaive"], names="fiend", evo=("barbed_devil", 15),
  desc="A devil foot-soldier with a glaive and a beard of writhing, venomous spines.")
R("barbed_devil", "Barbed Devil", "i", "magenta", "red", "Common", (21, 25), "devil",
  "1:claw,fire_bolt 5:rend 9:scorching_ray 13:hellfire_chains", ["thorny_body", "magic_resistance"], "devils_sight",
  names="fiend", evo=("horned_devil", 19), desc="A devil covered in hooks and barbs, hurling hellfire from its palms.")
R("kyton", "Chain Devil", "i", "white", "red", "Uncommon", (25, 25), "devil",
  "1:constrict,hellfire_chains 5:twin_slam 9:cause_fear 13:rend", ["magic_resistance", "adhesive"], "devils_sight",
  names="fiend", desc="A devil swathed in chains that slither out and bind whoever comes near.")
R("bone_devil", "Bone Devil", "i", "yellow", "white", "Rare", (24, 25), "devil",
  "1:claw,barbed_sting 5:rend 9:cause_fear 13:venom_fang", ["magic_resistance", "flyby"],
  "devils_sight", names="fiend", desc="A skeletal devil with a scorpion's sting, Hell's taskmaster.")
R("horned_devil", "Horned Devil", "I", "red", "yellow", "Rare", (25, 25), "fiend",
  "1:weapon_attack,fire_bolt 5:extra_attack 9:fireball 13:barbed_sting", ["magic_resistance", "flyby"],
  "devils_sight", kit="armed", arms=["trident"], names="fiend",
  desc="A winged devil general with a searing fork and a tail that leaves wounds that won't close.")
R("erinyes", "Erinyes", "I", "magenta", "yellow", "Rare", (25, 25), "angel",
  "1:weapon_attack,hellfire_chains 5:extra_attack 9:hunters_mark 13:valiant_strike", ["magic_resistance", "flyby"],
  "devils_sight", kit="full", arms=["longsword", "plate"], names="fiend",
  desc="A fallen angel turned devil, hunting oathbreakers with sword and rope.")
R("barlgura", "Barlgura", "B", "red", "white", "Common", (21, 25), "brute",
  "1:bite,slam 5:pounce 9:rage 13:rend", ["blood_frenzy", "charge"], "brute", names="fiend",
  desc="An ape-like demon that leaps from the shadows in a rage.")
R("vrock", "Vrock", "V", "green", "yellow", "Uncommon", (24, 25), "bird",
  "1:rend,spore_puff 5:stunning_screech 9:wing_buffet 13:fetid_cloud", ["magic_resistance", "flyby"], "stench",
  names="fiend", desc="A vulture demon that dances in circles and screeches until bones rattle.")
R("chasme", "Chasme", "x", "magenta", "green", "Uncommon", (22, 25), "moth",
  "1:blood_drain,quick_strike 5:lullaby 9:vampiric_bite 13:rend", ["magic_resistance", "web_walker"], "flyby",
  names="fiend", desc="A demon fly with a droning buzz that puts its prey to sleep.")
R("hezrou", "Hezrou", "F", "green", "yellow", "Uncommon", (25, 25), "toad",
  "1:bite,claw 5:rend 9:pounce 13:fetid_cloud", ["stench", "magic_resistance"], "brute", names="fiend",
  desc="A toad-demon whose stench alone makes strong warriors retch.")
R("glabrezu", "Glabrezu", "G", "red", "magenta", "Rare", (24, 25), "crab",
  "1:constrict,slam 5:charm 9:rend 13:power_word_stun", ["magic_resistance", "telepathic"], "brute",
  names="fiend", desc="A four-armed demon with pincers, who grants wishes and collects the price.")
R("yochlol", "Yochlol", "Y", "magenta", "white", "Rare", (24, 25), "blob",
  "1:acidic_touch,web 5:charm 9:acid_spit 13:mind_blast", ["web_walker", "magic_resistance"], "amorphous",
  names="drow", desc="A handmaiden of the spider goddess, half shapeless sludge and half beautiful drow.")
R("nalfeshnee", "Nalfeshnee", "N", "magenta", "yellow", "Rare", (25, 25), "horned",
  "1:bite,rend 5:keening_wail 9:frightful_presence 13:twin_slam", ["magic_resistance", "menacing"], "brute",
  names="fiend", desc="A boar-headed demon judge, gloating over the souls it weighs.")
R("mezzoloth", "Mezzoloth", "m", "cyan", "white", "Common", (21, 25), "mantis",
  "1:weapon_attack,claw 5:extra_attack 9:stinking_cloud 13:rend", ["magic_resistance", "sure_footed"], "brute",
  kit="armed", arms=["trident"], names="fiend", desc="An insect-like yugoloth mercenary, sold to the highest bidder.")
R("nycaloth", "Nycaloth", "M", "green", "yellow", "Rare", (24, 25), "devil",
  "1:weapon_attack,blur 5:extra_attack 9:reckless_attack 13:valiant_strike", ["magic_resistance", "flyby"],
  "blink", kit="armed", arms=["greataxe"], names="fiend", desc="A winged yugoloth commander with a mercurial axe.")
R("arcanaloth", "Arcanaloth", "a", "magenta", "cyan", "Rare", (25, 25), "robed",
  "1:necrotic_ray,magic_missile 5:siphon_magic 9:lightning_bolt 13:finger_of_death", ["magic_resistance", "spellsurge"],
  "telepathic", kit="full", arms=["arcane_wand"], names="fiend",
  desc="A jackal-headed yugoloth scholar who keeps contracts for souls.")
R("succubus", "Succubus", "S", "magenta", "red", "Common", (21, 25), "angel",
  "1:psychic_needle,charm 5:dream_eat 9:dazzling_trick 13:hypnotic_pattern", ["magic_resistance", "flyby"],
  "blink", names="fiend", desc="A fiend of temptation who wears a beautiful face and drains the soul with a kiss.")
R("incubus", "Incubus", "S", "red", "magenta", "Common", (21, 25), "angel",
  "1:psychic_needle,lullaby 5:nightmare 9:dream_eat 13:charm", ["magic_resistance", "flyby"], "blink",
  names="fiend", desc="A fiend of dreams who visits sleepers and leaves them hollow.")
R("rakshasa", "Rakshasa", "R", "yellow", "red", "Very Rare", (25, 25), "fox",
  "1:claw,nightmare 5:charm 9:lightning_bolt 13:hold", ["magic_resistance", "spell_mirror"], "sovereign",
  names="fiend", desc="A tiger-headed fiend of luxury and cruelty that ordinary magic barely touches.")
R("oni", "Oni", "O", "blue", "red", "Uncommon", (24, 25), "brute",
  "1:weapon_attack,claw 5:extra_attack 9:blur 13:hold", ["regeneration", "magic_resistance"], "brute",
  kit="armed", arms=["glaive"], names="giant", desc="An ogre-mage that walks in disguise and eats children.")
R("aboleth", "Aboleth", "A", "cyan", "magenta", "Rare", (25, 25), "tentacle",
  "1:constrict,psychic_needle 5:charm 9:mind_blast 13:dream_eat", ["telepathic", "regeneration"], "sovereign",
  names="dark", desc="An ancient fish-thing from before the gods, dreaming in a black lake.")
R("behir", "Behir", "W", "blue", "cyan", "Rare", (24, 25), "serpent",
  "1:bite,constrict 5:lightning_breath 9:devour 13:storm_lash", ["sure_footed", "static_body"], "swallow",
  desc="A many-legged blue serpent that breathes lightning and swallows dragons' eggs whole.")
R("purple_worm", "Purple Worm", "W", "magenta", "yellow", "Very Rare", (25, 25), "worm",
  "1:bite,barbed_sting 5:devour 9:earth_tremor 13:boulder_crash", ["siege_monster", "thick_hide"], "swallow",
  desc="A worm big enough to swallow a horse, tunnelling through solid rock.")
R("dao", "Dao", "J", "yellow", "white", "Rare", (24, 25), "djinn",
  "1:slam,earth_tremor 5:stone_toss 9:boulder_crash 13:harden", ["stone_skin", "magic_resistance"], "siege_monster",
  names="fiend", desc="A greedy genie of the Elemental Plane of Earth, rich in gems and slaves.")
R("vampire", "Vampire", "V", "red", "white", "Very Rare", (24, 25), "vampire",
  "1:vampiric_bite,claw 5:charm 9:blur 13:umbral_strike", ["vampiric", "regeneration"], "consume_life",
  names="dark", evo=("vampire_umbral_lord", 19), desc="An undying noble of the night, hungry and charming.")
R("death_knight_aspirant", "Death Knight Aspirant", "K", "white", "red", "Rare", (24, 25), "armor",
  "1:weapon_attack,fireball 5:extra_attack 9:cause_fear 13:grave_smite", ["magic_resistance", "menacing"],
  "undead_fortitude", kit="full", arms=["longsword", "plate"], names="dark", evo=("death_knight", 19),
  desc="A fallen paladin on the road to damnation, its oath turned to ash.")
R("iron_golem", "Iron Golem", "F", "white", "cyan", "Very Rare", (25, 25), "golem",
  "1:slam,poison_breath 5:twin_slam 9:fire_bolt 13:boulder_crash", ["magic_resistance", "stone_skin"], "overclock",
  desc="A towering iron construct that breathes poison and heals in fire.")
R("cultist_hierophant", "Cultist Hierophant", "P", "yellow", "magenta", "Rare", (24, 25), "priest",
  "1:weapon_attack 5:extra_attack", ["stalwart", "radiant_aura"], "martyr",
  arms=["holy_symbol", "breastplate"], schools=['light', 'cult_flame', 'cult_hex'],
  desc="The high priest of a cult, radiant with a terrible god's favour.")
R("archpriest", "Archpriest", "P", "yellow", "white", "Rare", (25, 25), "priest",
  "1:weapon_attack 3:cure_wounds 13:lay_on_hands", ["radiant_aura", "stalwart"], "wellspring",
  arms=["holy_symbol", "chain_mail"], field="healer", schools=['life', 'light', 'war', 'grave_domain', 'tempest'],
  desc="A great priest whose holy word strikes the wicked senseless.")
R("spy_master", "Spy Master", "P", "white", "magenta", "Rare", (24, 25), "rogue",
  "1:weapon_attack,soot_cloud 5:extra_attack 9:stunning_strike 13:dodge", ["opportunist", "nimble_escape"],
  "lucky", arms=["rapier"], field="lockpick", desc="The spider at the centre of a web of whispers.")
R("bandit_crime_lord", "Bandit Crime Lord", "P", "yellow", "red", "Rare", (24, 25), "rogue",
  "1:weapon_attack,venom_fang 5:extra_attack 9:dodge 13:blade_flurry", ["opportunist", "sticky_fingers"],
  "nimble_escape", arms=["scimitar", "studded_leather"], field="lockpick",
  desc="The boss of every bandit in the Undervault, and it has the gold to prove it.")

# =========================================================== past floor 25: the mightiest (rare in the wild)
R("adult_red_dragon", "Adult Red Dragon", "D", "red", "yellow", "Very Rare", (26, 99), "wyrm",
  "1:bite,fire_breath 4:rend 8:wing_buffet 12:frightful_presence 16:fireball", ["dragons_hoard", "heated_body"],
  "menacing", names="dragon", evo=("ancient_red_dragon", {"item": "eternal_flame"}),
  desc="A red dragon in its terrible prime, lord of mountains of gold.")
R("adult_black_dragon", "Adult Black Dragon", "D", "blue", "green", "Very Rare", (26, 99), "wyrm",
  "1:bite,acid_breath 4:rend 8:wing_buffet 12:frightful_presence 16:soot_cloud", ["dragons_hoard", "sure_footed"],
  "menacing", names="dragon", desc="A black dragon of the drowned dark, cruel beyond measure.")
R("adult_blue_dragon", "Adult Blue Dragon", "D", "cyan", "blue", "Very Rare", (26, 99), "wyrm",
  "1:bite,lightning_breath 4:rend 8:wing_buffet 12:frightful_presence", ["dragons_hoard", "static_body"],
  "menacing", names="dragon", desc="A blue dragon, vain and territorial, crackling with lightning.")
R("adult_green_dragon", "Adult Green Dragon", "D", "green", "yellow", "Very Rare", (26, 99), "wyrm",
  "1:bite,poison_breath 4:rend 8:charm 12:frightful_presence", ["dragons_hoard", "poison_skin"], "menacing",
  names="dragon", desc="A green dragon, a liar and a schemer, breathing poison.")
R("adult_white_dragon", "Adult White Dragon", "D", "white", "cyan", "Very Rare", (26, 99), "wyrm",
  "1:bite,frost_breath 4:rend 8:wing_buffet 12:frightful_presence", ["dragons_hoard", "chilling_aura"],
  "menacing", names="dragon", desc="A white dragon, the most bestial of its kind, breathing ice.")
R("ancient_red_dragon", "Ancient Red Dragon", "D", "red", "magenta", "Legendary", (26, 99), "wyrm",
  "1:bite,fire_breath 4:rend 8:frightful_presence 12:fireball 16:wing_buffet", ["dragons_hoard", "heated_body"],
  "sovereign", names="dragon", desc="The greatest of the chromatic dragons, a living volcano with a mind.")
R("dracolich", "Dracolich", "D", "white", "green", "Legendary", (26, 99), "wyrm",
  "1:bite,necrotic_breath 4:rend 8:frightful_presence 12:finger_of_death", ["magic_resistance", "undead_fortitude"],
  "menacing", names="dragon", desc="A dragon that refused death, its soul hidden in a gem.")
R("marilith", "Marilith", "M", "red", "yellow", "Very Rare", (26, 99), "naga",
  "1:blade_flurry,constrict 4:weapon_attack 8:extra_attack 12:valiant_strike", ["magic_resistance", "opportunist"],
  "savage", kit="armed", arms=["longsword"], names="fiend",
  desc="A six-armed serpent demon general, a whirlwind of swords.")
R("goristro", "Goristro", "M", "magenta", "red", "Very Rare", (26, 99), "horned",
  "1:gore,slam 4:reckless_attack 8:earth_tremor 12:boulder_crash",
  ["siege_monster", "charge"], "brute", names="fiend", desc="A colossal bull-demon, a living siege engine.")
R("balor", "Balor", "B", "red", "yellow", "Legendary", (26, 99), "fiend",
  "1:weapon_attack,fire_breath 4:extra_attack 8:hellfire_chains 12:fireball 16:frightful_presence",
  ["heated_body", "death_burst"], "magic_resistance", kit="armed", arms=["longsword"], names="fiend",
  desc="A demon of flame and shadow with a whip and a sword of lightning. When it dies, it explodes.")
R("ice_devil", "Ice Devil", "I", "cyan", "white", "Very Rare", (26, 99), "mantis",
  "1:weapon_attack,ray_of_frost 4:extra_attack 8:frost_breath 12:slow_spell", ["chilling_aura", "magic_resistance"],
  "devils_sight", kit="armed", arms=["spear"], names="fiend", desc="An insectile devil of the frozen hells.")
R("pit_fiend", "Pit Fiend", "I", "red", "magenta", "Legendary", (26, 99), "fiend",
  "1:bite,fireball 4:weapon_attack 8:frightful_presence 12:hellfire_chains 16:finger_of_death", ["menacing", "magic_resistance"], "devils_sight",
  kit="armed", arms=["mace"], names="fiend", desc="A general of Hell, wreathed in fear and fire.")
R("ultroloth", "Ultroloth", "u", "white", "magenta", "Very Rare", (26, 99), "eye",
  "1:hypnotic_pattern,eldritch_blast 4:dispel 8:fireball 12:finger_of_death", ["magic_resistance", "spell_mirror"],
  "telepathic", names="fiend", desc="A grey, featureless yugoloth lord whose eyes swirl with hypnotic colour.")
R("lich", "Lich", "L", "white", "magenta", "Legendary", (26, 99), "lich",
  "1:eldritch_blast,paralyzing_claw 4:fireball 8:finger_of_death 12:disintegrate 16:power_word_stun",
  ["magic_resistance", "reassemble"], "spellsurge", names="dark",
  desc="A wizard who traded death for eternity, its soul locked in a phylactery.")
R("demilich", "Demilich", "L", "yellow", "magenta", "Legendary", (26, 99), "candle",
  "1:necrotic_ray,keening_wail 4:blur 8:finger_of_death 12:dream_eat", ["incorporeal", "reassemble"], "sovereign",
  names="dark", desc="All that remains of a lich: a jewelled skull with a soul-stealing howl.")
R("death_knight", "Death Knight", "K", "red", "white", "Very Rare", (26, 99), "armor",
  "1:weapon_attack,fireball 4:extra_attack 8:cause_fear 12:grave_smite 16:valiant_strike",
  ["magic_resistance", "menacing"], "undead_fortitude", kit="full", arms=["longsword", "plate", "shield"],
  names="dark", desc="A paladin cursed to unlife, commanding the dead with hellfire and steel.")
R("vampire_umbral_lord", "Vampire Umbral Lord", "V", "magenta", "red", "Very Rare", (26, 99), "vampire",
  "1:vampiric_bite,umbral_strike 4:charm 8:blur 12:vampiric_touch", ["vampiric", "shadowmeld"], "consume_life",
  names="dark", desc="An ancient vampire that has become one with the dark between stars.")
R("mummy_lord", "Mummy Lord", "M", "yellow", "red", "Very Rare", (26, 99), "mummy",
  "1:rotting_touch,cause_fear 4:hold 8:rot_spores 12:finger_of_death", ["undead_fortitude", "magic_resistance"],
  "menacing", names="dark", desc="A god-king preserved in its tomb, its curse undimmed by centuries.")
R("salamander_inferno_master", "Salamander Inferno Master", "S", "red", "yellow", "Very Rare", (26, 99), "serpent",
  "1:weapon_attack,fireball 4:extra_attack 8:fire_breath 12:constrict", ["heated_body", "magic_resistance"],
  "luminous", kit="armed", arms=["trident"], name="Inferno Master", desc="A salamander warlord of the Plane of Fire.")
R("blob_of_annihilation", "Blob of Annihilation", "J", "magenta", "white", "Legendary", (26, 99), "blob",
  "1:engulf,acidic_touch 4:devour 8:earth_tremor 12:disintegrate", ["amorphous", "regeneration"], "sovereign",
  desc="A titanic ooze from the Far Realm that unmakes whatever it touches.")

# =========================================================== guardians of floor 25 and the deep
R("g_lich", "Lich", "L", "white", "magenta", "Legendary", None, "lich",
  "1:eldritch_blast,paralyzing_claw 4:fireball 8:finger_of_death 12:disintegrate", ["magic_resistance", "reassemble"],
  "spellsurge", boss=True, guard_hp=0.95, names="dark", minions=["wraith|banshee", "flameskull|wraith", "death_knight_aspirant|bone_naga"],
  desc="The Lich at the bottom of the Undervault, who built the dungeon to keep the world out.")
R("g_vampire", "Vampire", "V", "red", "white", "Legendary", None, "vampire",
  "1:vampiric_bite,claw 5:charm 9:blur 13:umbral_strike", ["vampiric", "regeneration"], "consume_life",
  boss=True, guard_hp=1.55, names="dark", minions=["vampire_spawn", "vampire_nightbringer|vampire_spawn", "swarm_of_bats|vampire_familiar"],
  desc="The vampire lord of the deep halls, holding court among its spawn.")
R("g_mummy_lord", "Mummy Lord", "M", "yellow", "red", "Legendary", None, "mummy",
  "1:rotting_touch,cause_fear 4:hold 8:rot_spores 12:finger_of_death", ["undead_fortitude", "magic_resistance"],
  "menacing", boss=True, guard_hp=1.71, names="dark", minions=["mummy", "mummy|wight", "haunting_revenant|graveyard_revenant"],
  desc="A god-king entombed at the bottom of the world, whose curse made the Abyssal Deep.")
R("g_adult_red_dragon", "Adult Red Dragon", "D", "red", "yellow", "Legendary", None, "wyrm",
  "1:bite,fire_breath 4:rend 8:wing_buffet 12:frightful_presence 16:fireball", ["dragons_hoard", "heated_body"], "menacing",
  boss=True, guard_hp=0.46, names="dragon", minions=["red_dragon_wyrmling|young_red_dragon", "hell_hound|salamander", "fire_elemental|salamander"],
  desc="A red dragon asleep on the treasure of a hundred dead delvers.")
R("g_adult_black_dragon", "Adult Black Dragon", "D", "blue", "green", "Legendary", None, "wyrm",
  "1:bite,acid_breath 4:rend 8:wing_buffet 12:frightful_presence", ["dragons_hoard", "sure_footed"], "menacing",
  boss=True, guard_hp=0.66, names="dragon", minions=["young_black_dragon|black_dragon_wyrmling", "chuul|lacedon_ghoul", "water_weird|chuul"],
  desc="A black dragon in a drowned cavern, poisoning the water for fun.")
R("g_death_knight", "Death Knight", "K", "red", "white", "Legendary", None, "armor",
  "1:weapon_attack,fireball 4:extra_attack 8:cause_fear 12:grave_smite", ["magic_resistance", "menacing"], "undead_fortitude",
  boss=True, guard_hp=0.55, names="dark", kit="full", arms=["longsword", "plate", "shield"], minions=["death_knight_aspirant|wight", "nightmare", "wraith|ghost"],
  desc="A cursed paladin riding a nightmare at the head of its dead legion.")
R("g_balor", "Balor", "B", "red", "yellow", "Legendary", None, "fiend",
  "1:weapon_attack,fire_breath 4:extra_attack 8:hellfire_chains 12:fireball", ["heated_body", "death_burst"], "magic_resistance",
  boss=True, guard_hp=0.26, names="fiend", kit="armed", arms=["longsword"], minions=["vrock|hezrou", "glabrezu|nalfeshnee", "barlgura|chasme"],
  desc="A demon lord's general, wreathed in fire, with a horde behind it.")
R("g_pit_fiend", "Pit Fiend", "I", "red", "magenta", "Legendary", None, "fiend",
  "1:bite,fireball 4:weapon_attack 8:frightful_presence 12:hellfire_chains", ["menacing", "magic_resistance"], "devils_sight",
  boss=True, guard_hp=0.32, names="fiend", kit="armed", arms=["mace"], minions=["erinyes|horned_devil", "barbed_devil|kyton", "bone_devil"],
  desc="A general of Hell holding a fortress in the deep, with its legions.")
R("g_marilith", "Marilith", "M", "red", "yellow", "Legendary", None, "naga",
  "1:blade_flurry,constrict 4:weapon_attack 8:extra_attack 12:valiant_strike", ["magic_resistance", "opportunist"], "savage",
  boss=True, guard_hp=0.65, names="fiend", kit="armed", arms=["longsword"], minions=["chasme|vrock", "yochlol|barlgura", "succubus|incubus"],
  desc="A six-armed demon general whose blades never stop.")
R("g_vampire_umbral_lord", "Vampire Umbral Lord", "V", "magenta", "red", "Legendary", None, "vampire",
  "1:vampiric_bite,umbral_strike 4:charm 8:blur 12:vampiric_touch", ["vampiric", "shadowmeld"], "consume_life",
  boss=True, guard_hp=2.6, names="dark", minions=["vampire_nightbringer", "vampire|vampire_spawn", "shadow_demon|wraith"],
  desc="An ancient vampire that rules the dark between the deep floors.")
R("g_dracolich", "Dracolich", "D", "white", "green", "Legendary", None, "wyrm",
  "1:bite,necrotic_breath 4:rend 8:frightful_presence 12:finger_of_death", ["magic_resistance", "undead_fortitude"], "menacing",
  boss=True, guard_hp=0.53, names="dragon", minions=["wraith|banshee", "death_knight_aspirant", "flameskull|ghost"],
  desc="A dead dragon bound to unlife by a cult of the dragon.")
R("g_demilich", "Demilich", "L", "yellow", "magenta", "Legendary", None, "candle",
  "1:necrotic_ray,keening_wail 4:blur 8:finger_of_death 12:dream_eat", ["incorporeal", "reassemble"], "sovereign",
  boss=True, guard_hp=0.8, names="dark", minions=["flameskull|wraith", "banshee|ghost", "bone_naga|spirit_naga"],
  desc="A jewelled skull in a vault of traps, all that remains of a great lich.")
R("g_purple_worm", "Purple Worm", "W", "magenta", "yellow", "Legendary", None, "worm",
  "1:bite,barbed_sting 5:devour 9:earth_tremor 13:boulder_crash", ["siege_monster", "thick_hide"], "brute",
  boss=True, guard_hp=0.32, minions=["bulette|xorn", "earth_elemental|bulette", "xorn"],
  desc="A worm that has eaten its way through the bottom of the world.")
R("g_blob", "Blob of Annihilation", "J", "magenta", "white", "Legendary", None, "blob",
  "1:engulf,acidic_touch 4:devour 8:earth_tremor 12:disintegrate", ["amorphous", "regeneration"], "sovereign",
  boss=True, guard_hp=0.25, minions=["black_pudding|gelatinous_cube", "ochre_jelly|black_pudding", "gibbering_mouther|gelatinous_cube"],
  desc="The thing at the very bottom: a hunger from beyond the stars.")
R("g_ancient_red_dragon", "Ancient Red Dragon", "D", "red", "magenta", "Legendary", None, "wyrm",
  "1:bite,fire_breath 4:rend 8:frightful_presence 12:fireball", ["dragons_hoard", "heated_body"], "menacing",
  boss=True, guard_hp=0.18, names="dragon", minions=["young_red_dragon", "adult_red_dragon|fire_elemental", "salamander_inferno_master|hell_hound"],
  desc="The oldest dragon in the Undervault, sleeping on the hoard of an empire.")


# =========================================================== THE SIGNATURE CREATURES
# Beholders, mind flayers, the gith, yuan-ti, kuo-toa and slaadi, with the druid and a few strays, placed
# through the zones by challenge rating (most of them in and around the Underdark).
ARCANE = ["pyromancy", "cryomancy", "storm", "necromancy", "venom", "dream", "ward", "transmutation"]

R("slaad_tadpole", "Slaad Tadpole", "s", "red", "green", "Common", (2, 5), "slaad",
  "1:bite,wriggle 5:quick_strike 9:venom_fang", ["swift", "regeneration"], "skittish", evo=("red_slaad", 12),
  desc="A wriggling thing hatched from a slaad's egg, hungry and fast. Something big will grow out of it.")
R("blink_dog", "Blink Dog", "d", "yellow", "cyan", "Uncommon", (2, 5), "dog",
  "1:bite,quick_strike 5:phase_strike 9:dodge 13:pounce", ["blink", "pack_tactics"], "skittish", field="keen_nose",
  desc="A dog that blinks out of the air beside you, bites, and blinks away again.")
R("kuo_toa", "Kuo-toa", "f", "cyan", "green", "Common", (3, 6), "fishfolk",
  "1:weapon_attack,entangle 5:quick_strike 9:shield_bash", ["adhesive", "sure_footed"], "pack_tactics",
  kit="full", arms=["spear", "shield"], evo=("kuo_toa_whip", {"level": 7, "alt": ["kuo_toa_monitor"]}),
  desc="A fish-man of the underground seas, quite mad, with a sticky net and a spear.")
R("carrion_crawler", "Carrion Crawler", "c", "green", "yellow", "Common", (7, 10), "crawler",
  "1:bite,paralyzing_claw 5:constrict 9:rend", ["keen_senses", "opportunist"], "adhesive", field="scavenger",
  desc="A huge scavenging worm whose face-tentacles paralyse whatever it means to eat.")
R("kuo_toa_whip", "Kuo-toa Whip", "f", "blue", "cyan", "Uncommon", (7, 10), "fishfolk",
  "1:weapon_attack,vile_slime 5:hold 9:bless", ["adhesive", "stalwart"], "binding_aura", kit="full",
  arms=["pike"], schools=["tempest"], evo=("kuo_toa_archpriest", 16),
  desc="A kuo-toa priest of the sea mother, who believes so hard that its god answers.")
R("druid", "Druid", "p", "green", "yellow", "Uncommon", (7, 10), "druid",
  "1:weapon_attack 5:cure_wounds 9:barkskin", ["verdant_mend", "spellsurge"], "wellspring", field="herbalist",
  arms=["quarterstaff", "hide"], schools=["moon", "thorn", "spores", "druid_storm"],
  desc="A keeper of the deep groves, where mushrooms grow taller than trees.")
R("yuan_ti_infiltrator", "Yuan-ti Infiltrator", "n", "green", "yellow", "Uncommon", (8, 10), "naga",
  "1:weapon_attack,poison_spray 5:charm 9:venom_fang", ["magic_resistance", "poison_skin"], "shapechanger",
  names="dark", arms=["scimitar"], evo=("yuan_ti_malison", 11),
  desc="A serpent-blooded spy who passes for human, until it smiles.")
R("spectator", "Spectator", "e", "magenta", "yellow", "Rare", (9, 10), "beholder",
  "1:bite,eye_ray 5:hold 9:telekinetic_thrust 13:rotting_gaze", ["all_seeing", "telepathic"], "spell_mirror",
  field="treasure_sense", desc="A lesser beholder bound to guard a treasure, forever. It is very bored.")
R("displacer_beast", "Displacer Beast", "D", "magenta", "blue", "Uncommon", (11, 14), "panther",
  "1:rend,blur 5:pounce 9:phase_strike 13:blade_flurry", ["blink", "pack_tactics"], "opportunist",
  desc="A six-legged panther that is never quite where it seems to be.")
R("kuo_toa_monitor", "Kuo-toa Monitor", "f", "green", "white", "Common", (11, 14), "fishfolk",
  "1:quick_strike,claw 5:stunning_strike 9:blade_flurry 13:dodge", ["adhesive", "swift"], "stalwart",
  desc="A kuo-toa trained to keep its kin in line, with bare hands and a bone whip.")
R("yuan_ti_malison", "Yuan-ti Malison (Type 1)", "n", "green", "magenta", "Uncommon", (12, 15), "naga",
  "1:bite,poison_spray 5:charm 9:venom_fang 13:constrict", ["magic_resistance", "poison_skin"], "adaptive",
  names="dark", evo=("yuan_ti_abomination", 17), name="Yuan-ti Malison", desc="A yuan-ti more serpent than human, and proud of it.")
R("shambling_mound", "Shambling Mound", "M", "green", "yellow", "Uncommon", (12, 15), "mound",
  "1:slam,vine_lash 5:engulf 9:constrict 13:twin_slam", ["photosynth", "static_body"], "swallow",
  desc="A heap of rotting vines that lightning only makes stronger.")
R("githzerai_monk", "Githzerai Monk", "g", "yellow", "white", "Uncommon", (13, 15), "knight",
  "1:psychic_needle,quick_strike 5:dodge 9:stunning_strike 13:telekinetic_thrust", ["telepathic", "swift"],
  "sure_footed", names="gith", kit="trinket", evo=("githzerai_zerth", 16),
  desc="A githzerai of the monasteries of Limbo, whose mind is a closed fist.")
R("red_slaad", "Red Slaad", "S", "red", "yellow", "Rare", (14, 15), "slaad",
  "1:claw,bite 5:venom_fang 9:rend 13:pounce", ["regeneration", "magic_resistance"], "savage",
  evo=("blue_slaad", 17), desc="A toad-thing of chaos that lays its eggs in whatever it claws.")
R("intellect_devourer", "Intellect Devourer", "i", "magenta", "white", "Common", (16, 18), "brain",
  "1:claw,psychic_needle 5:dodge 9:soul_swap 13:mind_blast", ["telepathic", "false_appearance"], "mind_shield",
  desc="A brain on legs. It eats a mind, then wears the body.")
R("umber_hulk", "Umber Hulk", "U", "yellow", "red", "Uncommon", (16, 19), "hulk",
  "1:rend,claw 5:maddening_gibber 9:earth_tremor 13:twin_slam", ["gibbering", "siege_monster"], "brute",
  desc="It bursts through the wall, and one look into its eyes leaves you not knowing where you are.")
R("githyanki_warrior", "Githyanki Warrior", "g", "yellow", "red", "Uncommon", (16, 19), "knight",
  "1:weapon_attack,psychic_needle 5:extra_attack 9:phase_strike 13:telekinetic_thrust", ["stalwart", "telepathic"],
  "savage", names="gith", kit="full", arms=["greatsword", "half_plate"], evo=("githyanki_knight", 19),
  desc="A raider from the Astral Sea, who hates the mind flayers more than it hates you.")
R("beholder_zombie", "Beholder Zombie", "e", "green", "white", "Uncommon", (17, 20), "beholder",
  "1:bite,eye_ray 5:rotting_gaze 9:necrotic_ray", ["all_seeing", "undead_fortitude"], "death_burst",
  desc="A dead beholder, raised as a slave. Its eyes still fire, mostly at random.")
R("mind_flayer", "Mind Flayer", "M", "magenta", "cyan", "Rare", (18, 20), "illithid",
  "1:constrict,psychic_needle 5:mind_blast 9:charm 13:devour", ["telepathic", "magic_resistance"], "consume_life",
  names="illithid", evo=("mind_flayer_arcanist", 19),
  desc="An illithid: it stuns you with its mind, then eats your brain with its tentacles.")
R("kuo_toa_archpriest", "Kuo-toa Archpriest", "F", "cyan", "yellow", "Rare", (18, 20), "fishfolk",
  "1:weapon_attack 5:hold 9:bless", ["adhesive", "spellsurge"], "binding_aura", kit="full", arms=["pike"],
  schools=["tempest"], desc="The high priest of the sea mother, whose faith has made a god real.")
R("githzerai_zerth", "Githzerai Zerth", "g", "cyan", "white", "Rare", (18, 20), "knight",
  "1:psychic_needle,quick_strike 5:stunning_strike 9:blur 13:mind_blast", ["telepathic", "swift"], "spell_mirror",
  names="gith", evo=("githzerai_psion", 22), desc="A githzerai master who has made its body a weapon of the mind.")
R("yuan_ti_abomination", "Yuan-ti Abomination", "N", "green", "red", "Rare", (19, 20), "naga",
  "1:bite,constrict 5:poison_spray 9:cause_fear 13:venom_fang 17:stinking_cloud", ["magic_resistance", "brute"],
  "poison_skin", names="dark", desc="The highest caste of the yuan-ti: a giant serpent with a cruel mind.")
R("blue_slaad", "Blue Slaad", "S", "blue", "cyan", "Rare", (19, 20), "slaad",
  "1:claw,bite 5:rend 9:pounce 13:blade_flurry", ["regeneration", "magic_resistance"], "brute",
  evo=("green_slaad", 21), desc="A slaad whose claws infect you with chaos: you might hatch one yourself.")
R("githyanki_knight", "Githyanki Knight", "G", "red", "yellow", "Uncommon", (22, 25), "knight",
  "1:weapon_attack,psychic_needle 5:extra_attack 9:phase_strike 13:telekinetic_thrust 17:power_word_stun",
  ["stalwart", "savage"], "telepathic", names="gith", kit="full", arms=["greatsword", "plate"],
  titles=["Kith'rak", "Sarth"], evo=("githyanki_dracomancer", {"item": "eternal_flame"}),
  desc="A champion of the lich-queen, with a silver sword that can cut a soul from its body.")
R("green_slaad", "Green Slaad", "S", "green", "yellow", "Uncommon", (22, 25), "slaad",
  "1:claw,fire_bolt 5:blur 9:fireball 13:rend", ["regeneration", "magic_resistance"], "spellsurge",
  evo=("gray_slaad", 23), desc="A slaad that can cast spells, and change its shape to hide among people.")
R("gray_slaad", "Gray Slaad", "S", "white", "magenta", "Rare", (23, 25), "slaad",
  "1:weapon_attack,claw 5:blur 9:phase_strike 13:fireball", ["regeneration", "magic_resistance"], "blink",
  kit="armed", arms=["greatsword"], evo=("death_slaad", 24), desc="The executioner of the slaad lords.")
R("mind_flayer_arcanist", "Mind Flayer Arcanist", "M", "cyan", "magenta", "Rare", (24, 25), "illithid",
  "1:constrict,psychic_needle 5:mind_blast 9:devour", ["telepathic", "spellsurge"], "magic_resistance",
  names="illithid", schools=["dream", "necromancy", "ward"],
  desc="A mind flayer that has studied wizardry, as if it needed more ways to hurt you.")
R("githzerai_psion", "Githzerai Psion", "G", "white", "cyan", "Very Rare", (24, 25), "knight",
  "1:psychic_needle 5:telekinetic_thrust 9:mind_blast 13:power_word_stun 17:soul_swap",
  ["telepathic", "magic_resistance"], "spell_mirror", names="gith",
  desc="A githzerai sage who can unmake a foe's mind with a thought.")
R("beholder", "Beholder", "E", "magenta", "yellow", "Very Rare", (24, 25), "beholder",
  "1:bite,eye_ray 5:telekinetic_thrust 9:petrify_gaze 13:disintegrate 17:rotting_gaze",
  ["all_seeing", "spell_mirror"], "menacing", names="dark",
  desc="A floating eye-tyrant, sure it is the only being that matters, firing rays from its stalks.")
R("death_slaad", "Death Slaad", "S", "magenta", "red", "Very Rare", (25, 25), "slaad",
  "1:weapon_attack,claw 5:necrotic_ray 9:fireball 13:cause_fear", ["regeneration", "magic_resistance"], "menacing",
  kit="armed", arms=["greatsword"], desc="A slaad lord's assassin, cold and cruel where its kin are wild.")
R("death_tyrant", "Death Tyrant", "E", "white", "green", "Very Rare", (26, 99), "beholder",
  "1:bite,eye_ray 5:necrotic_ray 9:petrify_gaze 13:finger_of_death 17:disintegrate",
  ["all_seeing", "undead_fortitude"], "menacing", names="dark",
  desc="A beholder that would not stop being a tyrant just because it died.")
R("githyanki_dracomancer", "Githyanki Dracomancer", "G", "red", "magenta", "Very Rare", (26, 99), "knight",
  "1:weapon_attack,fire_breath 5:extra_attack 9:phase_strike 13:telekinetic_thrust", ["stalwart", "savage"],
  "menacing", names="gith", kit="full", arms=["greatsword", "plate"],
  desc="A githyanki who rides red dragons into battle, and breathes their fire.")

# guardians: a beholder on floor 20; a death tyrant among the deep guardians
R("g_beholder", "Beholder", "E", "magenta", "yellow", "Legendary", None, "beholder",
  "1:bite,eye_ray 5:telekinetic_thrust 9:petrify_gaze 13:disintegrate", ["all_seeing", "spell_mirror"], "menacing",
  boss=True, guard_hp=2.2, names="dark", minions=["spectator", "beholder_zombie|intellect_devourer", "spectator|umber_hulk"],
  desc="An eye tyrant in its lair, where every tunnel was carved by its own disintegration ray.")
R("g_death_tyrant", "Death Tyrant", "E", "white", "green", "Legendary", None, "beholder",
  "1:bite,eye_ray 5:necrotic_ray 9:petrify_gaze 13:finger_of_death", ["all_seeing", "undead_fortitude"], "menacing",
  boss=True, guard_hp=3.0, names="dark", minions=["beholder_zombie", "beholder_zombie|wraith", "spectator|mind_flayer"],
  desc="A beholder that refused to stay dead, ruling a lair of undying eyes.")
