# Deepbound monster overhaul: design draft

**Status:** draft for review. Nothing here is built yet. Mark up anything you want changed.

**Goal:** replace every monster with a real Dungeons & Dragons creature. The game should feel like a
D&D dungeon crawl: goblin warrens, crypts full of ghouls, drow patrols, dragons on their hoards, a
lich at the bottom. Turn-based battles, binding, levels, bonds and the rest stay the way they work now.

---

## 1. What stays the same

- One-on-one and two-on-two battles. Groups fight as a team and send in replacements, the way rival
  binders do now. Bigger skirmishes can come later.
- Binding a weakened monster with a vessel.
- Levels 1–20, aptitudes (the S–F grade), random traits, Gleaming monsters, bonds and personalities.
- 25 floors in five zones, a guardian every fifth floor, deep floors after victory.
- Town, shops, contracts, milestones, history, save slots, the browser version.

## 2. Where the monsters come from

- **Source:** the *Monster Manual (2025)* you provided, as the list of what exists and how strong it is.
  The free *System Reference Document 5.2* (the official open rules) covers about two thirds of the
  roster. The tables in section 13 mark which ones.
- **Our own words:** stats get turned into Deepbound's battle system, and every description gets written
  fresh. No text is copied from the book.
- **Held back for now:** a handful of creatures Wizards of the Coast treats as its own signature
  property. These are mind flayers, beholders (and spectators, death tyrants, beholder zombies),
  intellect devourers, githyanki and githzerai, carrion crawlers, displacer beasts, umber hulks,
  yuan-ti, kuo-toa and slaadi. Following your "real creatures first" rule, we build everything else
  first and decide on these at the end.
- **A note for later:** this is fine for a private game. If you ever want to share or sell it
  publicly, the creatures *not* in the free rules would need a second look. Each one will carry a
  marker in the data, so that check is quick.

## 3. Potential: why an aboleth outgrows a cultist

Every creature gets a **Potential** from its challenge rating (CR, D&D's measure of how dangerous a
monster is). Potential decides how fast it grows with each level and when it levels off.

| Potential | CR | Grows strongly until | After that | Ability boosts | Feats | XP needed | Binding difficulty |
|---|---|---|---|---|---|---|---|
| ★ Humble | 0 – 1/4 | level 8 | half speed | 2 | 3 | 20% less | +0 |
| ★★ Promising | 1/2 – 1 | level 11 | half speed | 3 | 2 | 10% less | +1 |
| ★★★ Heroic | 2 – 4 | level 14 | half speed | 4 | 1 | normal | +3 |
| ★★★★ Epic | 5 – 9 | level 17 | half speed | 5 | 0 | 15% more | +6 |
| ★★★★★ Mythic | 10+ | never levels off | — | 5 | 0 | 30% more | +10, plus Legendary Resistance |

How it plays:

- **Every creature always gains something from a level**, even past its peak: health, techniques and bond.
  Nothing goes stagnant; weaker kinds just slow down.
- **Strong creatures start stronger and stay ahead.** An aboleth's natural scores (Strength 21,
  Intelligence 18, thick hide) beat a cultist's at any level. It also keeps growing at full speed.
- **Weak creatures level quickly and are built up by you.** They need less experience to level, and
  they get **feats**, D&D's special perks (Tough, Alert, Lucky, Savage Attacker, Sentinel...), which
  mighty creatures don't. Humanoids can also wear real armour and weapons (section 9).
- **Good random rolls matter.** A creature with an S or A aptitude grade peaks 2–3 levels later than
  usual; a D or F peaks a level early.
- **Breakthrough.** A creature that has hit its peak and reached **Loyal** bond can break through once.
  Its Potential rises one step. Love and time can make anything viable.
- **Promotion.** Some creatures can rise to a stronger form (section 6). This also raises Potential.

**Balance targets** (the starting point; the balance tools will tune the real numbers):

- A level-20 cultist with no special care: about **55–60%** of a level-20 aboleth's strength.
- A level-20 cultist with good gear, good rolls, feats and a Breakthrough: about **80%**. That's
  viable in the last floors, but never quite the equal of a Mythic creature.
- Binding Mythic creatures is hard: their will is high, they shrug off failures with Legendary
  Resistance, and **weaker vessels can't hold them** (proposal: Clay holds up to ★★, Silver up to
  ★★★, Runed up to ★★★★, Astral anything).

## 4. Variety within one kind

Two troglodytes are never quite the same:

- **Aptitudes** (rolled per ability, shown as a grade S–F), as now. This now also moves the peak level.
- **Random traits** (Brawny, Nimble, Stubborn...), as now.
- **Gleaming** rare colours, as now.
- **Names** for creatures that would have one (section 5).
- **Humanoids also roll a people** (human, dwarf, drow...), each with a small trait.

## 5. Humanoids: roles, peoples and names

The 2025 Monster Manual builds people from two parts: a **role** stat block (Guard, Cultist,
Knight, Mage...) that "can represent any humanoid species". The book's own conversion table says, for
example, that a drow elite warrior is now a Gladiator, an orc is a Tough, and a duergar is a Spy. So a
humanoid in Deepbound is **a role × a people**: "Zirelle, drow Gladiator" or "Brannoc, duergar Spy".

**Peoples** (each adds a small trait):

| People | Trait idea | Most common in |
|---|---|---|
| Human | Resourceful: reroll one failed saving throw per battle | Upper floors |
| Dwarf | Dwarven Resilience: resists poison | Forge Halls |
| Duergar | Gray-dwarf toughness; can grow huge once per battle (bigger hits) | Forge Halls, Underdark |
| Elf | Fey Ancestry: hard to charm, never sleeps | Anywhere (rare) |
| Drow | Drow Magic: Faerie Fire / Darkness once per battle | Underdark Reaches |
| Halfling | Lucky: rerolls natural 1s | Upper floors |
| Gnome | Gnomish Cunning: better mental saving throws | Forge Halls |
| Orc | Relentless Endurance: once per battle, drops to 1 HP instead of falling | Upper floors, Crypts |
| Goliath | Stone's Endurance: shrugs off part of one hit per battle | Forge Halls |
| Tiefling | Resists fire; a small fiendish spell | Abyssal Deep |
| Dragonborn | Breath weapon and one damage resistance | Anywhere (rare) |
| Aasimar | Healing touch; resists radiant and necrotic | Anywhere (rare) |

**Names** are made up from sounds that fit each culture, plus a title from the role. Examples of the
kind of thing it would produce:

| Who | Examples |
|---|---|
| Human guard or warrior | Gorolf, Edda Marlowe, Bram Holloway |
| Knight | Sir Monred, Dame Ysolde Varrow, Sir Aldous of the Grey Tower |
| Priest / cultist | Brother Malchor, Sister Venn, Malchor the Ashen |
| Mage | Ilsabet the Grey, Corvin Ashgrove |
| Dwarf / duergar | Brannoc Ironvein, Hilde Stoneharrow, Thrask Cindergrip |
| Drow | Zirelle Vhaelor, Velkyth of House Ilzarr |
| Orc | Ushka Bonebreaker, Brakk, Gorza Redtusk |
| Goblin | Muckworm, Snibble, Grotch Two-Knives |
| Kobold | Kip, Yarnik Scaleshine, Skeev |
| Hobgoblin | Commander Draavik, Kesh of the Ninth Banner |
| Bugbear / gnoll | Hruk the Quiet, Ghraak, Yeekul Bloodmaw |

Intelligent non-humanoids that would have names (dragons, liches, vampires, devils, hags) get them
too: *Vexxarith, young red dragon*. Beasts, oozes, zombies and the like don't, unless you give them
a nickname.

## 6. Growing and promotion

Most creatures simply level up. Where D&D itself has a real progression, a creature can **promote**
at a certain level, sometimes also needing bond, gold for training, or a special item:

| Line | Steps |
|---|---|
| Dragons | Wyrmling → Young → Adult → Ancient (Adult and Ancient only past level 14 / 19) |
| Soldiers | Warrior Infantry → Warrior Veteran → Warrior Commander |
| Guards | Guard → Guard Captain |
| Bandits | Bandit → Bandit Captain → Bandit Deceiver *or* Bandit Crime Lord |
| Cultists | Cultist → Cultist Fanatic → **choice:** Death, Fiend, Elemental or Aberrant Cultist → Cultist Hierophant |
| Priests | Priest Acolyte → Priest → Archpriest |
| Mages | Mage Apprentice → Mage → Archmage → *(with a phylactery)* Lich |
| Scouts / spies | Scout → Scout Captain; Spy → Spy Master |
| Toughs / berserkers | Tough → Tough Boss; Berserker → Berserker Commander |
| Knights | Knight → Questing Knight |
| Goblins | Goblin Minion → Goblin Warrior → Goblin Boss *or* Goblin Hexer |
| Hobgoblins | Hobgoblin Warrior → Captain → Warlord |
| Bugbears / gnolls | Bugbear Warrior → Stalker; Gnoll Warrior → Pack Lord → Fang of Yeenoghu → Demoniac |
| Myconids | Sprout → Adult → Sovereign |
| Undead | Ghoul → Ghast → Ghast Gravecaller; Vampire Familiar → Vampire Spawn → Nightbringer → Vampire; Mummy → Mummy Lord; Death Knight Aspirant → Death Knight |
| Devils | Lemure → Spined → Bearded → Barbed → Chain → Bone → Horned → Erinyes → Ice Devil → Pit Fiend (in D&D, devils really are promoted up the ranks of Hell) |
| Demons | Manes → Dretch → (stronger demons by catalyst) |
| Young to grown | Bulette Pup → Bulette; Juvenile Shadow Dragon → Shadow Dragon; Grick → Grick Ancient; Azer Sentinel → Azer Pyromancer |

## 7. Binding, hiring and loyalty

**Binding** works as now. Humanoids resist harder (+2 will), and Potential adds to the difficulty
(section 3).

**Hiring:**

- **Where:**
  - A new tavern in town, the Broken Shield, with a few sellswords for hire after each trip.
  - Friendly or neutral groups met in the dungeon. You can talk to them instead of fighting.
- **Who:** any humanoid role, plus goblinoids, kobolds, gnolls, ogres and other thinking creatures
  that would work for coin.
- **Cost:** a signing fee, then a **wage each trip**, paid automatically when you return to town.
  Your binder's Charisma or path can lower the price.
- **Morale** (five pips, starts at 3):

  | Goes up | Goes down |
  |---|---|
  | paid on time | wages unpaid (−2) |
  | guardian beaten (+1) | knocked out three times in one trip (−1) |
  | a gift (+1) | party wiped out (−1) |
- **Desertion is always fair:**
  - It only happens in town, never mid-trip or mid-battle.
  - There's always a warning a trip earlier ("Gorolf grumbles about his pay").
  - A deserter leaves your gear behind and takes only their own.
- **Sworn:** once a hireling's bond reaches **Loyal**, they can swear to you for good. Their wage is
  halved and they never desert. Hire, earn trust, keep.

**Bound by force:**

- **Resentful at first:** a humanoid bound after a fight starts **Resentful**.
- **Escape chance:** each return to town there's a small chance (about 1 in 10) that a Resentful
  creature slips away.
  - Never on its first trip.
  - Always with a warning the trip before ("Muckworm keeps watching the door").
  - Never once its bond reaches Familiar.
- **Keeping one:** fighting beside it ends the resentment. A *Geas* scroll keeps it bound regardless,
  but its bond grows more slowly.
- **Fiends:** monsters other than humanoids never escape. Bound fiends trying to break their pact
  could be a later idea.

## 8. Encounters: who you meet

| Kind | What happens |
|---|---|
| Lone creature | As now: a wild battle; bind it if you like |
| Pack | Two of a kind, two-on-two |
| **War band** | A leader and followers who fight as a team and send in replacements. When the leader falls, the rest may surrender (offer to join for a fee) or flee |
| **Neutral party** | Talk first: hire, trade, ask for news (reveals part of the map), leave, or attack |
| Lair | A sleeping creature on a hoard: sneak past for some treasure, or wake it for all of it |

**War band examples by zone:**

| Zone | Bands |
|---|---|
| I. Upper Warrens | Goblin gang (Boss + warriors + wolf) · Kobold warren (warriors + winged kobold) · Bandit crew · Cult circle (cultists + imp) · Myconid ring |
| II. Sunken Crypts | Necromancer's dead (cultist fanatic + skeletons and zombies) · Ghoul pack (ghast + ghouls) · Hobgoblin squad · Gnoll pack (pack lord + gnolls + hyenas) · Bugbear ambush |
| III. Forge Halls | Duergar miners (spies + giant lizard) · Fire giant and hell hounds · Azer forge crew (pyromancer + sentinels + fire snakes) · Mercenary company (veteran + infantry + priest) |
| IV. Underdark Reaches | **Drow patrol** (gladiator + drow soldiers + giant spider) · Drow priestess with driders · Quaggoth tribe · Myconid sovereign's circle |
| V. Abyssal Deep | Devil cohort (barbed devil + lemures + imp) · Demon horde (vrock + dretches) · **Fiend with lesser devils** · Vampire's court (vampire spawn + swarm of bats) · Death cult (death cultist + wraith) |

**New events:**

- **A delving adventurer, or a whole party:** trade, recruit one, or duel.
- **A drow patrol blocks the way:** pay a toll, sneak around (a Dexterity check), or fight.
- **Prisoners in a goblin camp:** free them and one joins you for free, grateful rather than hired.
- **A cult ritual:** reach the altar within a few rooms, or the fiend they're calling arrives as a mini-guardian.
- **A wounded knight:** heal them and they swear to you.
- **Duergar or dwarf traders:** sell weapons and armour.
- **Mimics:** some treasure chests are mimics. A good Perception check spots them.
- **A gelatinous cube with things stuck inside it:** beat it and keep the loot.
- **A sleeping dragon wyrmling on a small hoard.**
- **Kept from today:** the sphinx riddle, the shrine and the fountain.

## 9. Gear revamp

Gear gets **three slots**. What a creature can use depends on its body:

| Body | Weapon | Armour | Trinket |
|---|---|---|---|
| Humanoids, goblinoids, kobolds, gnolls, giants, ogres, minotaurs, armed undead (skeletons, wights, death knights), armed fiends (devils) | ✓ | ✓ | ✓ |
| Spellcasters (mages, priests, hags, liches) | ✓ wand, staff or holy symbol | ✓ | ✓ |
| Beasts, oozes, plants, elementals, dragons, most monstrosities and aberrations | — | — | ✓ |

- **Weapons:**
  - Real D&D weapons with their dice, e.g. dagger 1d4, longsword 1d8, greataxe 1d12, longbow 1d8.
  - Each has its **weapon mastery** from the 2024 rules: Topple knocks prone, Sap weakens the foe's
    next attack, Cleave hits the second foe in a two-on-two, Vex gives advantage on the next swing,
    and so on.
  - Armed creatures' attack techniques use the weapon they hold, so a better sword means harder hits.
- **Magic weapons:** +1, +2, +3, and named ones like Flame Tongue and Frost Brand, which replace
  today's brands.
- **Spellcaster focus:** a wand, staff or holy symbol that sharpens spells (e.g. +1 to spell attacks
  and DCs).
- **Armour:**
  - Light (leather, studded), medium (chain shirt, breastplate, half plate) and heavy (chain mail,
    splint, plate), plus a shield.
  - Heavy armour needs Strength or slows you down.
  - Mithral, adamantine and +1/+2/+3 versions.
  - Humanoids rely on armour, which is what makes a cultist in plate a real option.
- **Trinkets:** today's charms, renamed to D&D magic items where one fits: Ring of Protection,
  Cloak of Protection, Amulet of Health, Gauntlets of Ogre Power, Stone of Good Luck, Periapt of
  Wound Closure...
- **Drops:**
  - Creatures that carry gear in the Monster Manual can drop it. A Guard can drop a chain shirt,
    shield and spear; a Hobgoblin Warrior half plate and a longsword.
  - The book's treasure type steers the rest:
    - Armaments: weapons and armour.
    - Arcana: wands, rings, scrolls.
    - Implements: potions and tools.
    - Relics: amulets and holy items.
    - Individual: more gold.

## 10. Your first companion

Chosen when you start a game (your background suggests one, but any is allowed):

| Choice | Creature | Feel |
|---|---|---|
| A familiar | Pseudodragon | Small, clever, magic-resistant |
| An alchemist's creation | Homunculus | Fragile, puts foes to sleep, very loyal |
| A sellsword | Warrior Infantry, with a random people and name | Wears armour and weapons; the build-crafting pick |
| A haunted blade | Animated Flying Sword | A possessed weapon that fights on its own |
| A hound | Wolf | Fast, hunts in packs, knocks foes down |
| A risen servant | Skeleton | Undead: tireless, shrugs off poison, carries a sword and bow |

## 11. Guardians

Two per guardian floor, as now:

| Floor | Guardian | Alternative |
|---|---|---|
| 5 | Black Dragon Wyrmling and its kobold worshippers | Goblin Boss with goblin warriors and a wolf |
| 10 | Ghast Gravecaller with ghouls | Minotaur of Baphomet in its labyrinth, with minotaur skeletons |
| 15 | Fire Giant with hell hounds | Young Red Dragon with fire snakes and magmins |
| 20 | Aboleth with chuul thralls | Drow high priestess (fiend cultist) with driders |
| 25 | **Lich** with wraiths and flameskulls | Vampire with vampire spawn and bats |
| 26+ | Rotating: adult dragons, Death Knight, Balor, Pit Fiend, Marilith, Vampire Umbral Lord, Mummy Lord, Dracolich, Demilich... and at the very bottom, the Blob of Annihilation | |

## 12. Other D&D touches (later stages)

- **Your binder gets checks:**
  - Charisma (Persuasion or Intimidation) for hiring and talking.
  - Dexterity (Stealth) to sneak.
  - Wisdom (Insight) to spot a trap or a lie.
- **Short rests:** a short rest at camp spends Hit Dice to heal.
- **Alignment:** it colours how groups react to you and how hirelings feel about your choices.

## 13. The roster

**249 creatures** in the wild and as guardians, sorted by zone and challenge rating. "In free SRD"
marks the ones in the open rules. Zone IV changes from the Feywild Rift to the **Underdark
Reaches**, the home of drow, driders and spiders, because it suits the dungeon far better. A few
fey (hags, quasits) stay on other floors.

### Zone I: The Upper Warrens (floors 1-5) - 49 creatures

| Creature | CR | Type | In free SRD |
|---|---|---|---|
| Crawling Claw | 0 | Undead |  |
| Giant Fire Beetle | 0 | Beast | yes |
| Homunculus | 0 | Construct | yes |
| Lemure | 0 | Fiend (Devil) | yes |
| Myconid Sprout | 0 | Plant |  |
| Shrieker Fungus | 0 | Plant | yes |
| Bandit | 1/8 | Humanoid | yes |
| Cultist | 1/8 | Humanoid | yes |
| Flumph | 1/8 | Aberration |  |
| Giant Rat | 1/8 | Beast | yes |
| Giant Weasel | 1/8 | Beast | yes |
| Goblin Minion | 1/8 | Fey (Goblinoid) | yes |
| Guard | 1/8 | Humanoid | yes |
| Kobold Warrior | 1/8 | Dragon | yes |
| Manes | 1/8 | Fiend (Demon) |  |
| Mastiff | 1/8 | Beast | yes |
| Stirge | 1/8 | Monstrosity | yes |
| Venomous Snake | 1/8 | Beast | yes |
| Warrior Infantry | 1/8 | Humanoid | yes |
| Animated Broom | 1/4 | Construct |  |
| Animated Flying Sword | 1/4 | Construct | yes |
| Dretch | 1/4 | Fiend (Demon) | yes |
| Giant Bat | 1/4 | Beast | yes |
| Giant Centipede | 1/4 | Beast | yes |
| Giant Frog | 1/4 | Beast | yes |
| Giant Lizard | 1/4 | Beast | yes |
| Giant Wolf Spider | 1/4 | Beast | yes |
| Goblin Warrior | 1/4 | Fey (Goblinoid) | yes |
| Grimlock | 1/4 | Aberration | yes |
| Priest Acolyte | 1/4 | Humanoid (Cleric) | yes |
| Pseudodragon | 1/4 | Dragon | yes |
| Skeleton | 1/4 | Undead | yes |
| Swarm of Bats | 1/4 | Swarm of Tiny Beasts | yes |
| Swarm of Rats | 1/4 | Swarm of Tiny Beasts | yes |
| Troglodyte | 1/4 | Monstrosity |  |
| Violet Fungus | 1/4 | Plant | yes |
| Winged Kobold | 1/4 | Dragon |  |
| Wolf | 1/4 | Beast | yes |
| Zombie | 1/4 | Undead | yes |
| Darkmantle | 1/2 | Aberration | yes |
| Gas Spore Fungus | 1/2 | Plant |  |
| Gray Ooze | 1/2 | Ooze | yes |
| Myconid Adult | 1/2 | Plant |  |
| Piercer | 1/2 | Aberration |  |
| Rust Monster | 1/2 | Monstrosity | yes |
| Scout | 1/2 | Humanoid | yes |
| Shadow | 1/2 | Undead | yes |
| Swarm of Insects | 1/2 | Swarm of Tiny Beasts | yes |
| Tough | 1/2 | Humanoid | yes |

### Zone II: The Sunken Crypts (floors 6-10) - 56 creatures

| Creature | CR | Type | In free SRD |
|---|---|---|---|
| Hyena | 0 | Beast | yes |
| Crocodile | 1/2 | Beast | yes |
| Gnoll Warrior | 1/2 | Fiend | yes |
| Hobgoblin Warrior | 1/2 | Fey (Goblinoid) | yes |
| Warhorse Skeleton | 1/2 | Undead | yes |
| Worg | 1/2 | Fey | yes |
| Animated Armor | 1 | Construct | yes |
| Bugbear Warrior | 1 | Fey (Goblinoid) | yes |
| Death Dog | 1 | Monstrosity | yes |
| Ghoul | 1 | Undead | yes |
| Giant Hyena | 1 | Beast | yes |
| Giant Spider | 1 | Beast | yes |
| Giant Toad | 1 | Beast | yes |
| Goblin Boss | 1 | Fey (Goblinoid) | yes |
| Imp | 1 | Fiend (Devil) | yes |
| Lacedon Ghoul | 1 | Undead |  |
| Myconid Spore Servant | 1 | Plant |  |
| Ogrillon Ogre | 1 | Giant |  |
| Quasit | 1 | Fiend (Demon) | yes |
| Specter | 1 | Undead | yes |
| Spy | 1 | Humanoid | yes |
| Animated Rug of Smothering | 2 | Construct | yes |
| Bandit Captain | 2 | Humanoid | yes |
| Berserker | 2 | Humanoid | yes |
| Cultist Fanatic | 2 | Humanoid | yes |
| Gelatinous Cube | 2 | Ooze | yes |
| Ghast | 2 | Undead | yes |
| Giant Constrictor Snake | 2 | Beast | yes |
| Gibbering Mouther | 2 | Aberration | yes |
| Gnoll Pack Lord | 2 | Fiend |  |
| Grick | 2 | Aberration | yes |
| Mage Apprentice | 2 | Humanoid (Wizard) |  |
| Mimic | 2 | Monstrosity | yes |
| Minotaur Skeleton | 2 | Undead | yes |
| Myconid Sovereign | 2 | Plant |  |
| Nothic | 2 | Aberration |  |
| Ochre Jelly | 2 | Ooze | yes |
| Ogre | 2 | Giant | yes |
| Ogre Zombie | 2 | Undead | yes |
| Poltergeist | 2 | Undead |  |
| Priest | 2 | Humanoid (Cleric) | yes |
| Spined Devil | 2 | Fiend (Devil) |  |
| Swarm of Stirges | 2 | Swarm of Tiny Monstrosities |  |
| Swarm of Venomous Snakes | 2 | Swarm of Tiny Beasts | yes |
| Wererat | 2 | Monstrosity (Lycanthrope) |  |
| Will-o'-Wisp | 2 | Undead |  |
| Bugbear Stalker | 3 | Fey (Goblinoid) | yes |
| Flaming Skeleton | 3 | Undead |  |
| Goblin Hexer | 3 | Fey (Goblinoid) |  |
| Green Hag | 3 | Fey | yes |
| Hobgoblin Captain | 3 | Fey (Goblinoid) | yes |
| Mummy | 3 | Undead | yes |
| Swarm of Crawling Claws | 3 | Swarm of Tiny Undead | yes |
| Vampire Familiar | 3 | Humanoid | yes |
| Wight | 3 | Undead | yes |
| Black Pudding | 4 | Ooze | yes |

### Zone III: The Forge Halls (floors 11-15) - 46 creatures

| Creature | CR | Type | In free SRD |
|---|---|---|---|
| Mud Mephit | 1/4 | Elemental |  |
| Smoke Mephit | 1/4 | Elemental |  |
| Steam Mephit | 1/4 | Elemental | yes |
| Dust Mephit | 1/2 | Elemental | yes |
| Magma Mephit | 1/2 | Elemental | yes |
| Magmin | 1/2 | Elemental | yes |
| Salamander Fire Snake | 1 | Elemental |  |
| Azer Sentinel | 2 | Elemental | yes |
| Bulette Pup | 2 | Monstrosity |  |
| Gargoyle | 2 | Elemental | yes |
| Basilisk | 3 | Monstrosity | yes |
| Hell Hound | 3 | Fiend | yes |
| Knight | 3 | Humanoid | yes |
| Minotaur of Baphomet | 3 | Monstrosity | yes |
| Scout Captain | 3 | Humanoid |  |
| Warrior Veteran | 3 | Humanoid | yes |
| Werewolf | 3 | Monstrosity (Lycanthrope) |  |
| Ettin | 4 | Giant | yes |
| Gnoll Fang of Yeenoghu | 4 | Fiend |  |
| Guard Captain | 4 | Humanoid | yes |
| Helmed Horror | 4 | Construct |  |
| Red Dragon Wyrmling | 4 | Dragon (Chromatic) | yes |
| Tough Boss | 4 | Humanoid | yes |
| Wereboar | 4 | Monstrosity (Lycanthrope) |  |
| Bulette | 5 | Monstrosity | yes |
| Earth Elemental | 5 | Elemental | yes |
| Fire Elemental | 5 | Elemental | yes |
| Flesh Golem | 5 | Construct | yes |
| Gladiator | 5 | Humanoid | yes |
| Gorgon | 5 | Construct | yes |
| Half-Dragon | 5 | Dragon | yes |
| Salamander | 5 | Elemental | yes |
| Troll | 5 | Giant | yes |
| Xorn | 5 | Elemental | yes |
| Azer Pyromancer | 6 | Elemental |  |
| Cyclops Sentry | 6 | Giant |  |
| Galeb Duhr | 6 | Elemental |  |
| Hobgoblin Warlord | 6 | Fey (Goblinoid) |  |
| Mage | 6 | Humanoid (Wizard) | yes |
| Bandit Deceiver | 7 | Humanoid |  |
| Shield Guardian | 7 | Construct | yes |
| Stone Giant | 7 | Giant | yes |
| Brazen Gorgon | 9 | Construct |  |
| Clay Golem | 9 | Construct | yes |
| Fire Giant | 9 | Giant | yes |
| Stone Golem | 10 | Construct | yes |

### Zone IV: The Underdark Reaches (floors 16-20) - 39 creatures

| Creature | CR | Type | In free SRD |
|---|---|---|---|
| Black Dragon Wyrmling | 2 | Dragon (Chromatic) | yes |
| Ettercap | 2 | Monstrosity | yes |
| Quaggoth | 2 | Monstrosity |  |
| Doppelganger | 3 | Monstrosity | yes |
| Grell | 3 | Aberration |  |
| Hook Horror | 3 | Monstrosity |  |
| Nightmare | 3 | Fiend | yes |
| Phase Spider | 3 | Monstrosity | yes |
| Quaggoth Thonot | 3 | Monstrosity |  |
| Water Weird | 3 | Elemental |  |
| Banshee | 4 | Undead |  |
| Bone Naga | 4 | Undead |  |
| Chuul | 4 | Aberration | yes |
| Flameskull | 4 | Undead |  |
| Ghost | 4 | Undead | yes |
| Juvenile Shadow Dragon | 4 | Dragon |  |
| Shadow Demon | 4 | Fiend (Demon) |  |
| Cambion | 5 | Fiend |  |
| Night Hag | 5 | Fiend | yes |
| Otyugh | 5 | Aberration | yes |
| Revenant | 5 | Undead |  |
| Roper | 5 | Aberration | yes |
| Vampire Spawn | 5 | Undead | yes |
| Wraith | 5 | Undead | yes |
| Drider | 6 | Monstrosity | yes |
| Ghast Gravecaller | 6 | Undead |  |
| Graveyard Revenant | 7 | Undead |  |
| Grick Ancient | 7 | Aberration |  |
| Violet Fungus Necrohulk | 7 | Plant |  |
| Aberrant Cultist | 8 | Humanoid |  |
| Assassin | 8 | Humanoid | yes |
| Berserker Commander | 8 | Humanoid |  |
| Cloaker | 8 | Aberration | yes |
| Death Cultist | 8 | Humanoid |  |
| Elemental Cultist | 8 | Humanoid |  |
| Fiend Cultist | 8 | Humanoid |  |
| Fomorian | 8 | Giant |  |
| Gnoll Demoniac | 8 | Fiend |  |
| Spirit Naga | 8 | Fiend | yes |

### Zone V: The Abyssal Deep (floors 21-25) - 39 creatures

| Creature | CR | Type | In free SRD |
|---|---|---|---|
| Bearded Devil | 3 | Fiend (Devil) | yes |
| Incubus | 4 | Fiend | yes |
| Succubus | 4 | Fiend | yes |
| Barbed Devil | 5 | Fiend (Devil) | yes |
| Barlgura | 5 | Fiend (Demon) |  |
| Mezzoloth | 5 | Fiend (Yugoloth) |  |
| Chasme | 6 | Fiend (Demon) |  |
| Vrock | 6 | Fiend (Demon) | yes |
| Oni | 7 | Fiend | yes |
| Young Black Dragon | 7 | Dragon (Chromatic) | yes |
| Chain Devil | 8 | Fiend (Devil) | yes |
| Hezrou | 8 | Fiend (Demon) | yes |
| Vampire Nightbringer | 8 | Undead |  |
| Bone Devil | 9 | Fiend (Devil) | yes |
| Glabrezu | 9 | Fiend (Demon) | yes |
| Nycaloth | 9 | Fiend (Yugoloth) |  |
| Aboleth | 10 | Aberration | yes |
| Cultist Hierophant | 10 | Humanoid |  |
| Haunting Revenant | 10 | Undead |  |
| Spy Master | 10 | Humanoid |  |
| Warrior Commander | 10 | Humanoid |  |
| Yochlol | 10 | Fiend (Demon) |  |
| Young Red Dragon | 10 | Dragon (Chromatic) | yes |
| Bandit Crime Lord | 11 | Humanoid |  |
| Behir | 11 | Monstrosity | yes |
| Dao | 11 | Elemental (Genie) |  |
| Death Knight Aspirant | 11 | Undead |  |
| Horned Devil | 11 | Fiend (Devil) | yes |
| Arcanaloth | 12 | Fiend (Yugoloth) |  |
| Archmage | 12 | Humanoid (Wizard) | yes |
| Archpriest | 12 | Humanoid (Cleric) |  |
| Erinyes | 12 | Fiend (Devil) | yes |
| Questing Knight | 12 | Humanoid |  |
| Nalfeshnee | 13 | Fiend (Demon) | yes |
| Rakshasa | 13 | Fiend | yes |
| Shadow Dragon | 13 | Dragon |  |
| Vampire | 13 | Undead |  |
| Purple Worm | 15 | Monstrosity | yes |
| Iron Golem | 16 | Construct | yes |

### Zone Deep: Past floor 25 (guardians and rare finds) (floors 26+) - 20 creatures

| Creature | CR | Type | In free SRD |
|---|---|---|---|
| Adult White Dragon | 13 | Dragon (Chromatic) | yes |
| Ultroloth | 13 | Fiend (Yugoloth) |  |
| Adult Black Dragon | 14 | Dragon (Chromatic) | yes |
| Ice Devil | 14 | Fiend (Devil) | yes |
| Adult Green Dragon | 15 | Dragon (Chromatic) | yes |
| Mummy Lord | 15 | Undead (Cleric) | yes |
| Salamander Inferno Master | 15 | Elemental |  |
| Vampire Umbral Lord | 15 | Undead |  |
| Adult Blue Dragon | 16 | Dragon (Chromatic) | yes |
| Marilith | 16 | Fiend (Demon) | yes |
| Adult Red Dragon | 17 | Dragon (Chromatic) | yes |
| Death Knight | 17 | Undead |  |
| Dracolich | 17 | Undead |  |
| Goristro | 17 | Fiend (Demon) |  |
| Demilich | 18 | Undead |  |
| Balor | 19 | Fiend (Demon) | yes |
| Pit Fiend | 20 | Fiend (Devil) | yes |
| Lich | 21 | Undead (Wizard) | yes |
| Blob of Annihilation | 23 | Ooze (Titan) |  |
| Ancient Red Dragon | 24 | Dragon (Chromatic) | yes |

### Met in events only (not fought as wild monsters)

| Creature | How you'd meet it |
|---|---|
| Sphinx of Wonder, Sphinx of Lore, Sphinx of Secrets, Sphinx of Valor | The riddle event, scaled by floor |
| Brass, Bronze, Copper, Gold and Silver Dragon Wyrmlings | A rare friendly dragon that bargains: a favour or a gift, and sometimes it offers to join |
| Faerie Dragon Youth / Adult, Sprite, Pixie | Lost fey with a trick, a gift or a riddle |
| Couatl, Deva | Rare shrines deep down |
| Flumph | Also wild on floors 1–5; harmless and helpful if left alone |

### Left out

- **Signature creatures held back for now** (see section 2): beholders and their kin, mind flayers,
  intellect devourers, githyanki, githzerai, carrion crawlers, displacer beasts, umber hulks,
  yuan-ti, kuo-toa, slaadi.
- **Don't belong underground:**
  - Sea creatures (sharks, merfolk, sahuagin, kraken, dragon turtle).
  - Sky and mountain creatures (rocs, griffons, pegasi, aarakocra).
  - Plains and forest creatures (centaurs, thri-kreen, dinosaurs, horses, treants, blights).
  - Arctic creatures (yeti, remorhaz, winter wolves).
  - Modrons, animal lords and most titans.
  - Any of these could still appear through a planar rift later if you'd like.

## 14. Build plan

Each stage ends with a playable game, balance-checked and tested:

1. **Foundations:**
   - Potential.
   - Peoples and names.
   - The three gear slots and weapon-driven attacks.
   - War bands.
   - A converter that turns a creature's stats into Deepbound's format.
2. **Floors 1–10:**
   - Zones I and II.
   - The six starting companions.
   - Guardians on floors 5 and 10.
   - Floors 11–25 still have the old monsters until stage 3.
3. **Floors 11–20:**
   - Zones III and IV.
   - The Broken Shield, with hiring, wages, morale, desertion and escapes.
4. **Floors 21+:** Zone V, the deep guardians, the new events and lairs.
5. **Finish:**
   - Full balance pass.
   - New portraits for the new body shapes (humanoids, skeletons, cubes, dragons, devils...).
   - A credits page for the open rules.
   - Starting fresh.

## Progress

- **Stage 1 (done):** Potential, feats, peoples and names, weapons/armour/trinkets, war bands.
- **Stage 2 (done):** floors 1-10 are D&D creatures (105 wild, plus promotions and four guardians),
  six starting companions, twelve war bands. Built by `tools/roster.py` from `tools/roster_spec.py`.
- **Stage 3 (done):** floors 11-20 are D&D creatures (the Forge Halls and the Underdark Reaches), with
  guardians on floors 15 and 20 and fourteen more war bands; promotions can branch. The Broken Shield:
  Brask in the town square hires out sellswords (fee, wage each trip, morale, warned desertion, oaths at
  Loyal); humanoids bound by force start Resentful and may slip away from the party in town; Geas scrolls.
- **Stage 4 (done):** floors 21-25 (devils, demons, yugoloths, aboleths, vampires, golems) and the deep
  (adult and ancient dragons, balors, pit fiends, liches) are D&D creatures; the original bestiary no
  longer roams. Floor 25 is guarded by a Lich, a Vampire or a Mummy Lord; past it twelve deep guardians
  rotate (`SP.DEEP_BOSSES`). Four new war bands (devil legion, demon horde, yugoloths, tempters' court).
  New floor events: a delving adventurer who may join, prisoners to free, cult rituals to stop before
  they finish, dragon lairs, and a wandering trader. New promotions up to the ancient red dragon and the
  lich (via a phylactery).
- **Stage 5 (done):** the original bestiary is gone from species.toml; thirteen new portraits (giant,
  cyclops, ettin, troll, great wyrm, knight, mage, priest, rogue, archer, naga, mephit, great fiend);
  catalysts promote D&D creatures (moonstone: giant rat to wererat, dream pearl: green to night hag...).
  Credits on the title screen and in CREDITS.md (SRD 5.2 attribution, Fan Content Policy notice, every
  creature listed under its book; tools/roster.py keeps the lists current). Save format 3: older saves are
  moved to "Deepbound backups/Before the D&D update" on first start, never deleted. Balance pass against
  the pre-overhaul game: floor 3 gentle, the Crypts' heavier creatures from floors 7-8, no wild lift on
  floors 14-15; a fled foe now leaves the map (it once looped forever). 8 of 8 long games won.

- **After the overhaul:** casters are born to schools of magic (24 schools across mages, priests, cultists
  and druids; every leftover spell has a home); 34 signature creatures (beholders, mind flayers, the gith,
  yuan-ti, kuo-toa, slaadi, the druid...) with four new war bands, a beholder on floor 20 and a death
  tyrant among the deep guardians; binder skill checks (Persuasion, Intimidation, Stealth, Insight);
  short rests with Hit Dice; know your enemy; guardian lair actions (18 lairs, guardians re-tuned).

- **Nuzlocke and RPG round:** Nuzlocke rules (the default for new games; Classic stays a choice) with D&D
  death saves, the Fallen, and raising dead humanoids as undead (Mortimer, Animate Dead; the Risen trait,
  resentment); faction reputation (hostile factions hunt you, friendly ones help); concentration; Shield,
  Parry and Deflect reactions (from the Monster Manual); bestiary lore tiers and filters; gear comparison;
  heal the party (H).

## 15. Decisions made

1. Zone IV becomes the **Underdark Reaches**.
2. **Fresh start** when the overhaul is finished; old saves are backed up, not deleted.
3. **Vessel limits: yes.** A vessel too weak for a creature can't hold it (or at worst has a vanishing chance).
4. The roster and guardian list stand as written.

The creature numbers this design draws on are kept in `tools/data/creatures.json` (made by
`tools/mmextract.py`): numbers and names only, no text from the book.
