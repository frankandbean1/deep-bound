"""Species abilities (innate passives) and individual traits (random modifiers)."""

# ---------------------------------------------------------------------------
# Abilities: every species can be born with one of two abilities, or (rarely)
# a hidden one.  'fx' is the effect key the battle engine checks.
# ---------------------------------------------------------------------------
ABILITIES = {
    "pack_tactics": ("Pack Tactics", "+1 to hit for each other conscious ally in the party (max +3)."),
    "keen_senses": ("Keen Senses", "+3 initiative and can't be ambushed. Adds +2 passive Perception."),
    "regeneration": ("Regeneration", "Regains 1d6 per tier HP each turn unless it took fire or acid damage since its last turn."),
    "verdant_mend": ("Verdant Mend", "Regains 1d4 per tier HP at the start of each turn."),
    "thorny_body": ("Thorny Body", "Melee attackers take 1d4 per tier piercing damage."),
    "fey_ancestry": ("Fey Ancestry", "Advantage on saves against charm; can't be put to sleep."),
    "luminous": ("Luminous", "Sheds light: immune to blindness, and foes gain no benefit from Blur or Blink."),
    "lucky": ("Lucky", "Rerolls natural 1s on attack rolls and saving throws."),
    "amorphous": ("Amorphous", "Can't be restrained or knocked prone."),
    "acidic_body": ("Acidic Body", "Melee attackers take 1d4 per tier acid damage and lose 1 AC (max -4)."),
    "thick_hide": ("Thick Hide", "+2 AC."),
    "stalwart": ("Stalwart", "Advantage on saves against fear and charm; can't be knocked prone."),
    "echolocation": ("Echolocation", "Immune to blindness and ignores Blur, Blink and Dodge."),
    "flyby": ("Flyby", "Can't be knocked prone; melee attacks against it take -1 to hit."),
    "stench": ("Stench", "At the start of the foe's turn, it must pass a CON save or be poisoned."),
    "poison_skin": ("Poisonous Skin", "Melee attackers must pass a CON save or be poisoned."),
    "adhesive": ("Adhesive", "Melee attackers must pass a STR save or be restrained."),
    "false_appearance": ("False Appearance", "Ambusher: acts first and attacks with advantage in round 1."),
    "heated_body": ("Heated Body", "Melee attackers take 1d4 per tier fire damage."),
    "static_body": ("Static Body", "Melee attackers take 1d4 per tier lightning damage."),
    "swift": ("Swift", "+5 initiative."),
    "opportunist": ("Opportunist", "+1d6 per tier damage against foes suffering any harmful condition."),
    "stone_skin": ("Stone Skin", "Reduces bludgeoning, piercing and slashing damage by 2 per tier."),
    "siege_monster": ("Siege Monster", "Double damage against Constructs."),
    "metal_eater": ("Metal Eater", "Crits on 18-20 against foes with AC 16+, and its hits corrode armor."),
    "devils_sight": ("Devil's Sight", "Immune to blindness; attacks it makes ignore Blur."),
    "magic_resistance": ("Magic Resistance", "Advantage on saving throws."),
    "nimble_escape": ("Nimble Escape", "Fleeing always succeeds while it leads; +2 AC below half HP."),
    "skittish": ("Skittish", "Wild ones try to run away. Drops a fortune if defeated."),
    "web_walker": ("Web Walker", "Can't be restrained; crits on 18-20 against restrained foes."),
    "undead_fortitude": ("Undead Fortitude", "When dropped to 0 HP (not by radiant or a crit), may pass a CON save to stay at 1 HP."),
    "reassemble": ("Reassemble", "Once per battle, drops to 1 HP instead of 0."),
    "incorporeal": ("Incorporeal", "Resists bludgeoning, piercing and slashing damage."),
    "blinding_dust": ("Blinding Dust", "Melee attackers must pass a CON save or be blinded."),
    "shadowmeld": ("Shadowmeld", "Attacks against it have disadvantage during the first two rounds."),
    "vampiric": ("Vampiric", "Heals a quarter of the melee damage it deals."),
    "death_burst": ("Death Burst", "When it faints, it explodes: foe takes 2d6 per tier fire (DEX save halves)."),
    "overclock": ("Overclock", "Becomes Hasted the first time it drops below half HP."),
    "brute": ("Brute", "STR attacks roll one extra damage die."),
    "charge": ("Charge", "Its first hit each battle deals +1d8 per tier damage."),
    "binding_aura": ("Binding Aura", "While it leads, your binding DC is +2."),
    "blink": ("Blink", "Attacks against it have disadvantage until it is hit; resets each turn."),
    "consume_life": ("Consume Life", "Heals 2d8 per tier when it fells a foe."),
    "gibbering": ("Gibbering", "At the start of the foe's turn, it must pass a WIS save or be confused."),
    "all_seeing": ("All-Seeing", "Immune to blindness; ignores Blur, Blink and Dodge."),
    "menacing": ("Menacing", "When it enters battle, the foe must pass a WIS save or be frightened."),
    "telepathic": ("Telepathic", "Advantage on INT/WIS/CHA saves; can't be dazed or confused."),
    "rampage": ("Rampage", "Gains temp HP equal to its level when it fells a foe."),
    "savage": ("Savage", "Crits on 19-20."),
    "spellsurge": ("Spellsurge", "Limited techniques have +1 use."),
    "sure_footed": ("Sure-Footed", "Advantage on STR and DEX saves."),
    "photosynth": ("Photosynthesis", "Heals 1d4 per tier each turn while it has a light-bearer ally (field skill: Light)."),
    # --- added with the second wave of monsters
    "spell_mirror": ("Spell Mirror", "The first ranged damaging technique used against it each battle is reflected at the user."),
    "salvager": ("Salvager", "While it leads, a vessel that fails to bind is glued back together and returned to you."),
    "adaptive": ("Adaptive Hide", "After taking damage, it resists that damage type until hit by a different one."),
    "swarm": ("Swarm", "A mass of tiny bodies: resists damage from attack rolls while above half HP. Save techniques hit it normally."),
    "sovereign": ("Sovereign", "Vessels bounce off it while it is above half HP. Wear it down first."),
    "martyr": ("Martyr", "When it faints, its replacement is cleansed and healed for half its max HP (overflow becomes temp HP)."),
    "sticky_fingers": ("Sticky Fingers", "When it fells a foe, it has a 35% chance to pocket an item."),
    "dragons_hoard": ("Dragon's Hoard", "+1 AC and +1 to hit for every 300 gold you carry (max +3). Wild ones guard a hoard: +2."),
    "wellspring": ("Wellspring", "At the start of each turn, on a d6 roll of 5-6 a spent technique regains a use."),
    "chilling_aura": ("Chilling Aura", "At the start of the foe's turn, it must pass a CON save or be slowed."),
    "radiant_aura": ("Radiant Aura", "Undead and Fiend foes take 1d6 per tier radiant damage at the start of their turns."),
    "blood_frenzy": ("Blood Frenzy", "Attacks with advantage against foes below half HP."),
    "jinx": ("Jinx", "Foes must reroll natural 20s. While it leads, a wild monster's natural 20 can't break your seal."),
    "rebirth": ("Rebirth", "Once per battle, when it drops to 0 HP it bursts into flame and returns with half its HP."),
}


def ability_name(aid):
    return ABILITIES.get(aid, (aid.title(), ""))[0]


def ability_desc(aid):
    return ABILITIES.get(aid, ("", ""))[1]


# ---------------------------------------------------------------------------
# Traits: random per-individual modifiers.  good: 1 positive, 0 mixed, -1 flaw.
# will: modifier to the monster's saving throws against binding (positive = harder).
# ---------------------------------------------------------------------------
def T(name, desc, good=1, weight=10, **kw):
    d = dict(name=name, desc=desc, good=good, weight=weight)
    d.update(kw)
    return d


TRAITS = {
    "mighty": T("Mighty", "+2 STR.", mods={"STR": 2}),
    "agile": T("Agile", "+2 DEX.", mods={"DEX": 2}),
    "hardy": T("Hardy", "+2 CON.", mods={"CON": 2}),
    "clever": T("Clever", "+2 INT.", mods={"INT": 2}),
    "perceptive": T("Perceptive", "+2 WIS.", mods={"WIS": 2}),
    "commanding": T("Commanding", "+2 CHA.", mods={"CHA": 2}),
    "thick_skinned": T("Thick-Skinned", "+1 AC.", ac=1, weight=8),
    "swift": T("Fleet", "+4 initiative.", init=4, weight=8),
    "savage": T("Savage", "Crits on 19-20.", crit=1, weight=5),
    "lucky": T("Lucky", "Rerolls natural 1s.", flags=["lucky"], weight=5),
    "vampiric": T("Vampiric", "Heals 1/4 of the melee damage it deals.", flags=["vampiric"], weight=4),
    "thorny": T("Thorny", "Melee attackers take 1d4 per tier piercing.", flags=["thorny"], weight=5),
    "resolute": T("Resolute", "+2 to all saving throws.", saves=2, weight=6),
    "tough": T("Tough", "+15% max HP.", hp_pct=15, weight=7),
    "prodigy": T("Prodigy", "Gains 30% more experience.", xp=1.3, weight=5),
    "gifted": T("Gifted", "Limited techniques have +1 use.", flags=["gifted"], weight=4),
    "keen_eyed": T("Keen-Eyed", "+1 to hit.", hit=1, weight=6),
    "emberborn": T("Emberborn", "Resists fire; its hits add 1d4 fire.", resist=["fire"], rider="fire", weight=3),
    "frostborn": T("Frostborn", "Resists cold; its hits add 1d4 cold.", resist=["cold"], rider="cold", weight=3),
    "stormborn": T("Stormborn", "Resists lightning; its hits add 1d4 lightning.", resist=["lightning"], rider="lightning", weight=3),
    "venomous": T("Venomous", "Resists poison; its hits add 1d4 poison.", resist=["poison"], rider="poison", weight=3),
    "gravetouched": T("Gravetouched", "Resists necrotic; its hits add 1d4 necrotic.", resist=["necrotic"], rider="necrotic", weight=2),
    "sunkissed": T("Sunkissed", "Resists radiant; its hits add 1d4 radiant.", resist=["radiant"], rider="radiant", weight=2),
    "mindtouched": T("Mindtouched", "Resists psychic; its hits add 1d4 psychic.", resist=["psychic"], rider="psychic", weight=2),
    "caustic": T("Caustic", "Resists acid; its hits add 1d4 acid.", resist=["acid"], rider="acid", weight=3),
    "ancient": T("Ancient", "+2 to all saves but gains 25% less experience. Harder to bind.", good=0,
                 saves=2, xp=0.75, will=2, weight=3),
    "feral": T("Feral", "+1 to hit and +1 damage, but much harder to bind.", good=0, hit=1, dmg=1, will=3, weight=6),
    "hulking": T("Hulking", "+2 STR, +2 CON, -2 DEX.", good=0, mods={"STR": 2, "CON": 2, "DEX": -2}, weight=6),
    "runt": T("Runt", "-2 STR, -1 CON, +2 DEX. Easier to bind.", good=0, mods={"STR": -2, "CON": -1, "DEX": 2}, will=-2, weight=6),
    "frail": T("Frail", "-2 CON, +2 INT.", good=0, mods={"CON": -2, "INT": 2}, weight=5),
    "brittle": T("Brittle", "+2 AC, but vulnerable to thunder.", good=0, ac=2, vuln=["thunder"], weight=4),
    "hexed": T("Hexed", "+2 CHA, but vulnerable to radiant.", good=0, mods={"CHA": 2}, vuln=["radiant"], weight=4),
    "scarred": T("Battle-Scarred", "+1 AC, +1 to hit, -2 CHA.", good=0, ac=1, hit=1, mods={"CHA": -2}, weight=4),
    "gluttonous": T("Gluttonous", "Healing items heal 50% more. Bait works twice as well on it.", good=0,
                    flags=["gluttonous"], weight=5),
    "docile": T("Docile", "-1 to hit, but much easier to bind.", good=-1, hit=-1, will=-3, weight=7),
    "slothful": T("Slothful", "+2 CON, but 10% of turns it loafs about instead of acting.", good=-1,
                  mods={"CON": 2}, flags=["slothful"], weight=4),
    "cowardly": T("Cowardly", "-2 on saves against fear; +2 AC below half HP.", good=-1, flags=["cowardly"], weight=4),
    "clumsy": T("Clumsy", "-2 DEX.", good=-1, mods={"DEX": -2}, will=-1, weight=5),
    "sickly": T("Sickly", "-10% max HP. Easier to bind.", good=-1, hp_pct=-10, will=-2, weight=4),
}


def trait_name(tid):
    return TRAITS[tid]["name"]


FIELD_SKILLS = {
    "light": ("Light", "+2 light radius in the dungeon."),
    "keen_nose": ("Keen Nose", "Senses every monster on the floor, even out of sight."),
    "treasure_sense": ("Treasure Sense", "Senses chests, items and gold anywhere on the floor."),
    "trapsense": ("Trapsense", "Automatically reveals traps in sight."),
    "lockpick": ("Lockpick", "Opens locked chests without a key or a noisy STR check."),
    "forager": ("Forager", "+30% gold from every source."),
    "gold_sense": ("Gold Sense", "+60% gold from every source."),
    "healer": ("Healer", "The party recovers 15% HP on each new floor."),
    "cartographer": ("Cartographer", "Maps the whole floor the moment you arrive."),
    "pathfinder": ("Pathfinder", "Always knows where the stairs down are."),
    "herbalist": ("Herbalist", "Half the time, gathers a remedy on each new floor."),
    "gleam_sense": ("Gleam Sense", "Senses Gleaming monsters anywhere on the floor."),
    "scavenger": ("Scavenger", "Every chest yields one extra item."),
    "warden": ("Warden", "Weaker wild monsters keep their distance, as if you'd drawn Ward Chalk."),
}
