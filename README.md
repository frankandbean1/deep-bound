# Deepbound

An original terminal roguelite where you play a **Binder**: a summoner who goes down into a
dungeon under the town of Lanternfall, binds wild monsters into vessels, and fights
turn-based battles that use 5e-style dice.

## Running it

Requires Python 3.8+ and a terminal at least 80×24 (bigger is better).

```
python3 play.py          # or: python3 -m deepbound
```

On **Windows**, install curses support first: `pip install windows-curses`.

Your save is stored at `~/.deepbound/save.json`; set `DEEPBOUND_SAVE_DIR` to put it somewhere else.
The game autosaves on every new floor and when you return to town. `Q` saves and quits, and so does Hob at the Last Lantern.

## Controls

| Key | Action |
|---|---|
| Arrows / WASD / numpad | Move (numpad 7 9 1 3 move diagonally). Walk into things to interact. |
| `>` | Go down the stairs, or walk to them if you've found them |
| `o` | Auto-explore (stops when something comes into view; any key interrupts) |
| `l` | Look: move a cursor to identify things, Tab jumps between them |
| `.` / `z` / `5` | Wait a turn |
| `i` `p` `b` `j` `c` `m` | Inventory, party, bestiary, contracts, binder sheet, message log |
| `f` | Toggle fast battle text |
| `?` | Help |
| `Q` | Save and quit |

In menus: arrows and Enter, number keys, Esc to go back.

## How it plays

**Town (Lanternfall).** Maren at the Shrine heals for free. Bram sells provisions and buys
loot. Wick sells binding vessels. Ysolde at the Delvers' Guild gives contracts and recovers
lost monsters for gold. Thessaly the Arcanist sells ascension catalysts and reshapes traits.
Ollo runs the Menagerie, which is your monster vault. Pell rewards bestiary progress,
Tamsin judges aptitudes, and Hob at the Last Lantern trades rumours. The well leads down.

**The dungeon.** 25 floors across five biomes: Mossy Cellars, Sunken Crypts, Emberforge,
Feywild Rift and Abyssal Deep. Past floor 25 is the Endless Below. A guardian boss waits
on every 5th floor, one of two possible guardians each time the floor is made. Along the
way you find chests (some locked, some that bite), traps, fountains, shrines, waystones, caged monsters, a wandering peddler, a hermit, a sphinx with
riddles, rival binders, and lost delvers to rescue.

**Battles.** One monster is active at a time and your party holds up to 6. Each turn, either
your monster uses a technique or you act as the summoner: bind, use an item, switch, or run.
Summoner actions resolve first.

- Attacks roll d20 + proficiency + ability modifier against AC. A natural 20 crits (damage
  dice are doubled).
- Save techniques use a DC of 8 + proficiency + ability modifier. Many conditions allow a
  new save at the end of each turn.
- There are 13 damage types, with resistances, vulnerabilities and immunities. There are
  about 30 conditions (poisoned, frightened, paralyzed, restrained, charmed and more), plus
  advantage and disadvantage, Recharge 5–6 breath weapons and Legendary Resistance.
- Damage dice scale at levels 5, 11 and 17. At-will techniques never run out. Limited ones
  are restored in town.

**Binding.** When you throw a vessel, the DC is 8 + Binder Rank + vessel bonus + wounds +
the target's worst condition + bait + your lead monster's Charisma. The monster keeps
rolling its will save until it fails twice (it is bound) or succeeds twice (it escapes).
A natural 1 is an instant bind and a natural 20 is an instant escape. Rare, Gleaming,
high-level and Feral monsters have much more will. Legendaries can refuse failed seals.
Sleep, paralysis and nets help a lot. Each new species you bind raises your Binder Rank.

**Monsters.** There are 130 wild species in 5 rarity tiers, from Common up to Legendary, plus
10 floor guardians. Legendaries are extremely rare, and one appears only past floor 25.
Every individual is rolled separately:

- Per-stat aptitudes, giving a grade from F to S
- One of two species abilities, or a rare hidden one
- 0–2 traits (Mighty, Savage, Vampiric, Emberborn, Feral, Runt, Docile…)
- A random technique set, sometimes with a "wild" technique

Gleaming monsters (about 1 in 160) are recoloured, get +2 to every ability score and +1 AC,
and always have a good trait. Monsters level up to 20, gain ability score increases at
4/8/12/16/19, and learn new techniques. Many ascend (evolve) by reaching a level or by
using a catalyst. Field skills help while you explore: light, keen nose,
treasure sense, gleam sense, trapsense, lockpick, gold sense, herbalist, scavenger, healer,
cartographer, pathfinder and warden. Weak monsters often have the useful niches. A Gumsnail
glues failed vessels back together, a Wishpuff's jinx stops wild monsters rolling a natural
20 to escape, a Lanternfly senses Gleaming monsters, and a Dream Eater feasts on foes your
Puffcap put to sleep. Some monsters can only be bound once worn below half HP (Sovereign).

**Death.** If your whole party faints, you lose the party, your items and the gold you were
carrying. The Menagerie vault, your stash and banked gold stay safe, and the Guild can
recover lost monsters for a fee. Waystones on floors 5, 10, 15 and 20 let later runs start
deeper.

## Code layout

```
deepbound/
  core.py        dice, constants, 5e math
  conditions.py  status conditions
  techniques.py  ~140 techniques
  traits.py      abilities, traits, field skills
  species.py     140 species, evolutions, guardians, biomes
  items.py       items, vessels, catalysts, shop stock
  monster.py     individual monsters, generation, levelling
  battle.py      battle engine and AI
  dungeon.py     floor generation, FOV, spawning
  events.py      dungeon NPCs and features
  town.py        town map, NPCs, shops
  quests.py      contracts
  game.py        game state, save/load, run flow
  ui.py          curses interface
  bot.py, botplay.py   headless auto-player used for testing (python3 -m deepbound --bot)
```
