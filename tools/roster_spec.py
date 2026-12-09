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
R("giant_rat", "Giant Rat", "r", "white", "yellow", "Common", (1, 4), "rat",
  "1:bite,quick_strike 4:dodge 7:venom_fang 11:rend", ["pack_tactics", "keen_senses"], "sticky_fingers",
  field="keen_nose", wild=["pilfer"],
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
R("giant_centipede", "Giant Centipede", "c", "yellow", "red", "Common", (1, 4), "bug",
  "1:bite,venom_fang 5:wriggle 9:barbed_sting 13:rend", ["poison_skin", "sure_footed"], "web_walker",
  desc="A hundred legs and one bad temper. Its bite numbs, then burns.")
R("giant_fire_beetle", "Giant Fire Beetle", "B", "red", "yellow", "Common", (1, 3), "beetle",
  "1:bite 4:harden 7:ember_spit 11:ignite", ["luminous", "thick_hide"], "heated_body",
  field="light", desc="Two glands on its back glow like coals. Miners keep them as lanterns.")
R("giant_wolf_spider", "Giant Wolf Spider", "s", "white", "yellow", "Common", (1, 5), "spider",
  "1:bite,venom_fang 5:pounce 9:web 13:rend", ["web_walker", "swift"], "opportunist",
  desc="It spins no web. It runs you down instead.")
R("giant_lizard", "Giant Lizard", "l", "green", "yellow", "Common", (2, 5), "lizard",
  "1:bite 4:harden 8:tail_sweep 12:rend", ["sure_footed", "thick_hide"], "regeneration",
  desc="Slow to anger and slower to let go. Duergar ride them up the cave walls.")
R("giant_weasel", "Giant Weasel", "w", "white", "magenta", "Common", (1, 4), "ferret",
  "1:bite,quick_strike 5:dodge 9:pilfer 13:rend", ["keen_senses", "skittish"], "sticky_fingers",
  field="treasure_sense", desc="All teeth and curiosity. It steals anything that shines, and bolts with it.")
R("venomous_snake", "Venomous Snake", "s", "green", "yellow", "Common", (1, 4), "serpent",
  "1:bite,venom_fang 6:dodge 10:barbed_sting", ["poison_skin", "keen_senses"], "swift",
  desc="Small, quick and patient. One bite is usually enough.")
R("giant_frog", "Giant Frog", "f", "green", "cyan", "Common", (1, 5), "toad",
  "1:bite,tongue_lash 5:engulf 9:dodge", ["sure_footed", "adhesive"], "poison_skin",
  field="herbalist", desc="It swallows rats whole, and sometimes tries the same with goblins.")
R("stirge", "Stirge", "x", "red", "yellow", "Common", (1, 4), "moth",
  "1:blood_drain,quick_strike 6:dodge 10:vampiric_bite", ["flyby", "vampiric"], "blood_frenzy",
  desc="A bat-winged mosquito the size of a cat. It drinks until it bursts.")
R("swarm_of_insects", "Swarm of Insects", "i", "yellow", "green", "Common", (3, 6), "bug",
  "1:wriggle,venom_fang 6:fetid_cloud 10:barbed_sting", ["swarm", "poison_skin"], "blinding_dust",
  desc="A humming, stinging cloud that gets into armour and eyes.")
R("kobold_warrior", "Kobold Warrior", "k", "yellow", "red", "Common", (1, 5), "kobold",
  "1:weapon_attack 3:dodge 6:help 9:pilfer 12:extra_attack", ["pack_tactics", "nimble_escape"], "lucky",
  field="trapsense", names="kobold", arms=["dagger"],
  desc="Small, scaly and devoted to dragons. Alone it's nothing; in a pack it sets traps and stabs ankles.")
R("winged_kobold", "Winged Kobold", "k", "cyan", "yellow", "Uncommon", (2, 5), "kobold",
  "1:weapon_attack 3:acid_spit 7:dodge 10:wing_buffet 14:extra_attack", ["pack_tactics", "flyby"], "lucky",
  names="kobold", arms=["shortsword"],
  desc="A kobold born with wings, which its kin take as a sign. It spits like its draconic idols.")
R("goblin_minion", "Goblin Minion", "g", "green", "white", "Common", (1, 4), "goblin",
  "1:weapon_attack 4:dodge 7:pilfer 11:blade_flurry", ["nimble_escape", "sticky_fingers"], "lucky",
  names="goblin", arms=["dagger"], evo=("goblin_warrior", 5),
  desc="The smallest goblin in the warren, armed with whatever it stole last.")
R("goblin_warrior", "Goblin Warrior", "g", "green", "yellow", "Common", (1, 5), "goblin",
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
R("skeleton", "Skeleton", "z", "white", "cyan", "Common", (1, 5), "skeleton",
  "1:weapon_attack 4:bone_shard 7:shield 10:extra_attack 14:grave_smite", ["reassemble", "stalwart"], "savage",
  arms=["shortsword"], evo=("flaming_skeleton", {"item": "ember_core"}),
  desc="Old bones bound to old orders. It doesn't tire, doesn't fear, and doesn't stop.")
R("zombie", "Zombie", "Z", "green", "white", "Common", (1, 5), "zombie",
  "1:slam 4:constrict 8:bite 12:twin_slam", ["undead_fortitude", "sure_footed"], "rampage",
  desc="It shambles, it moans, and it gets back up again.")
R("crawling_claw", "Crawling Claw", "c", "white", "magenta", "Common", (1, 4), "bug",
  "1:claw,wriggle 5:constrict 9:quick_strike", ["skittish", "sure_footed"], "jinx",
  desc="A severed hand that scuttles about on its fingertips, still looking for its owner's enemies.")
R("shadow", "Shadow", "S", "blue", "magenta", "Uncommon", (3, 6), "ghost",
  "1:enervate,chill_touch 5:dodge 9:blur 13:umbral_strike", ["shadowmeld", "amorphous"], "consume_life",
  desc="A darkness with a hunger. Its touch saps the strength from your limbs.")
R("shrieker_fungus", "Shrieker Fungus", "m", "magenta", "yellow", "Common", (1, 4), "fungus",
  "1:thunderclap,spore_puff 6:howl 10:harden", ["false_appearance", "sure_footed"], "echolocation",
  desc="A man-high mushroom that screams when anything comes near. Other things come to see why.")
R("violet_fungus", "Violet Fungus", "m", "magenta", "green", "Common", (1, 5), "fungus",
  "1:rotting_touch,vine_lash 5:entangle 9:rot_spores 13:twin_slam", ["false_appearance", "verdant_mend"],
  "thorny_body", desc="It waits among ordinary mushrooms, then lashes out with rotting tendrils.")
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
R("gray_ooze", "Gray Ooze", "j", "white", "cyan", "Common", (2, 6), "blob",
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
R("animated_broom", "Animated Broom", "/", "yellow", "white", "Uncommon", (1, 4), "doll",
  "1:slam,quick_strike 5:wing_buffet 9:dodge", ["flyby", "swift"], "jinx",
  field="scavenger", desc="A wizard's chore-broom that kept sweeping long after the wizard was gone.")
R("animated_flying_sword", "Animated Flying Sword", "/", "cyan", "yellow", "Uncommon", (1, 5), "sword",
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
  "1:weapon_attack,chill_touch 4:bane 8:inflict_wounds 12:cause_fear 16:hold", ["stalwart", "opportunist"],
  "martyr", arms=["sickle", "leather"], evo=("cultist_fanatic", 8),
  desc="A hooded devotee of something that should stay asleep. Fanatical, and expendable.")
R("warrior_infantry", "Warrior Infantry", "p", "white", "yellow", "Common", (1, 5), "soldier",
  "1:weapon_attack 3:guard 6:help 10:extra_attack 14:second_wind", ["pack_tactics", "stalwart"], "charge",
  arms=["spear", "chain_shirt"], evo=("warrior_veteran", 10),
  desc="A sellsword in a chain shirt. Steady in a line, and better with friends.")
R("guard", "Guard", "p", "cyan", "yellow", "Common", (2, 5), "soldier",
  "1:weapon_attack 3:guard 6:shield 10:extra_attack 14:second_wind", ["stalwart", "keen_senses"], "martyr",
  arms=["spear", "chain_shirt", "shield"], evo=("guard_captain", 11),
  desc="A watchman with a spear and shield, posted down here by someone who wanted the dark kept out.")
R("priest_acolyte", "Priest Acolyte", "p", "yellow", "white", "Common", (1, 5), "robed",
  "1:weapon_attack,sacred_flame 3:cure_wounds 6:bless 9:guiding_bolt 13:shield_of_faith 17:spiritual_weapon",
  ["radiant_aura", "stalwart"], "wellspring", field="healer", arms=["mace", "chain_shirt"],
  evo=("priest", 8), desc="A young cleric on a first pilgrimage into the dark. Its prayers mend and burn.")
R("scout", "Scout", "p", "green", "yellow", "Common", (2, 5), "soldier",
  "1:weapon_attack 3:hunters_mark 6:dodge 9:extra_attack 13:thorn_volley", ["keen_senses", "swift"],
  "opportunist", field="pathfinder", arms=["longbow", "leather"], evo=("scout_captain", 10),
  desc="A tracker who maps the tunnels and shoots from the shadows.")
R("tough", "Tough", "p", "red", "yellow", "Common", (3, 6), "brute",
  "1:weapon_attack 4:reckless_attack 7:goad 10:extra_attack 14:rage", ["pack_tactics", "brute"], "rampage",
  arms=["mace", "leather"], evo=("tough_boss", 10),
  desc="A thug with a mace and a short temper, hired for muscle rather than brains.")
R("mastiff", "Mastiff", "d", "yellow", "white", "Common", (1, 4), "dog",
  "1:bite,pounce 5:howl 9:guard 13:rend", ["keen_senses", "pack_tactics"], "martyr", field="warden",
  desc="A heavy war dog. It will stand between you and anything.")
R("wolf", "Wolf", "d", "white", "cyan", "Common", (1, 5), "dog",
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
R("poltergeist", "Poltergeist", "W", "magenta", "cyan", "Uncommon", (6, 10), "ghost",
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
  desc="A wrapped and preserved priest of a forgotten tomb. One glare freezes the heart.")
R("flaming_skeleton", "Flaming Skeleton", "z", "red", "yellow", "Uncommon", (9, 10), "skeleton",
  "1:ember_spit,slam 5:fire_bolt 9:scorching_ray 13:fireball", ["death_burst", "heated_body"], "luminous",
  field="light", desc="Bones wreathed in fire that never consumes them. It explodes when it falls.")
R("gelatinous_cube", "Gelatinous Cube", "C", "cyan", "yellow", "Uncommon", (6, 10), "cube",
  "1:acidic_touch,engulf 6:acid_spit 10:hibernate", ["false_appearance", "acidic_body"], "adhesive",
  field="scavenger", desc="A nearly invisible block of jelly that sweeps the halls clean of everything, "
                          "adventurers included.")
R("ochre_jelly", "Ochre Jelly", "j", "yellow", "red", "Common", (6, 10), "blob",
  "1:acidic_touch,corrode 5:mitosis 9:acid_spit 13:engulf", ["amorphous", "acidic_body"], "regeneration",
  desc="A yellow ooze that splits in two when you cut it.")
R("black_pudding", "Black Pudding", "j", "magenta", "red", "Rare", (9, 10), "blob",
  "1:acidic_touch,corrode 5:mitosis 9:engulf 13:acid_spit", ["amorphous", "metal_eater"], "regeneration",
  desc="A heap of black slime that dissolves wood, metal and flesh alike.")
R("mimic", "Mimic", "&", "yellow", "red", "Rare", (6, 10), "chest",
  "1:bite,constrict 5:pilfer 9:acid_spit 13:mimic", ["adhesive", "false_appearance"], "opportunist",
  desc="That chest has teeth. It also has a tongue, and it's sticky.")
R("gibbering_mouther", "Gibbering Mouther", "G", "magenta", "green", "Rare", (7, 10), "blob",
  "1:bite,maddening_gibber 5:blindness 9:devour 13:engulf", ["gibbering", "adhesive"], "regeneration",
  desc="A mass of mouths and eyes that never stops babbling. Listening too long is dangerous.")
R("grick", "Grick", "g", "white", "green", "Common", (6, 10), "worm",
  "1:bite,constrict 5:dodge 9:rend 13:gore", ["shadowmeld", "sure_footed"], "opportunist",
  desc="A worm with a beak and four tentacles that lies in wait on cave ledges.")
R("nothic", "Nothic", "N", "cyan", "magenta", "Uncommon", (7, 10), "eye",
  "1:claw,rotting_gaze 5:psychic_needle 9:blindness 13:dream_eat", ["all_seeing", "telepathic"], "spell_mirror",
  field="cartographer", desc="A one-eyed wretch that was once a wizard. It sees your secrets and wants them.")
R("swarm_of_stirges", "Swarm of Stirges", "x", "red", "magenta", "Common", (7, 10), "moth",
  "1:blood_drain,quick_strike 5:vampiric_bite 9:rend", ["swarm", "vampiric"], "flyby",
  desc="A cloud of blood-drinking stirges. They drain a mule dry in a minute.")
R("hobgoblin_warrior", "Hobgoblin Warrior", "h", "red", "yellow", "Common", (5, 9), "soldier",
  "1:weapon_attack 3:help 6:guard 9:extra_attack 13:bless", ["pack_tactics", "stalwart"], "martyr",
  names="hobgoblin", arms=["longsword", "half_plate", "shield"], evo=("hobgoblin_captain", 12),
  desc="A disciplined goblinoid soldier in good armour. Where there's one, there's a squad.")
R("hobgoblin_captain", "Hobgoblin Captain", "H", "red", "yellow", "Uncommon", (8, 10), "soldier",
  "1:weapon_attack,bless 5:extra_attack 9:inspiring_tune 13:goad", ["stalwart", "opportunist"], "binding_aura",
  names="hobgoblin", arms=["greatsword", "half_plate"],
  desc="It leads from the front and expects its soldiers to keep up.")
R("bugbear_warrior", "Bugbear Warrior", "B", "yellow", "red", "Common", (6, 10), "brute",
  "1:weapon_attack,constrict 4:pounce 8:extra_attack 12:reckless_attack", ["false_appearance", "brute"],
  "charge", names="bugbear", arms=["light_hammer", "hide"], evo=("bugbear_stalker", 10),
  desc="Big, hairy and silent. It grabs people from the dark and drags them off.")
R("bugbear_stalker", "Bugbear Stalker", "B", "magenta", "yellow", "Uncommon", (9, 10), "brute",
  "1:weapon_attack,constrict 5:extra_attack 9:stunning_strike 13:rend", ["false_appearance", "brute"],
  "shadowmeld", names="bugbear", arms=["morningstar", "chain_shirt"],
  desc="A bugbear that hunts for sport. You won't hear it coming.")
R("goblin_boss", "Goblin Boss", "g", "yellow", "magenta", "Uncommon", (6, 9), "goblin",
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
  desc="The leader of a gnoll pack, driving its kin into a killing frenzy.")
R("hyena", "Hyena", "d", "yellow", "white", "Common", (6, 8), "dog",
  "1:bite,quick_strike 5:howl 9:rend", ["pack_tactics", "keen_senses"], "blood_frenzy", field="keen_nose",
  desc="A cackling scavenger that follows gnoll packs for the leftovers.")
R("giant_hyena", "Giant Hyena", "D", "yellow", "red", "Common", (7, 10), "dog",
  "1:bite,pounce 5:howl 9:rend 13:devour", ["rampage", "pack_tactics"], "blood_frenzy",
  desc="A hyena the size of a pony, and just as hungry as the small ones.")
R("worg", "Worg", "D", "magenta", "white", "Common", (6, 10), "dog",
  "1:bite,pounce 5:howl 9:rend 13:cause_fear", ["keen_senses", "pack_tactics"], "menacing",
  desc="A clever, evil wolf from the Feywild that goblins ride to war.")
R("ogre", "Ogre", "O", "green", "yellow", "Uncommon", (8, 10), "brute",
  "1:weapon_attack,stone_toss 5:reckless_attack 9:extra_attack 13:earth_tremor", ["brute", "stalwart"],
  "rampage", names="giant", arms=["greatclub"],
  desc="A huge, dim and always hungry brute. It hits like a falling wall.")
R("ogrillon_ogre", "Ogrillon Ogre", "O", "white", "yellow", "Common", (6, 9), "brute",
  "1:weapon_attack 5:reckless_attack 9:extra_attack 13:rage", ["brute", "stalwart"], "charge",
  name="Ogrillon", names="giant", arms=["battleaxe"],
  desc="Half ogre, half something smaller. Smarter than its father, which isn't saying much.")
R("giant_spider", "Giant Spider", "S", "white", "magenta", "Common", (6, 10), "spider",
  "1:bite,web 5:venom_fang 9:rend 13:barbed_sting", ["web_walker", "keen_senses"], "opportunist",
  field="trapsense", desc="A spider as big as a horse, sitting at the heart of a web that fills the hall.")
R("giant_toad", "Giant Toad", "F", "green", "yellow", "Common", (6, 9), "toad",
  "1:bite,tongue_lash 5:engulf 9:poison_spray 13:devour", ["adhesive", "sure_footed"], "poison_skin",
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
R("animated_armor", "Animated Armor", "A", "cyan", "yellow", "Uncommon", (6, 10), "armor",
  "1:slam,twin_slam 5:harden 9:guard 13:stunning_strike", ["thick_hide", "stalwart"], "reassemble",
  desc="An empty suit of plate that still stands its post, and still swings.")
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
  desc="A small winged devil that flings burning spines from its tail. A lemure that earned a promotion.")
R("myconid_spore_servant", "Myconid Spore Servant", "M", "white", "green", "Common", (6, 10), "mushroom",
  "1:slam,spore_puff 5:twin_slam 9:constrict", ["stalwart", "sure_footed"], "martyr",
  name="Spore Servant", desc="A corpse animated by myconid spores. It serves without a word.")
R("myconid_sovereign", "Myconid Sovereign", "M", "yellow", "magenta", "Uncommon", (8, 10), "mushroom",
  "1:slam,pacifying_spores 5:cure_wounds 9:rot_spores 13:pollen_burst 17:verdant_cataclysm",
  ["telepathic", "verdant_mend"], "martyr", field="herbalist",
  desc="The great mushroom at the heart of a myconid circle, wise and very old.")
R("green_hag", "Green Hag", "H", "green", "magenta", "Rare", (9, 10), "hag",
  "1:claw,poison_spray 5:blur 9:charm 13:nightmare", ["shadowmeld", "magic_resistance"], "jinx",
  names="hag", kit="full", desc="A wicked crone of the swamps who mimics voices to lure the lost.")
R("wererat", "Wererat", "r", "magenta", "yellow", "Rare", (7, 10), "rat",
  "1:bite,weapon_attack 5:venom_fang 9:pilfer 13:rend", ["pack_tactics", "adaptive"], "sticky_fingers",
  arms=["hand_crossbow"], kit="full",
  desc="A thief who is sometimes a rat, and sometimes something in between.")
R("cultist_fanatic", "Cultist Fanatic", "p", "magenta", "red", "Uncommon", (7, 10), "robed",
  "1:chill_touch,sacred_flame 4:hold 8:spiritual_weapon 12:inflict_wounds 16:cause_fear",
  ["stalwart", "consume_life"], "martyr", arms=["holy_symbol", "leather"],
  desc="A cult's true believer. It wields a blade of its patron's power and bends wills with a word.")
R("bandit_captain", "Bandit Captain", "p", "yellow", "red", "Uncommon", (8, 10), "soldier",
  "1:weapon_attack 4:goad 7:extra_attack 11:blade_flurry 15:dodge", ["sticky_fingers", "nimble_escape"],
  "opportunist", arms=["scimitar", "studded_leather"],
  desc="The one the bandits fear more than you. Quick with a blade and quicker with a lie.")
R("priest", "Priest", "p", "yellow", "white", "Uncommon", (8, 10), "robed",
  "1:weapon_attack,sacred_flame 4:cure_wounds 7:spiritual_weapon 10:guiding_bolt 13:turn_undead",
  ["radiant_aura", "stalwart"], "wellspring", field="healer", arms=["mace", "chain_shirt"],
  desc="A cleric who came down to cleanse the crypts. Undead give it a wide berth.")
R("mage_apprentice", "Mage Apprentice", "p", "blue", "cyan", "Uncommon", (7, 10), "robed",
  "1:fire_bolt,shield 4:magic_missile 7:thunderwave 10:sleep 13:scorching_ray 17:fireball",
  ["spellsurge", "spell_mirror"], "wellspring", arms=["arcane_wand"], evo=("mage", 12),
  desc="A wizard's student, sent down for components. It has been practising.")
R("spy", "Spy", "p", "white", "magenta", "Uncommon", (7, 10), "robed",
  "1:weapon_attack,vicious_mockery 4:dodge 7:pilfer 10:extra_attack", ["nimble_escape", "opportunist"],
  "lucky", field="lockpick", arms=["shortsword"],
  desc="Nobody's quite sure who it works for. It strikes where you're weakest.")
R("berserker", "Berserker", "p", "red", "yellow", "Uncommon", (8, 10), "brute",
  "1:weapon_attack 4:rage 8:reckless_attack 12:extra_attack", ["blood_frenzy", "brute"], "rampage",
  arms=["greataxe", "hide"], desc="A warrior who fights harder the more it bleeds.")
R("vampire_familiar", "Vampire Familiar", "p", "magenta", "red", "Rare", (9, 10), "robed",
  "1:weapon_attack,vampiric_bite 5:paralyzing_claw 9:extra_attack 13:dodge", ["vampiric", "nimble_escape"],
  "consume_life", arms=["dagger"], evo=("vampire_spawn", 13, 2),
  desc="A living servant of a vampire, half-turned and hoping for the rest.")

# =========================================================== promotions (no wild floors yet)
R("vampire_spawn", "Vampire Spawn", "V", "red", "magenta", "Rare", None, "vampire",
  "1:vampiric_bite,claw 5:dodge 9:rend 13:umbral_strike", ["vampiric", "regeneration"], "consume_life",
  names="dark", desc="A vampire's thrall, freshly turned and hungry.")
R("guard_captain", "Guard Captain", "P", "cyan", "yellow", "Uncommon", None, "soldier",
  "1:weapon_attack 4:extra_attack 8:guard 12:bless 16:valiant_strike", ["stalwart", "martyr"], "binding_aura",
  arms=["longsword", "breastplate", "shield"], desc="A veteran of the watch who has seen everything twice.")
R("warrior_veteran", "Warrior Veteran", "P", "white", "yellow", "Uncommon", None, "soldier",
  "1:weapon_attack 4:extra_attack 8:second_wind 12:stunning_strike 16:reckless_attack", ["stalwart", "savage"],
  "charge", arms=["greatsword", "splint"], desc="A soldier who has survived a dozen wars by being better than the enemy.")
R("scout_captain", "Scout Captain", "P", "green", "yellow", "Uncommon", None, "soldier",
  "1:weapon_attack,hunters_mark 4:extra_attack 8:dodge 12:thorn_volley", ["keen_senses", "opportunist"], "swift",
  field="pathfinder", arms=["longbow", "studded_leather"], desc="A tracker who never misses twice.")
R("tough_boss", "Tough Boss", "P", "red", "yellow", "Uncommon", None, "brute",
  "1:weapon_attack 4:extra_attack 8:goad 12:rage 16:earth_tremor", ["pack_tactics", "brute"], "rampage",
  arms=["warhammer", "chain_mail"], desc="The thug the other thugs answer to.")
R("mage", "Mage", "P", "blue", "magenta", "Rare", None, "robed",
  "1:fire_bolt,magic_missile 5:shield 9:fireball 13:lightning_bolt 17:chromatic_orb",
  ["spellsurge", "spell_mirror"], "wellspring", arms=["arcane_wand"],
  desc="A full wizard, with a wand and a temper. Its fireballs end arguments.")
R("dire_wolf", "Dire Wolf", "D", "white", "cyan", "Uncommon", None, "dog",
  "1:bite,pounce 5:howl 9:rend 13:devour", ["pack_tactics", "keen_senses"], "charge", field="keen_nose",
  desc="A wolf as big as a horse, from older and colder times.")
R("ghast_gravecaller", "Ghast Gravecaller", "Z", "magenta", "red", "Rare", None, "lich",
  "1:paralyzing_claw,rotting_touch 5:cause_fear 9:vampiric_touch 13:keening_wail", ["stench", "undead_fortitude"],
  "menacing", names="dark", desc="A ghast that learned to call the dead, and leads them to feast.")

# =========================================================== guardians
R("g_black_wyrmling", "Black Dragon Wyrmling", "D", "blue", "magenta", "Rare", None, "dragon",
  "1:bite,acid_breath 3:wing_buffet 6:rend 10:frightful_presence", ["dragons_hoard", "sure_footed"], "menacing",
  boss=True, guard_hp=1.25, names="dragon", minions=["kobold_warrior", "kobold_warrior", "winged_kobold"],
  desc="A young black dragon, already cruel, worshipped by the kobolds of the warrens as a god.")
R("g_goblin_boss", "Goblin Boss", "G", "yellow", "red", "Rare", None, "goblin",
  "1:weapon_attack 3:extra_attack 5:goad 9:dodge 13:blade_flurry", ["nimble_escape", "pack_tactics"],
  "sticky_fingers", boss=True, guard_hp=1.55, names="goblin", arms=["scimitar", "chain_shirt", "shield"],
  minions=["goblin_warrior", "worg", "bugbear_warrior"],
  desc="The self-crowned king of the goblin warrens, sitting on a throne of stolen junk.")
R("g_ghast_gravecaller", "Ghast Gravecaller", "Z", "magenta", "red", "Rare", None, "lich",
  "1:paralyzing_claw,rotting_touch 5:cause_fear 9:vampiric_touch 13:keening_wail", ["stench", "undead_fortitude"],
  "menacing", boss=True, guard_hp=1.7, names="dark", minions=["ghast", "ghoul", "ghast"],
  desc="Master of the sunken crypts. It calls the hungry dead to its table.")
R("g_minotaur", "Minotaur of Baphomet", "M", "red", "yellow", "Rare", None, "horned",
  "1:gore,weapon_attack 5:reckless_attack 9:extra_attack 13:earth_tremor", ["charge", "keen_senses"], "brute",
  boss=True, guard_hp=0.95, kit="armed", names="giant", arms=["glaive"], minions=["minotaur_skeleton", "minotaur_skeleton"],
  name="Minotaur", desc="A bull-headed servant of the demon lord of beasts, lord of a labyrinth of crypts.")
