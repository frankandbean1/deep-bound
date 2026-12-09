# Deepbound

An original terminal roguelite where you play a **Binder**: a summoner who goes down into a
dungeon under the town of Lanternfall, binds wild monsters into vessels, and fights
turn-based battles that use 5e-style dice.

## Running it

**Just want to play?** Download the zip for your computer from the repository's **Releases** page, unzip it and double-click Deepbound: nothing to install, and it opens in your web browser. Or, with the source, double-click `Play Deepbound (Windows).bat` or `Play Deepbound (Mac).command`, which find Python (and point you to the download if it's missing) and open the game in the browser. `START HERE.txt` walks through it step by step. (To play in a terminal instead, run `python3 play.py`, or the built app with `--terminal`.)

New players are asked if it's their first time: if so, short tips guide the first trip down (the first battle, a monster weak enough to bind, the stairs, coming home), each shown once at the moment it matters, and battles show plain results. Both can be changed in Options (O).

Requires Python 3.11+ (for the built-in TOML reader) and a terminal at least 80×24 (bigger is better).

```
python3 play.py          # or: python3 -m deepbound
```

On **Windows**, install curses support first: `pip install windows-curses`.

**In a web browser.** `python3 play.py --web` (what the launchers and the built app do; the app takes
`--terminal` for a text window) runs the same game and shows it in a browser tab instead of a terminal. A small server on 127.0.0.1 (only this computer can reach it, and
only through the secret link it opens) sends the page the screen and passes keys and clicks back
(`deepbound/webplay.py`, drawing through `deepbound/webcurses.py`, a stand-in for curses). It needs
nothing installed, not even windows-curses. Keep its window open while playing; it stops a couple of
minutes after the last tab closes.

**Saves.** There are three save slots: `~/.deepbound/save.json` (slot 1, where a save from before slots
already is), `save2.json` and `save3.json`. *New game* asks which slot, *Continue* which game (with one, it
just loads it), and *Delete a saved game* clears one. *Back up or import saves* copies a slot into a
**Deepbound backups** folder in your user folder (named after the binder and the date), or brings a backup
from there or from Downloads into a slot, after checking it's a save this game can read
(`deepbound/backup.py`). Copy a backup file to another computer and import it there to carry a binder across. Set `DEEPBOUND_SAVE_DIR` to keep them somewhere else.
The game autosaves on every new floor and when you return to town. `Q` saves and quits, and so does Hob at the Last Lantern. `Esc` opens a menu with every screen, *Save game*, *Save and quit to title* and *Save and exit the game*.

**The fresh start.** Games saved before the monsters became D&D creatures can't be continued. The first
time this version starts, it moves them (with any replays recorded before the change) into a **Before the
D&D update** folder inside Deepbound backups, says where they went, and frees their slots. Nothing is
deleted.

**Replays.** Every run is recorded, and the last 20 are kept in `~/.deepbound/replays/`. A
recording holds the game as it stood when the run began, the dice's random state, and every key
you pressed. To watch one, pick *Watch a replay* on the title screen, or run
`python3 -m deepbound --replay FILE`. While it plays, space pauses, `+` and `-` change the speed,
and `q` stops. Playback uses the same dice, and at the end it checks that the run finished
exactly as recorded. The recording carries on if you save and quit in the middle of a run and
continue later.

## Controls

| Key | Action |
|---|---|
| Arrows / WASD / numpad | Move (numpad 7 9 1 3 move diagonally). Walk into things to interact. |
| `>` | Go down the stairs, or walk to them if you've found them |
| `o` | Auto-explore (stops when something comes into view; any key interrupts) |
| `l` | Look: move a cursor to identify things, Tab jumps between them |
| `.` / `z` / `5` | Wait a turn |
| `r` | Short rest: twice a floor, your monsters spend Hit Dice to heal (something may find your camp) |
| `H` | Heal the party: tops up every hurt monster with the fewest draughts that will do (Supreme Draughts are kept back) |
| `i` `p` `b` `j` `c` `m` | Inventory, party, bestiary, contracts, binder sheet, message log |
| `f` | Battle speed: slow, normal or fast |
| `O` | Options: battle speed, battle log short (no dice arithmetic) or full, mouse, simple lines, classic colours, colour-blind colours. Saved in `settings.json` |
| `?` | Help |
| `Esc` | Menu: party, inventory, binder sheet, contracts, bestiary, log, history, help, options, save, save and quit to title, save and exit |
| `Q` | Save and quit |

In menus: arrows and Enter, number keys, Esc to go back.

**Battle screen.** A fight starts with a moment on the map: the foe is marked and a box names it.
The battle screen shows the foe's card (top right), yours (left), the battle log, and on wide
windows your whole team beside the log, where the command menu opens. The log keeps the last round
bright and dims older ones. `Tab` (or clicking `[Tab] map` on the top line) shows the dungeon map
mid-fight; `c` switches between the short and full log and `f` changes the battle speed (slow, normal,
fast), at pauses and in the command menu. A card at the end sums up the battle: what was defeated or bound, gold, XP per
monster, level-ups, anything that fainted, and the team's health. Then you're back on the map, where
the messages from your last move are bright and older ones dimmed.

**Screens.** Party, Items, shops and every "choose a monster" moment (the Menagerie, using an item,
switching in battle) are full screens: the list on the left, and on the right a card for the
selected entry (portrait, HP and XP bars, techniques, ability, traits, gear and bond for a monster;
price, what you have and what it does for an item). A monster's own sheet has clickable tabs and
titled sections. Every one of them takes keys, number keys or clicks, and says its keys on the
bottom line.

**The map.** Walls are drawn as stone blocks (`▓`) and floor as soft dots (`·`). What you can see is
lit by your light: stone close to you is brightest, and it fades toward the edge of your light radius.
Places you've seen but can't see now sink into shadow. (With Simple lines on, walls and floor are `#`
and `.` again.)

**Colours.** The game uses a dim, candle-lit dungeon palette (`deepbound/theme.py`): parchment
text, old gold for headings, oxblood, moss, verdigris, worn steel and arcane plum, grey stone for
walls and lines, and soot behind it all in the browser. It needs a terminal with 256 colours (most
have them; the browser always does). Elsewhere, or with **Classic colours** on in Options, the
terminal's own bright colours are used.

**Sound and feel.** In the browser, battles make small synthesised sounds (no sound files): dice for each
roll, a thump for a hit (sharper on a critical), a swish for a miss, a falling tone when something faints,
a chime when a bind holds, a rising tune on a level-up, and fanfares for a win or a defeat, plus cues for an
encounter and a milestone. The ♪ button beside A−/A+ mutes them (remembered). The screen flashes on a
critical hit (the terminal uses its visual bell), and health bars slide down over a few frames instead of
jumping (not on Fast). The sounds come from the battle messages the screen already shows, so the battle
engine and its logs are unchanged.

**Music.** The browser also plays music, made up as it plays (no music files): a gentle tune on the title
screen and in Lanternfall, a slow, sparse drone in the Undervault, a driving beat in battle, and a heavier,
faster one against a guardian. It fades from one to the next. The ♫ button turns the music off while
keeping the sound effects; ♪ mutes everything.

**Hits you can see.** When a monster is hit, its card jolts and flashes red as its health bar slides
down; healing flashes it green (not on Fast).

**Big map tiles.** Options (`O`) has *Big map tiles*: each dungeon tile is drawn two columns wide, so the
map looks square and closer (showing less of the floor at once). In the browser, A+ and A− also change
the size of everything.

**Colour-blind colours** (Options) swap in an Okabe-Ito set that stays apart for every kind of colour
blindness: health bars go bluish green, gold, vermilion, and rarities and damage types use the same set
(rarity also always shows a letter). In the browser, the **A− / A+** buttons in the bottom-right corner
make the text smaller (more of the map) or bigger; the page remembers the size.

Boxes and health bars use box-drawing characters (`┌─┐`, `█░`). Where a terminal can't show them
(it isn't UTF-8), or with **Simple lines** on in Options, they fall back to `+-|` and `#.`.

**Mouse.** Click a menu option to choose it. Click the map to walk there by the known way (it stops if a
new monster comes into view); click a monster, person or chest next to you, or a little way off, to walk
up and into it; click the stairs you stand on to go down. Right-click goes back, the wheel scrolls menus
and the message log, and `[?] help` on the top line opens the help. Clicks are recorded in replays like
keys. Turn the mouse off in Options to select text in the terminal.

## How it plays

**Town (Lanternfall).** Maren at the Shrine heals for free. Bram sells provisions and buys
loot. Wick sells binding vessels. Ysolde at the Delvers' Guild gives contracts and recovers
lost monsters for gold. Thessaly the Arcanist sells ascension catalysts and reshapes traits.
Garrick the Harnessmaker sells monster gear. Ollo runs the Menagerie, which is your monster vault. Pell rewards bestiary progress,
Tamsin judges aptitudes, Hob at the Last Lantern trades rumours, Brask at the Broken Shield hires out
sellswords, and Mortimer the necromancer, out by the old graves, raises the fallen. The well leads down.

**Nuzlocke or Classic.** A new game chooses its rules, for good. Under **Nuzlocke** (the recommended way
to play) a monster that drops to 0 HP is dying, not fainted: at the end of every round it rolls a d20
death save (10 or more holds; a natural 1 counts twice; a natural 20 wakes it with 1 HP). Three successes
and it's stable, three failures and it's dead. After a battle a healer in the party saves the dying, or
the binder tries a Medicine check; the rest roll on until stable or dead. A Revival Feather wakes the
dying but can't touch the dead, and a wiped party dies. The dead go in the Menagerie's **Fallen** tab, with
where and to what they fell. **Dead humanoids can come back:** Mortimer raises them for gold, and an
Animate Dead scroll raises one that fell on this trip, on the spot. They rise as undead of matching
strength (a zombie or skeleton, up through ghoul, ghast, wight and revenant to a death knight aspirant),
keeping their name, people, personality, level and half their bond, scarred with the Risen trait, and
resentful: until one trusts you again it may turn on you and stalk off into the dark. Under **Classic**
rules a fainted monster just needs healing, and the Guild recovers a wiped party for gold. Daily Delve
loaners never die.

**You, the summoner.** When you start you choose a path and a background. The path gives
you a perk and a power you can use once per battle as your summoner action:

- **Sealwright:** +2 binding DC. Power: *Binding Glyph* (restrain a wild foe, +2 binding DC
  for the rest of the battle).
- **Beastwarden:** bonds grow faster and the party heals a little each floor. Power:
  *Rallying Call* (heal your monster and clear fear, charm, sleep and daze).
- **Battlemage:** your monsters get +1 to hit. Power: *Arcane Bolt* (force damage that never
  misses).
- **Delver:** more light, more gold, and a sharp eye for traps. Power: *Flash Powder* (blind
  the foe).

Backgrounds (Herbalist's Apprentice, Merchant's Child, Guild Scholar, Trapper, Grave-Tender)
add a smaller perk and some starting gear. Each time your Binder Rank rises you pick a talent,
such as +1 AC for your monsters, cheaper shops, another use of your power, or full XP for
monsters on the bench. From rank 3 there are trade-offs (Glass Cannon: +2 to hit, -2 AC; Dark
Binder: +2 binding DC, -2 light...), and each path has two talents of its own, at ranks 4 and 7,
that sharpen its power or its style. At Binder Rank 10 your path reaches its capstone:
Unbreakable Seal (a natural 20 no longer shatters your vessel), Last Stand (once per battle a
monster holds on at 1 HP), Arcane Conduit (your monsters crit on 19-20) or Old Hand (you always
escape wild battles). Thessaly can retrain your talents for a fee. Press `c` to see
your sheet.

**The dungeon.** 25 floors across five zones: the Upper Warrens, the Sunken Crypts, the Forge Halls,
the Underdark Reaches and the Abyssal Deep. Past floor 25 is the Endless Below. Floors come in four
layouts (halls, caverns, pillared halls and warrens), weighted by biome, and some are split by
water, lava, a fey rift or the void, which you can see across but not cross. About a third of
floors from floor 3 down have a condition: Lightless, Teeming, Hoard, Gleaming Vein, Blood
Moon (battles turn frenzied sooner), Sanctuary, Migration (monsters from deeper down),
Trapped or Restless. Guardian floors never do. A guardian boss waits
on every 5th floor, one of three possible guardians (four on floor 20) each time the floor is made, with a name and
a title of its own ("Grukk the Savage, Tyrant of the Warrens") and magic arms that it drops for you.
A guardian never fights alone: it is a double battle against the guardian and one of its followers (a
Goblin Boss's goblins and worgs, a Lich's wraiths and flameskulls...), two levels lower, with more
stepping in as each falls. Bring the guardian down, or bind it, and the rest scatter. Every guardian fights in its **lair**, and
once a round, before anyone moves, the lair itself acts: rocks fall in the goblins' war camp, magma
bursts in a red dragon's cavern, skeletal hands claw up in the crypts, eyes open in the beholder's walls,
the lich's phylactery lashes out. Along the
way you find chests (some locked, some that bite), traps, fountains, shrines, waystones, caged monsters, a wandering peddler, a hermit, a sphinx with
riddles, rival binders, lost delvers to rescue, war bands, adventurers who may join you, prisoners to
free, cult rituals to stop before they finish, dragons asleep on their hoards, and a wandering trader.

**Rarer sights.**
- *Notables:* now and then an ordinary armed humanoid (a bandit, a kobold, a duergar...) carries a Rare
  weapon or armour (Very Rare, now and then, from floor 10). The sidebar marks it `$`, look mode names
  the piece, and so does the encounter. A notable is a level up on its kin, with good aptitudes and a
  star more Potential: worth binding to keep for the long run, and its rare piece drops more often than not.
- *Strays:* about one wild monster in a hundred is a Rare or Very Rare creature from far deeper down,
  a level or two above the floor. "Something that doesn't belong this close to the surface prowls this
  floor," the log warns. Lure incense makes them three times as likely.
- *Slavers* (from floor 6): a war band leading a captive in chains, something that doesn't belong in the
  dungeon at all (a tortle, a giff, a hunting raptor). Fight them, buy the captive, or talk them out of it,
  and the freed captive can join you.
- *Planar rifts* (from floor 8): a tear in the air, and something from another plane steps through (an
  eladrin of one of the four seasons, a frost salamander). Fight it, or bind it.

**Rival binders and Champions.** Rival binders (`@` in magenta) are more common, and from floor 10 a floor
can hold two. Two in three now have a theme: a Beastmaster with beasts, a Gravebinder with the dead, a
Pact-Binder with fiends, a Web-Mistress with spiders, a Gearwright with constructs, a Grovekeeper, a
Wyrm-Sworn, a Mind-Binder, a sellsword captain. They train their monsters the way you train yours, more
the deeper they are: from floor 6 better aptitudes and a Familiar bond; from 12 an infusion and practised
techniques; from 18 a Trusting bond; from 24 a second infusion, mastered techniques and a Loyal bond. So
deep rivals field tougher teams than the wild monsters around them, while the wild monsters stay as they
were. Now and then (about one floor in sixteen, from floor 4, never on a guardian's floor) a **Champion**
waits for a challenger: a full themed team (four to six), levels above the floor, trained as hard as a
binder can. You can decline. Beat one for a big purse, a fine piece of gear, a bundle of essences and the
Champion's seal, listed on your binder sheet.

**Battles.** One monster is active at a time and your party holds up to 6. Each turn, either
your monster uses a technique or you act as the summoner: bind, use an item, switch, or run.
Summoner actions, including your path power, resolve first.

**Double battles.** From floor 3, some wild monsters roam in pairs (the sidebar marks them
`+1`, and look mode names the companion): about one in seven at first, rising to about one in three
by floor 12. From floor 8 wild monsters also run a level above the floor's usual level (not on floors
14-15, where giants and golems arrive, nor from floor 21, where the fiends' own strength does the work), so
a team that has kept pace still has to watch its health between fights. Half of the rival binders with two or more monsters
fight two at a time, and Corvin does from floor 13. In a double battle your first two healthy
monsters fight side by side. Each one picks a technique and a target, or gives up its turn so
you can act as summoner. You get one summoner action per round. Area techniques (Fireball,
breath weapons, Thunderwave, Earth Tremor and others) hit both foes for 75% damage each. You can
bind one of a pair and keep fighting the other.

Beside a partner, every monster can also **Help** (goes early; the partner's next attack has
advantage, or its next save technique +2 DC) or **Guard** (goes first; until its next turn it
takes the single-target attacks aimed at its partner, with +2 AC; area techniques still catch
both). Healing techniques (Cure Wounds, Unholy Mend, False Life, Lay on Hands, Purify) can be
used on the partner, and Pack Tactics also gives advantage against a foe the partner has already
hurt this round. Foes use all of this too. Monsters in a double battle gang up on whichever of yours is weakest, and from floor 6 the companion is a level or more
stronger, so a pair costs about twice a single fight. A fainted monster's place is filled from your
bench, and when the bench is empty the survivor fights on alone.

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
Sleep, paralysis and nets help a lot. Each new species you bind raises your Binder Rank. With a full
party you can swap the new monster in for one of your six, who goes back to Ollo's Menagerie. The
choice shows the new monster side by side with each party member (HP, AC, attacks, scores, moves,
gear, bond; the better number of each pair in green). The Menagerie has the same view: *Compare
with...* on any monster, and when swapping between party and storage.

**Monsters.** Every monster is a real D&D creature (Monster Manual 2025 and the open SRD 5.2, Volo's
Guide to Monsters and Mordenkainen's Tome of Foes): 454 wild species in 5 rarity tiers, from Common up to
Legendary, plus 16 floor guardians, 27 deep guardians (among them the demon princes and archdevils, each
in its own lair) and 10 that only come by slaver caravan or planar rift. Legendaries are extremely rare and only appear past floor 25. Each kind keeps its D&D
ability scores, armour class, saves, resistances and immunities, and its challenge rating sets its
**Potential** (1 to 5 stars): how fast it grows, the level where its growth slows (its peak), how hard
it is to bind and which vessels can hold it. A Humble kind peaks early but picks more **feats**, so a
well-built goblin still has a place beside a dragon; a Loyal monster at its peak can break through it.
Humanoids are born to a **people** (human, dwarf, elf, drow, halfling...) with a small trait, and get
a name in their people's style; goblins, giants, dragons, fiends, the gith and mind flayers are named too,
and so are xvarts, grungs, yuan-ti, derro, firenewts, tortles, giff and the fey (over 1,600 name parts in all).
**Casters are born to a school of magic:** a mage might be a Fire, Frost, Storm, Grave, Venom, Dream,
Ward or Shaper Mage (archmages can also be Star Mages); priests serve the Life, Light, War, Grave or
Tempest domain; cultists follow a death, venom, flame, madness or hex cult; druids keep the circles of
the Moon, the Land, Spores or the Sea. The school adds its spells and shows in the name ("drow Fire Mage").
Beholders, mind flayers, githyanki and githzerai, yuan-ti, kuo-toa, slaadi, displacer beasts, umber hulks
and their kin roam the Underdark and below.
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
cartographer, pathfinder and warden. Weak monsters often have the useful niches: a Giant Fire
Beetle lights the way, a Pseudodragon senses Gleaming monsters, a Homunculus gathers herbs, and a
Giant Weasel sniffs out treasure. Catalysts from Thessaly promote some kinds on the spot: a Giant
Rat into a Wererat with a moonstone, a Skeleton into a Flaming Skeleton with an ember core, a
Green Hag into a Night Hag with a dream pearl, an Archmage into a Lich with a phylactery.

**War bands.** From floor 2, some wild fights are war bands: a themed company (goblin raiders,
a necromancer's dead, a drow patrol, a devil legion...) with a leader, followers and sometimes a
beast, under its leader's name ("Zhuavik's Raiders"). They fight two at a time, with the rest
stepping in, and a band you break may offer a member's service.

**Your skills.** The binder has four D&D skills: Persuasion, Intimidation, Stealth and Insight. Your
path and background each train one (both training the same one gives expertise), the bonus grows with
Binder Rank, and your best monster in the skill's ability lends its modifier: a charming succubus helps
you talk, a stealthy displacer beast helps you creep. Checks come up where something is at stake: talk
a war band out of a fight, threaten it into dropping its gold (fail, and it strikes first), or creep up
and strike first yourself; haggle with Brask, a delving adventurer or a trader; demand captors hand over
their prisoner; creep up on a ritual or into a dragon's hoard; and see through a "prisoner" who is really
a doppelganger, a yuan-ti spy or an intellect devourer, before it strikes. The binder sheet (`c`) lists them.

**Short rests.** Each monster has Hit Dice equal to its level (at least two). Twice a floor, with no
monsters in sight, press `r` to make camp: hurt monsters spend Hit Dice to heal (the die + their CON modifier). A rest takes
time (a ritual nearby keeps chanting), something may find the camp first, and the dice come back in town.

**Know your enemy.** Once you've beaten or bound a kind of creature, you know its defences: in battle the
technique list marks each damaging technique x2 (it's weak to it), 1/2 (it resists) or 0 (immune). The
bestiary fills in the same way: defences after one win, where it lives and what it can do after three,
its full nature and what it ascends into once bound (or after six). Press `f` in the bestiary to filter
it by zone, creature type, challenge rating, or "seen but not bound". Choosing gear shows what it would
change against what the monster wears now ("+3 AC", "-1 to hit", "damage 1d6+3 -> 1d12+3"), and `H` on
the map tops up the whole party with the fewest draughts that will do.

**Concentration and reactions.** As in D&D, lasting spells such as Hold, Hypnotic Pattern, Web, Bless,
Haste and Blur need concentration: the caster keeps one going at a time, and damage makes it roll a CON
save to hold its focus; failing, fainting or leaving the field ends the spell at once. Once a round a
monster may also react to an attack that would hit: one that knows Shield casts it (+5 AC); trained
fighters with a Parry (knights, gladiators, veterans, death knights...) turn a melee blow aside (+3 AC);
and the githzerai, scout captains, mages and a few others deflect any attack (+3 AC).

**Reputation.** The war bands' factions remember you, from Hated to Allied (the binder sheet lists
them). Breaking one of their bands, freeing their prisoners, threatening them or breaking a cult's ritual
costs standing; talking a band down or giving one of its members work earns it. A hostile faction sends
its bands twice as often, sometimes tracks you down as you arrive on a floor, and is much harder to talk
down; a friendly one lets you pass, and may share draughts or mark the way down.

**Downtime.** Each trip home gives you 2 days of downtime (banked up to 6). Spend them with Hob at the
Last Lantern, or from the menu (`Esc`) in town:
- *Train a monster* (1 day, 15 gold a level): it drills with your strongest and gains half a level's
  experience. Only a monster behind your strongest can train, so newcomers catch up.
- *Research a creature* (1 day, 25 gold and more for stronger kinds): the next part of a bestiary entry,
  as if you'd fought more of them. Knowing a kind's defences shows them in battle.
- *Scribe a scroll* (1-3 days): a spellcaster in your party (a monster with a school of magic) scribes
  a Recall or Geas Scroll for half price, Animate Dead, or scrolls you can't buy: *Fireball* (8d6 fire
  to every foe, DEX save for half) and *Hold Monster* (WIS save or Paralyzed for 2 turns). The better
  scrolls open up as you attune deeper waystones.

**Shaping your monsters.** Beyond levels and gear:
- *Essences.* Beaten monsters sometimes leave their creature type's essence (Beast Sinew, Dragon Scale,
  Grave Dust... one for each of the 13 types); a guardian always leaves two.
- *Infusions.* **Ione the Grafter** (in the square) works essences into a monster for a small permanent
  bonus: +1 AC, a resistance, a little more HP, +1 to a score, or hits that add 1d4 fire, poison,
  necrotic... (the stronger ones carry a small cost, such as -1 initiative) Minor
  ones take 4 essences and 100 gold; major ones 8 essences and 300 gold, from level 8. A monster has one slot,
  and a second from level 10. Ione can also take one out (the essences are lost).
- *The tutor.* **Master Kel** (in the square) teaches a technique beyond a monster's own list: one that
  creatures of its type commonly know, or a spell of its school. It learns it a little later than its wild
  kin would (at two thirds of its level), for 40 gold plus 15 a level.
- *Techniques grow.* A technique one of your monsters uses often grows: **Practised** after 20 uses (+1 use,
  or +1 damage for an at-will move), **Mastered** after 60 (+1 to hit and to its save DC). The sheet shows it.
- *Rites.* Thessaly's *Rites of nature*: remove a flaw (250g), replace one trait with one of three you pick
  from (300g), or take back a monster's ability score increases and choose them again (150g).
- *Boons.* After each guardian, and sometimes at a shrine, choose 1 of 3 boons that last until you go home
  (+1 to hit, +1 AC, healing each floor, more gold or experience, a better binding DC...). The sidebar lists them.
- *Camp practice.* A short rest (`r`) can be spent practising instead of healing: one monster swaps in a
  technique from its own list, or takes an infusion from essences you carry (no gold needed at camp).

Wild monsters get none of this, and every bonus is small: a shaped monster is a little better than its wild
cousins, not a different creature.

**Hirelings.** Brask at the Broken Shield, in the town square, hires out sellswords: a signing fee,
then a wage each trip. Hirelings have morale; leave it unpaid or lose too often and they warn you,
then walk. At Loyal they swear to you for half pay. Humanoids you bind by force start Resentful
and may slip away from your party in town until they come round (a Geas scroll binds them for good).

**Fiends and their pacts.** A bound devil or demon serves because the binding holds it. Until its bond
reaches Trusting, each new floor there's a 1 in 8 chance it tests the pact: a Charisma check
(Persuasion or Intimidation, whichever is better) against DC 10 + a point for every three floors (+2 for
a Very Rare or Legendary fiend). Pass and it settles; fail and it strains at the pact (a warning, shown
on its sheet); fail again while it strains and it breaks loose and fights you then and there. Bind it
again and it's yours once more; beat it otherwise and it's banished to its own plane, gear and all. A
Geas scroll holds a fiend for good.

**Arms.** Creatures with hands carry D&D weapons, shields and armour (a guard's spear, chain shirt
and shield), which set their attacks and armour class; weapons have masteries (Topple, Sap, Vex, Cleave...).
Magic arms come in D&D rarities, Uncommon to Legendary, with a bonus and properties that grow with
rarity; the rarer ones get proper names ("Grimbite, Trident +3"). Arms a foe drops carry its name
("Jimmy's Halberd").

**Attunement.** As in D&D, the strongest pieces (Very Rare, Legendary) need attunement, and a monster
attunes to one at a time. A piece it isn't attuned to works as plain arms (a Very Rare longsword is
just a longsword) or, for a trinket, does nothing. Putting one on attunes to it; if the monster is
already attuned to another piece, you're asked which to keep. The gear screen marks each piece
*(attuned)* or *(not attuned)*, offers *Attune to...*, and shows what changes. Foes follow the same
rule, and a monster bound or hired with a great weapon stays attuned to it.

**Gear.** Each monster can also hold one trinket. There are 30 pieces: collars and charms
that add AC, accuracy or saves, bracers and amulets that raise an ability score, mantles that
resist an element, and brands whose hits add elemental damage. The rarest pieces only come
from chests, the peddler and guardians, and every guardian you beat drops one. They include a
Displacer Cloak, a Periapt of Closure (survive one knockout), a Mending Ring and a Berserker
Torc. Fit gear from the party screen (`p`, then Gear), at Garrick's, or at the Menagerie.
Gear stays on a monster in the vault.
Garrick can also reinforce a piece, worn or in the pack. The floor 5 waystone allows +1
and the floor 15 waystone allows +2. Each step adds +1 AC, accuracy or saves, +1 to a raised
ability, or +5% HP, depending on the piece. Pieces without numbers, such as mantles and
brands, gain +1 to saves instead. A step costs the base price times the next rank.

**Bonds.** Every monster that fights beside you, and every floor you go down together,
deepens its bond with you. Bonds climb from Wary to Familiar (+1 to saves, more XP), Trusting
(rallies once per battle when badly hurt), Loyal (refuses to fall once per battle) and
Soulbound (+1 AC and to hit). Monsters bound with a Heart Vessel start out Familiar. Check a
bond on the monster's sheet.

**Abilities, traits, feats and field skills.** Besides its two abilities and a hidden one, a monster may be
born with a trait or two (54 in all: good ones like Iron-Jawed, Tireless or Thunderborn; trade-offs like
Reckless, Bulky or Glass-Boned; flaws like Half-Blind or Thin-Skinned). Many creatures carry the signature
abilities of their stat blocks: a basilisk's **Petrifying Gaze**, a purple worm's or a giant toad's
**Swallow**, a doppelganger's or a werewolf's **Shapechanger**, an ettin's **Two Heads**, a hobgoblin's
**Martial Advantage**, a wereboar's **Relentless**, a demon's **True Sight**, a barghest's **Soul Eater**,
a grick's **Chameleon Skin**, **Mind Shield**. Creatures of modest Potential choose **feats** as they grow (21
in all, among them Grappler, Steeled Mind, Relentless Endurance, Observant, Mobile and Tactician, which teach
some of those same abilities). And 19 **field skills** help between fights, including the new **Lookout**
(camp is found half as often), **Mender** (Hit Dice heal half as much again at camp), **Essence Hunter**
(twice the essences), **Pack Mule** (half your purse comes home if the party falls) and **Omen-Reader**
(shrines, fountains, binders and events show on the map as you arrive).

Every monster also has a personality, which adds one way its bond grows: Brave (landing a
knockout), Gentle (being tended with healing items between fights), Proud (beating a guardian
or a rival), Playful (twice the bond from each new floor), Curious (binding a new species) or
Steadfast (coming through a won battle badly hurt). At Loyal it unlocks its personality's bond
technique, a fifth technique that uses its best ability: Valiant Strike, Kindly Light, Regal
Roar, Dazzling Trick, Insight Strike or Unyielding Stand. Some ascensions also wait for trust:
a Ghast becomes a Ghast Gravecaller, and a Vampire Familiar a Vampire Spawn, only at Trusting.

**Heroic Inspiration.** A monster that acts true to its personality is inspired: a Brave one lands a
knockout, a Proud one beats a guardian or rival, a Steadfast one comes through a won battle badly hurt,
a Gentle one is tended when below half HP, a Playful one reaches a floor deeper than you've ever been,
a Curious one sees you bind a new species. It holds one Inspiration at a time and keeps it between
fights; the first time it misses an attack or fails a saving throw, it spends it and rolls again.
Its sheet shows when it's inspired.

**After the win.** The floors past 25 go on, and now they hold **deep guardians**: on every fifth floor
(30, 35, 40...), one of thirteen deep guardians (adult and ancient dragons, a Balor, a Pit Fiend, a Death Tyrant, a
Dracolich, a Demilich, the Blob of Annihilation...) waits by the stairs, tougher the deeper it is. Who
guards which floor rotates: each time you come home after beating a deep guardian, the lineup moves on.
Beating one pays a bigger hoard (gold growing with depth, gear and an Astral Vessel), attunes its waystone
so you can start below it next time, and earns the Deep champion milestone. Once you've won, Captain
Ysolde's contract board posts bounties on the deep guardians too.

**Milestones.** Twenty-five goals between the guardians, each with a gold reward and a short
announcement when earned (`deepbound/milestones.py`):
- binding: the first wild bind, a Rare, a Very Rare, a Legendary, a Gleaming;
- the Bestiary: ten kinds, a quarter, half, all of it;
- guardians: the first, one beaten without anyone fainting, all four before the last, the win;
- depth: floors 10, 20, 30 and 40;
- trips: 1,000 gold home at once, six floors in one trip, ten safe trips in a row;
- also a full party, a wild pair beaten, five rivals beaten, a Loyal bond, and a deep challenge.

The History screen (`h`) has a Milestones tab: earned ones are ticked, and the rest show your
progress.

**A gentle start, and a warning.** On floors 1 to 3, wild monsters never roll the random extra
level, and rarity adds one level at most, so a new binder's starter isn't ambushed by something
far above it. Whenever the team is badly hurt (under 35% of its health, or one hurt monster left
standing), the sidebar says so, and walking into a fight or down the stairs asks first.

**Death.** If your whole party faints, you lose the party, your items and the gold you were
carrying. The Menagerie vault, your stash and banked gold stay safe, and the Guild can
recover lost monsters for a fee. Waystones on floors 5, 10, 15 and 20 let later runs start
deeper; beating a floor's guardian attunes its waystone. On a floor shallower than the deepest
you've reached, the way from where you arrive to the stairs is marked on your map, so `>` (or a click
on the stairs) takes you straight through.

**Difficulty.** You pick one when you start a game, and can change it from the Options screen
(`O`).
- *Lantern-lit*: your monsters take a quarter less damage, binding DCs are 2 higher, and a wipe
  keeps your items.
- *Undervault*: the standard game.
- *Deep Dark*: your monsters take a quarter more damage and binding DCs are 1 lower, but gold
  pays a quarter more.

**Challenges.** At the well you can turn on rules for your runs. Each one raises the gold you
bank at the end of a run:
- *Lone Binder* (+50%): only your lead comes down.
- *Empty Pockets* (+25%): your items stay in town.
- *Oathbound* (+25%): no binding.
- *Wild Surge* (+50%): wild monsters are two levels higher.

Whatever a challenge leaves in town comes back when the run ends, even if your party wipes.

**Daily Delve.** Also at the well. Everyone gets the same floors that day, made from the
date, with the same three level 5 monsters loaned by Pell, a small kit, and sometimes a rule
(Oathbound or Wild Surge). Your own party and items wait safely in town, and monsters you bind
are yours to keep. The score counts floors cleared, monsters bound and defeated, and a bonus for
getting home. Your best score for each day is kept.

## Code layout

```
deepbound/
  data/          the game's content, as TOML you can edit without touching code
    species.toml     140 species: stats, learnsets, evolutions, art, flavour
    techniques.toml  ~140 techniques
    items.toml       items, vessels, catalysts
    traits.toml      names and text for abilities, traits and field skills
    summoner.toml    summoner paths, backgrounds and talents
  datafiles.py   loads and checks the data files and merges in data packs from the mods folder
  core.py        dice, constants, 5e math
  conditions.py  status conditions
  techniques.py  the Tech type, loaded from techniques.toml
  traits.py      abilities, traits, field skills, loaded from traits.toml
  abilities.py   what each ability does, as a registry of battle hooks
  species.py     species, guardians, biomes
  items.py       items, legendary sigils, shop stock
  monster.py     individual monsters, generation, levelling
  battle/        battle engine and AI, one module per part (engine.py puts Battle together):
                 combatant, targeting, flow (main loop), summoner (actions), binding, turns,
                 techniques, effects (saves, conditions, damage), rewards, ai
  history.py     the run history (every trip, how it ended) behind the History screen
  theme.py       the colour theme
  battlelog.py   the short battle log (the same text without the dice arithmetic)
  dungeon.py     floor generation, FOV, spawning
  layouts.py     floor layouts, hazard terrain, floor conditions
  travel.py      pathfinding for auto-explore and travel-to-stairs
  events.py      dungeon NPCs and features
  town.py        town map, NPCs, shops
  quests.py      contracts
  summoner.py    loads summoner paths, backgrounds and talents
  game/          game state, one module per part (Game in __init__.py puts them together):
                 setup (new game, save, load), helpers, runs (town, trips, floors, wipes),
                 movement, interactions, battles, growth, useitems
  modes.py       difficulty, run challenges and the Daily Delve
  replay.py      recording runs key by key and playing them back
  validate.py    checks across data files (run at start-up when data packs are installed)
  saves.py       save-file versions, upgrades, and the fresh start for saves from before D&D
  settings.py    options kept between games (settings.json beside the save)
  ui/            curses interface, one mixin per area of the screen:
    base.py        drawing primitives, menus, dialogs, text input, colours
    field.py       the map view: town and dungeon, sidebar, main loop, look mode
    battle_ui.py   battle screens (single and double), action and target menus
    screens.py     inventory, party, gear, Menagerie, monster sheets, bestiary, contracts
    title.py       title screen, character creation, the top-level run loop
    text.py        the intro and help text
  bot.py, botplay.py   headless auto-player used for testing (python3 -m deepbound --bot)
tests/           pytest suite
tools/           golden logs, bot soak, guardian and wild-pair simulators (see Tests and tools)
examples/mods/    a sample data pack
```

### Adding content

- **A monster:** add a table to `data/species.toml`. A guardian (`boss = true`) lists the species
  it calls to its side in `minions`; tune it with `tools/bosssim.py`. If it needs a new portrait, add one to
  `art.py`.
- **Monster gear:** add an item with `kind = "gear"` to `data/items.toml`, using trait-style
  fields (`ac`, `hit`, `mods`, `resist`, `cond_immune`, `flags`, `rider`...). For a special
  effect, add a class to `abilities.py` registered with `@gear("<id>")`; it gets the same hooks
  as abilities.
- **A summoner talent or background:** add a table to `data/summoner.toml` using the effect
  fields listed at the top of that file. A talent can be limited to one path (`path`), open at a
  rank (`rank`), be marked a trade-off, or be a path's rank-10 `capstone`. A new path also needs a
  power, written in `Battle.use_power` in `battle/summoner.py`, and a capstone.
- **A technique or item:** add a table to `data/techniques.toml` or `data/items.toml`. Special
  behaviour, through `flags`, goes in `battle/techniques.py`. Give a save technique `flags = ["area"]` to
  make it hit both foes in a double battle.
- **An ability:** add its name and text under `[abilities.<id>]` in `data/traits.toml`. Then
  give it behaviour in `abilities.py` by subclassing `Ability`, registering it with
  `@ability("<id>")`, and overriding the hooks it needs, such as `on_enter`,
  `opponent_turn_start`, `regen`, `attack_adv`, `save_adv`, `resists`, `survive`, `on_kill`
  or `on_faint`. Simple passives only need class attributes like `ac = 2` or
  `cond_immune = ("prone",)`.

Then run the tests. They check that every reference between the data files resolves and that
every ability has behaviour.

### Data packs

You can add content without touching the game's files. A data pack is a folder in
`~/.deepbound/mods/`, or in `$DEEPBOUND_MODS_DIR` if that is set. It holds any of the data files
(`species.toml`, `techniques.toml`, `items.toml`, `traits.toml`, `summoner.toml`) and, optionally,
a `pack.toml` with `name`, `description`, `author`, `version` and `enabled`.

- An entry with a new id adds to the game. An entry with an existing id changes only the fields it
  gives: tables merge, other values replace. So `[healing_draught]` with just `price = 20`
  reprices the draught and leaves the rest alone.
- Packs load in folder-name order. A folder whose name starts with `_` or `.` is skipped, and so is
  a pack whose `pack.toml` says `enabled = false`.
- New items marked `shop = true` are sold in town. Vessels go to Wick, catalysts to Thessaly and
  the rest to Maren, each from its `unlock` floor. New gear goes on Garrick's shelf without the
  flag.
- A pack can use any ability, field skill, condition, portrait or technique flag the game has.
  New behaviour still needs code.
- When packs are installed, the game checks them at start-up. A mistake stops it with the pack
  file, the entry and the problem, for example
  `mods/frostbite/species.toml [rimeferret]: learns unknown technique 'rime_bitt'`.
- The loaded packs are listed on the title screen, and each save notes the packs it was played
  with. A save or replay that needs a pack you have removed says which one.

`examples/mods/frostbite/` is a small working pack: a two-stage frost ferret line, a technique, a
charm and a vessel. Try it with `DEEPBOUND_MODS_DIR=examples/mods python3 play.py`, or soak-test
a pack of your own with `DEEPBOUND_MODS_DIR=path/to/mods python3 tools/botsoak.py`. The test
suite and `tools/golden.py` always run on the base game alone.

## Tests and tools

```
python3 -m pytest                  # whole suite, about 15 seconds
python3 tools/golden.py diff       # what a change did to 792 seeded battles, as a text diff vs HEAD
python3 tools/golden.py update     # accept those changes (the suite checks the battles haven't changed)
python3 tools/botsoak.py           # auto-play 8 whole games in parallel: crashes, depth, win/loss by battle type
python3 tools/bosssim.py 200       # win rate of a typical party against each guardian
python3 tools/packsim.py 200       # what a wild pair costs a typical party, next to a single monster
python3 -m deepbound --bot         # watch the auto-player
python3 tools/build_app.py --zip   # a standalone app for this computer (needs: pip install pyinstaller)
python3 -m deepbound --self-test   # load everything and play a few hundred moves, no window
python3 tools/dashboard.py         # all of the above as one page: reports/balance.html (--quick for a fast look,
                                   #   --baseline reports/old.json to show the change since an earlier run,
                                   #   --check to fail if a guardian is clearly out of range)
```

Every Sunday GitHub runs the full balance check (`.github/workflows/balance.yml`; it can also be started by
hand from the Actions tab). The run's page shows a table of the guardians' win rates with their likely ranges,
the full report is attached to the run, and the run fails (GitHub sends an email) if a guardian is clearly
outside its 40-70% target.

The seeded battles put every ability on each side of a wild fight, a guardian fight, a rival
fight, an ambush, a wild pair and a double rival battle. If `test_golden` fails after a rules change you meant to make, run
`tools/golden.py diff`, check the changes are the ones you expected, then run `tools/golden.py update`.

Every push to GitHub runs the tests on Windows, Mac and Linux and builds the Windows and Mac apps (`.github/workflows/build.yml`). Publishing a release on GitHub (Releases, then Draft a new release, with a new tag such as v1.1) attaches the freshly built apps to it a few minutes later; pushing a `v*` tag does the same.

## Credits

Deepbound's monsters are Dungeons & Dragons creatures from the System Reference Document 5.2 and the
Monster Manual (2025). This work includes material from the System Reference Document 5.2 ("SRD 5.2") by
Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the
Creative Commons Attribution 4.0 International License, available at
https://creativecommons.org/licenses/by/4.0/legalcode. Deepbound is unofficial Fan Content permitted under
the Fan Content Policy. Not approved/endorsed by Wizards. Portions of the materials used are property of
Wizards of the Coast. ©Wizards of the Coast LLC. [CREDITS.md](CREDITS.md) lists every creature and which
book it comes from; the game shows the same notice under Credits on the title screen.
