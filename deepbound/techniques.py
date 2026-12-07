"""Techniques: the attacks, spells and tricks monsters use in battle.

Damage dice are written at tier 1 and multiply with the user's tier
(levels 1-4 x1, 5-10 x2, 11-16 x3, 17-20 x4), like 5e cantrip scaling.
uses=0 means at-will.  recharge=5 means "Recharge 5-6" (5e breath weapons).
"""
from dataclasses import dataclass


@dataclass
class Tech:
    id: str
    name: str
    kind: str              # attack | save | auto | heal | buff | curse | temphp | special
    stat: str = "STR"      # ability that powers it (attack bonus / save DC / heal mod)
    dice: str = ""
    dtype: str = ""
    uses: int = 0
    recharge: int = 0
    save: str = ""         # save ability for 'save' techniques (or rider save for attacks)
    half: bool = False     # half damage on a successful save
    hits: int = 1
    cond: str = ""
    dur: int = 2
    chance: float = 1.0    # chance the rider condition triggers on hit
    extra: tuple = ()      # (dice, dtype) bonus damage on hit
    flags: tuple = ()
    prio: int = 0
    melee: bool = True
    desc: str = ""

    @property
    def damaging(self):
        return ((bool(self.dice) and self.kind in ("attack", "save", "auto"))
                or "eye_ray" in self.flags or "prismatic" in self.flags)


TECHS = {}


def _add(t):
    TECHS[t.id] = t
    return t


def A(id, name, stat, dice, dtype, **kw):
    kw.setdefault("melee", stat == "STR" or kw.pop("melee_dex", False))
    return _add(Tech(id, name, "attack", stat, dice, dtype, **kw))


def S(id, name, stat, save, dice, dtype, **kw):
    kw.setdefault("melee", False)
    return _add(Tech(id, name, "save", stat, dice, dtype, save=save, **kw))


def BUFF(id, name, cond, dur, **kw):
    kw.setdefault("melee", False)
    return _add(Tech(id, name, "buff", kw.pop("stat", "WIS"), cond=cond, dur=dur, **kw))


def CURSE(id, name, cond, dur, **kw):
    kw.setdefault("melee", False)
    return _add(Tech(id, name, "curse", kw.pop("stat", "WIS"), cond=cond, dur=dur, **kw))


def HEAL(id, name, stat, dice, **kw):
    kw.setdefault("melee", False)
    return _add(Tech(id, name, "heal", stat, dice, **kw))


def SPECIAL(id, name, stat, **kw):
    kw.setdefault("melee", False)
    return _add(Tech(id, name, "special", stat, **kw))


# ---------------------------------------------------------------- at-will strikes
A("bite", "Bite", "STR", "1d8", "piercing", melee=True, desc="A solid bite.")
A("claw", "Claws", "STR", "1d4", "slashing", hits=2, desc="Two raking claw attacks.")
A("slam", "Slam", "STR", "1d8", "bludgeoning", desc="Hurls its body at the foe.")
A("gore", "Gore", "STR", "1d10", "piercing", desc="Impales the foe on horns or tusks.")
A("wriggle", "Wriggle", "DEX", "1d4", "bludgeoning", melee_dex=True,
  desc="A pitiful squirm. It's trying its best.")
A("quick_strike", "Quick Strike", "DEX", "1d6", "piercing", prio=1, melee_dex=True,
  desc="Always acts first.")
A("vine_lash", "Vine Lash", "DEX", "1d6", "slashing", melee_dex=True, desc="A whipping thorny vine.")
A("acidic_touch", "Acidic Touch", "STR", "1d8", "acid", desc="A dissolving pseudopod.")
A("corrode", "Corrode", "DEX", "1d4", "acid", flags=("corrode",), melee_dex=True,
  desc="Rusts and eats armor: target's AC drops by 1 for the battle (max -4).")
A("pilfer", "Pilfer", "DEX", "1d4", "slashing", flags=("pilfer",), melee_dex=True,
  desc="A cheeky swipe that steals coins on a hit.")
A("tongue_lash", "Tongue Lash", "DEX", "1d6", "bludgeoning", cond="prone", chance=0.3, melee_dex=True,
  desc="A sticky tongue. 30% to knock prone.")
A("bone_shard", "Bone Shard", "DEX", "1d8", "piercing", melee=False, desc="Hurls a splinter of bone.")
A("stone_toss", "Stone Toss", "STR", "1d10", "bludgeoning", melee=False, desc="Lobs a rock.")
A("ember_spit", "Ember Spit", "DEX", "1d8", "fire", melee=False, desc="Spits a glob of embers.")
A("ignite", "Ignite", "DEX", "1d6", "fire", cond="burning", chance=0.3, melee_dex=True,
  desc="A searing touch. 30% to set the target burning.")
A("reckless_attack", "Reckless Attack", "STR", "1d12", "slashing", flags=("reckless",),
  desc="Attacks with advantage, but attacks against it have advantage until its next turn.")
# ---------------------------------------------------------------- at-will spells
A("fire_bolt", "Fire Bolt", "INT", "1d10", "fire", melee=False, desc="A mote of flame.")
A("ray_of_frost", "Ray of Frost", "INT", "1d8", "cold", cond="slowed", dur=1, melee=False,
  desc="A frigid beam that slows the target.")
A("shocking_grasp", "Shocking Grasp", "DEX", "1d8", "lightning", flags=("adv_vs_armor",), melee_dex=True,
  desc="Advantage against targets with AC 16 or higher.")
A("chill_touch", "Chill Touch", "CHA", "1d8", "necrotic", cond="withered", dur=1, melee=False,
  desc="A ghostly grip. The target can't heal until its next turn.")
A("eldritch_blast", "Eldritch Blast", "CHA", "1d10", "force", melee=False, desc="A crackling beam of force.")
A("produce_flame", "Produce Flame", "WIS", "1d8", "fire", melee=False, desc="Hurls a handful of flame.")
A("thorn_whip", "Thorn Whip", "WIS", "1d6", "piercing", melee=False, desc="A lash of thorns.")
S("sacred_flame", "Sacred Flame", "WIS", "DEX", "1d8", "radiant", desc="Radiant fire descends. DEX save negates.")
S("death_knell", "Death Knell", "WIS", "WIS", "1d8", "necrotic", flags=("death_knell",),
  desc="A tolling bell. Deals 1d12 instead if the target is already wounded.")
S("vicious_mockery", "Vicious Mockery", "CHA", "WIS", "1d4", "psychic", cond="distracted", dur=1,
  desc="An insult laced with magic; on a failed save the target has disadvantage on its next attack.")
S("poison_spray", "Poison Spray", "CON", "CON", "1d12", "poison", desc="A puff of noxious gas.")
S("thunderclap", "Screech", "CON", "CON", "1d6", "thunder", desc="An ear-splitting shriek.")
S("acid_splash", "Acid Splash", "INT", "DEX", "1d6", "acid", desc="A bubble of acid.")
S("rime_bite", "Rime Bite", "WIS", "CON", "1d6", "cold", cond="distracted", dur=1,
  desc="Frost forms on the target; on a failed save it has disadvantage on its next attack.")
S("psychic_needle", "Psychic Needle", "INT", "INT", "1d6", "psychic", cond="baned", dur=1,
  desc="A spike of thought; failed save also gives -1d4 to its next rolls.")
S("spore_puff", "Spore Puff", "CON", "CON", "1d4", "poison", cond="poisoned", dur=2,
  desc="A cloud of spores. Failed save: poisoned.")
S("wing_buffet", "Wing Buffet", "STR", "DEX", "1d6", "bludgeoning", cond="prone", dur=1,
  desc="A gust of wings. Failed save: knocked prone.")
# ---------------------------------------------------------------- limited strikes
A("venom_fang", "Venom Fang", "DEX", "1d6", "piercing", uses=4, extra=("1d6", "poison"),
  save="CON", cond="poisoned", melee_dex=True, desc="Extra poison damage; CON save or poisoned.")
A("rend", "Rend", "STR", "1d10", "slashing", hits=2, uses=4, desc="Two savage tearing attacks.")
A("pounce", "Pounce", "STR", "1d8", "slashing", uses=4, save="STR", cond="prone", dur=1,
  desc="Leaps on the foe; STR save or knocked prone.")
A("constrict", "Constrict", "STR", "1d8", "bludgeoning", cond="restrained", dur=2,
  desc="Wraps around the foe, restraining it.")
A("engulf", "Engulf", "STR", "2d6", "acid", uses=3, cond="restrained", dur=2,
  desc="Swallows the foe into its body: acid and restrained.")
A("acid_spit", "Acid Spit", "DEX", "2d6", "acid", uses=4, melee=False, desc="A stream of caustic spit.")
A("stunning_strike", "Stunning Strike", "STR", "1d8", "bludgeoning", uses=3, save="CON", cond="stunned", dur=1,
  desc="A crushing blow; CON save or stunned for a turn.")
A("vampiric_bite", "Vampiric Bite", "STR", "1d6", "piercing", uses=4, extra=("1d6", "necrotic"), flags=("drain",),
  desc="Drinks blood: heals half the damage dealt.")
A("vampiric_touch", "Vampiric Touch", "WIS", "2d6", "necrotic", uses=3, flags=("drain",),
  desc="Steals life: heals half the damage dealt.")
A("flame_fang", "Searing Fang", "STR", "1d6", "piercing", uses=4, extra=("1d6", "fire"), cond="burning", chance=0.5,
  desc="A burning bite; 50% to set the target burning.")
A("guiding_bolt", "Guiding Bolt", "WIS", "2d8", "radiant", uses=3, cond="marked", dur=2, melee=False,
  desc="A flash of light; the next attack against the target has advantage.")
A("inflict_wounds", "Inflict Wounds", "WIS", "3d10", "necrotic", uses=2, desc="A touch that rots flesh.")
A("radiant_smite", "Radiant Smite", "STR", "1d8", "slashing", uses=3, extra=("2d8", "radiant"), flags=("undead_bane",),
  desc="A holy strike. +1d8 radiant vs Undead and Fiends.")
A("grave_smite", "Grave Smite", "STR", "1d8", "slashing", uses=3, extra=("2d6", "necrotic"), cond="frightened", chance=0.3,
  desc="A deathly strike. 30% to frighten.")
A("paralyzing_claw", "Paralyzing Claw", "DEX", "1d6", "slashing", uses=3, save="CON", cond="paralyzed", dur=1, melee_dex=True,
  desc="A ghoulish claw; CON save or paralyzed for a turn.")
A("umbral_strike", "Umbral Strike", "DEX", "2d8", "psychic", uses=3, melee_dex=True,
  desc="A blade of solid shadow.")
A("enervate", "Enervate", "DEX", "1d6", "necrotic", uses=4, cond="weakened", dur=3, melee_dex=True,
  desc="Drains strength: target's STR attacks deal less damage.")
A("scorching_ray", "Scorching Ray", "INT", "1d6", "fire", hits=3, uses=3, melee=False,
  desc="Three rays of fire, each rolled separately.")
A("blade_flurry", "Blade Flurry", "DEX", "1d6", "slashing", hits=3, uses=3, melee_dex=True,
  desc="Three rapid scything strikes.")
A("twin_slam", "Twin Slam", "STR", "1d6", "bludgeoning", hits=2, uses=5, desc="Two heavy blows.")
A("thorn_volley", "Thorn Volley", "DEX", "1d4", "piercing", hits=3, uses=4, melee=False,
  desc="Fires three thorns.")
A("phase_strike", "Phase Strike", "DEX", "2d8", "force", uses=3, flags=("autohit_if_blur",), melee_dex=True,
  desc="Blinks behind the foe and strikes.")
A("barbed_sting", "Barbed Sting", "DEX", "1d8", "piercing", uses=4, extra=("2d6", "poison"), save="CON", cond="poisoned", melee_dex=True,
  desc="A venomous tail barb; CON save or poisoned.")
A("leech", "Leech", "INT", "1d8", "psychic", flags=("drain",), melee=False,
  desc="Sips thoughts: heals half the damage dealt.")
A("tail_sweep", "Tail Sweep", "STR", "1d10", "bludgeoning", uses=4, save="DEX", cond="prone", dur=1,
  desc="A sweeping tail; DEX save or knocked prone.")
A("storm_lash", "Storm Lash", "DEX", "2d8", "lightning", uses=4, cond="stunned", dur=1, chance=0.2, melee=False,
  desc="A whip of lightning. 20% to stun.")
A("chromatic_orb", "Chromatic Orb", "INT", "3d8", "fire", uses=2, flags=("chromatic",), melee=False,
  desc="An orb of energy that takes whatever damage type the target is weakest to.")
_add(Tech("magic_missile", "Magic Missile", "auto", "INT", "1d4+1", "force", uses=3, hits=3, melee=False,
          desc="Three darts of force that never miss."))
# ---------------------------------------------------------------- limited area / save techniques
S("burning_hands", "Burning Hands", "INT", "DEX", "2d6", "fire", uses=3, half=True, desc="A fan of flame.")
S("fireball", "Fireball", "INT", "DEX", "3d8", "fire", uses=1, half=True, desc="A roaring explosion.")
S("lightning_bolt", "Lightning Bolt", "INT", "DEX", "3d8", "lightning", uses=1, half=True, desc="A searing bolt.")
S("thunderwave", "Thunderwave", "INT", "CON", "2d8", "thunder", uses=3, half=True, cond="prone", dur=1,
  desc="A wave of force; failed save also knocks prone.")
S("shatter", "Shatter", "INT", "CON", "3d8", "thunder", uses=2, half=True, flags=("construct_disadv",),
  desc="A painful ringing. Constructs and Elementals save with disadvantage.")
S("moonbeam", "Moonbeam", "WIS", "CON", "2d10", "radiant", uses=2, half=True, desc="A column of pale light.")
S("sunburst", "Sunburst", "WIS", "CON", "3d8", "radiant", uses=1, half=True, cond="blinded", dur=2,
  desc="Blinding sunlight; failed save also blinds.")
S("earth_tremor", "Earth Tremor", "STR", "DEX", "2d8", "bludgeoning", uses=3, half=True, cond="prone", dur=1,
  desc="The ground heaves; failed save also knocks prone.")
S("boulder_crash", "Boulder Crash", "STR", "DEX", "3d8", "bludgeoning", uses=2, half=True, cond="prone", dur=1,
  desc="Brings the ceiling down.")
S("keening_wail", "Keening Wail", "CHA", "CON", "3d6", "psychic", uses=1, half=True, cond="frightened", dur=2,
  desc="A soul-rending scream; failed save also frightens.")
S("mind_blast", "Mind Blast", "INT", "INT", "2d8", "psychic", recharge=5, half=True, cond="stunned", dur=1,
  desc="A psychic shockwave; failed save also stuns. Recharge 5-6.")
S("nightmare", "Nightmare", "WIS", "WIS", "3d10", "psychic", uses=1, half=True, cond="frightened", dur=2,
  desc="Conjures its victim's worst fear.")
S("finger_of_death", "Finger of Death", "INT", "CON", "4d8", "necrotic", uses=1, half=True,
  desc="Negative energy tears through the body.")
S("disintegrate", "Disintegrate", "INT", "DEX", "4d10", "force", uses=1, desc="A thin green ray. All or nothing.")
S("verdant_cataclysm", "Verdant Cataclysm", "WIS", "STR", "4d8", "piercing", uses=1, half=True, cond="restrained", dur=2,
  desc="The world becomes thorns.")
S("volatile_burst", "Volatile Burst", "CON", "DEX", "4d10", "fire", uses=1, half=True, flags=("explode",),
  desc="Explodes violently. The user faints afterward.")
S("soot_cloud", "Soot Cloud", "CON", "CON", "", "", uses=3, cond="blinded", dur=2, desc="Choking soot blinds the foe.")
# breath weapons (recharge 5-6)
S("fire_breath", "Fire Breath", "CON", "DEX", "3d6", "fire", recharge=5, half=True, desc="Exhales fire. Recharge 5-6.")
S("frost_breath", "Frost Breath", "CON", "CON", "3d6", "cold", recharge=5, half=True, cond="slowed", dur=2,
  desc="Exhales a freezing blast; failed save also slows. Recharge 5-6.")
S("lightning_breath", "Lightning Breath", "CON", "DEX", "3d6", "lightning", recharge=5, half=True,
  desc="Exhales lightning. Recharge 5-6.")
S("poison_breath", "Poison Breath", "CON", "CON", "3d6", "poison", recharge=5, half=True, cond="poisoned", dur=2,
  desc="Exhales toxic gas. Recharge 5-6.")
S("necrotic_breath", "Necrotic Breath", "CON", "DEX", "3d6", "necrotic", recharge=5, half=True, cond="withered", dur=1,
  desc="Exhales shadow; failed save also prevents healing. Recharge 5-6.")
S("sun_breath", "Sunfire Breath", "CON", "DEX", "4d6", "radiant", recharge=5, half=True, cond="blinded", dur=1,
  desc="Exhales sunlight. Recharge 5-6.")
S("euphoria_breath", "Euphoria Breath", "CHA", "WIS", "", "", recharge=5, cond="dazed", dur=2,
  desc="A puff of giddy gas; failed save leaves the target dazed. Recharge 5-6.")
# ---------------------------------------------------------------- control
S("entangle", "Entangle", "WIS", "STR", "", "", uses=3, cond="restrained", dur=2, desc="Grasping roots restrain the foe.")
S("web", "Web", "DEX", "DEX", "", "", uses=3, cond="restrained", dur=2, desc="Sticky webbing restrains the foe.")
S("faerie_fire", "Faerie Fire", "CHA", "DEX", "", "", uses=3, cond="outlined", dur=3,
  desc="Outlines the foe in light: attacks against it have advantage.")
S("blindness", "Blinding Dust", "WIS", "CON", "", "", uses=2, cond="blinded", dur=2, desc="Blinds the foe.")
S("cause_fear", "Cause Fear", "CHA", "WIS", "", "", uses=3, cond="frightened", dur=2, desc="Fills the foe with dread.")
S("howl", "Dread Howl", "CHA", "WIS", "", "", uses=3, cond="frightened", dur=2, desc="A bone-chilling howl.")
S("charm", "Charm", "CHA", "WIS", "", "", uses=2, cond="charmed", dur=3, desc="Beguiles the foe.")
S("hold", "Hold", "INT", "WIS", "", "", uses=1, cond="paralyzed", dur=2, desc="Paralyzes the foe. It repeats the save each turn.")
S("lullaby", "Lullaby", "CHA", "WIS", "", "", uses=2, cond="asleep", dur=2, desc="A soft song. Failed save: asleep.")
S("hypnotic_pattern", "Hypnotic Pattern", "CHA", "WIS", "", "", uses=1, cond="dazed", dur=3,
  desc="Swirling colors. Failed save: dazed until damaged.")
S("stinking_cloud", "Stinking Cloud", "CON", "CON", "", "", uses=2, cond="stunned", dur=1, flags=("and_poison",),
  desc="Nauseating gas: failed save poisons and stuns for a turn.")
S("petrify_gaze", "Petrifying Gaze", "CON", "CON", "", "", uses=3, cond="restrained", dur=2, flags=("petrify",),
  desc="Failed save: restrained. If already restrained, petrified.")
S("bane", "Bane", "CHA", "CHA", "", "", uses=2, cond="baned", dur=3, desc="-1d4 to the foe's attacks and saves.")
S("goad", "Goad", "CHA", "WIS", "", "", uses=3, cond="goaded", dur=3, desc="Taunts the foe: it can only use damaging techniques.")
S("frightful_presence", "Frightful Presence", "CHA", "WIS", "", "", uses=1, cond="frightened", dur=3,
  desc="An overwhelming, terrifying aura.")
S("maddening_gibber", "Maddening Gibber", "CHA", "WIS", "1d6", "psychic", uses=3, cond="confused", dur=2,
  desc="A babble of a hundred mouths; failed save confuses.")
CURSE("hunters_mark", "Hunter's Mark", "hunted", 5, uses=2, prio=1, desc="Marks the foe: your hits deal +1d6 per tier.")
# ---------------------------------------------------------------- self buffs & healing
BUFF("dodge", "Dodge", "dodging", 1, prio=2, desc="Attacks against it have disadvantage until its next turn.")
BUFF("shield", "Shield", "shielded", 1, uses=3, prio=2, desc="+5 AC until its next turn. Acts first.")
BUFF("harden", "Harden", "warded", 4, uses=3, desc="+2 AC for 4 turns.")
BUFF("shield_of_faith", "Shield of Faith", "warded", 5, uses=2, desc="+2 AC for 5 turns.")
BUFF("bless", "Bless", "blessed", 3, uses=2, desc="+1d4 to attack rolls and saves for 3 turns.")
BUFF("blur", "Blur", "blurred", 3, uses=1, desc="Attacks against it have disadvantage for 3 turns.")
BUFF("haste", "Haste", "hasted", 3, uses=1, desc="+2 AC, acts first, advantage on DEX saves for 3 turns.")
BUFF("enlarge", "Enlarge", "enlarged", 4, uses=2, desc="STR attacks deal +1d4 per tier for 4 turns.")
BUFF("rage", "Rage", "raging", 4, uses=1, desc="Resist bludgeoning/piercing/slashing, +2/tier STR damage for 4 turns.")
BUFF("barkskin", "Barkskin", "barkskin", 99, uses=1, desc="AC can't fall below 16 for the rest of the battle.")
BUFF("inspiring_tune", "Inspiring Tune", "blessed", 3, uses=2, desc="A rousing melody: +1d4 to attacks and saves.")
BUFF("elemental_ward", "Elemental Ward", "elemward", 4, uses=2, prio=1,
     desc="Resists the damage type it was last hit by, for 4 turns.")
HEAL("cure_wounds", "Cure Wounds", "WIS", "1d8+2", uses=3, desc="Heals itself.")
HEAL("unholy_mend", "Unholy Mend", "CHA", "2d6", uses=2, desc="Knits dead flesh back together.")
_add(Tech("false_life", "False Life", "temphp", "CON", "1d4+4", uses=2, melee=False,
          desc="Gains temporary hit points."))
_add(Tech("second_wind", "Second Wind", "special", "CON", "1d10", uses=1, flags=("second_wind",), melee=False,
          desc="Heals 1d10 + its level."))
_add(Tech("hibernate", "Hibernate", "special", "CON", uses=1, flags=("hibernate",), melee=False,
          desc="Falls asleep for 2 turns and heals half its maximum HP."))
# ---------------------------------------------------------------- oddities
SPECIAL("sleep", "Sleep", "INT", dice="5d8", uses=2, flags=("sleep_pool",),
        desc="Rolls 5d8 per tier; if the foe's current HP is at or below the total, it falls asleep. No save.")
SPECIAL("power_word_stun", "Power Word: Stun", "INT", uses=1, flags=("pwstun",),
        desc="If the foe is below 40% HP, it is stunned for 2 turns. No save.")
SPECIAL("mimic", "Mimicry", "CHA", uses=3, flags=("mimic",),
        desc="Copies the last technique the foe used.")
SPECIAL("eye_ray", "Eye Ray", "INT", dice="2d8", uses=0, flags=("eye_ray",),
        desc="Fires one random ray: fire, cold, sleep, fear, paralysis, or a psychic jolt.")
SPECIAL("prismatic_spray", "Prismatic Spray", "INT", dice="4d8", uses=1, flags=("prismatic",),
        desc="A spray of seven colors: random damage type, maybe a condition.")
# ---------------------------------------------------------------- second wave
A("crystal_lance", "Crystal Lance", "DEX", "2d10", "force", uses=3, melee=False,
  desc="A spear of humming crystal.")
A("hellfire_chains", "Hellfire Chains", "STR", "2d6", "fire", uses=3, save="STR", cond="restrained", dur=2,
  desc="Burning chains lash out; STR save or restrained.")
A("devour", "Devour", "STR", "2d10", "piercing", uses=2, flags=("devour",),
  desc="A huge gulping bite. If it fells the foe, the user heals half its max HP.")
A("dream_eat", "Dream Eater", "INT", "1d6", "psychic", flags=("dream_eat", "drain"), melee=False,
  desc="Feeds on the mind: 4d8 instead against a sleeping or dazed foe. Heals half the damage dealt.")
S("pollen_burst", "Bewildering Pollen", "WIS", "CON", "1d6", "poison", uses=3, cond="confused", dur=2,
  desc="A golden cloud; failed save confuses.")
S("rot_spores", "Rot Spores", "CON", "CON", "2d6", "necrotic", uses=3, half=True, cond="withered", dur=2,
  desc="Spores of decay; failed save also stops healing.")
S("starfall", "Starfall", "WIS", "DEX", "4d10", "radiant", uses=1, half=True, desc="Pulls a star down on the foe.")
S("mandrake_shriek", "Mandrake Shriek", "CHA", "CON", "3d6", "thunder", uses=1, half=True, cond="stunned", dur=1,
  desc="A scream that stops hearts; failed save also stuns.")
S("turn_undead", "Turn the Unholy", "WIS", "WIS", "2d8", "radiant", uses=2, half=True, cond="stunned", dur=1,
  flags=("unholy_only",), desc="Holy light. Undead and Fiends that fail the save are also stunned.")
S("avarice_breath", "Avarice Breath", "CON", "DEX", "3d6", "force", recharge=5, half=True, flags=("avarice",),
  desc="A blast of molten coin. +1d6 per tier for each point of Dragon's Hoard. Recharge 5-6.")
CURSE("voodoo_link", "Voodoo Link", "linked", 4, uses=2, stat="CHA",
      desc="Pins the foe's fate to its own: for 4 turns, damage the user takes is also dealt to the foe.")
SPECIAL("lay_on_hands", "Lay on Hands", "WIS", uses=1, flags=("lay_hands",),
        desc="Heals 4 HP per level and ends all harmful conditions.")
SPECIAL("purify", "Purify", "WIS", uses=2, prio=1, flags=("purify",),
        desc="Ends all its harmful conditions and heals 1d4 per tier. Acts early.")
SPECIAL("dispel", "Dispel Magic", "INT", uses=2, flags=("dispel",),
        desc="Strips every beneficial effect and all temporary HP from the foe.")
SPECIAL("mitosis", "Mitosis", "CON", uses=2, flags=("mitosis",),
        desc="Buds off a spare body: gains temporary HP equal to half its current HP.")
SPECIAL("siphon_magic", "Siphon Magic", "INT", uses=3, flags=("siphon",),
        desc="Drains a use from one of the foe's limited techniques and restores one of its own.")
SPECIAL("soul_swap", "Soul Swap", "CHA", uses=1, flags=("soul_swap",),
        desc="CHA save, or the user and the foe trade their HP percentages.")
SPECIAL("temporal_shift", "Temporal Shift", "INT", uses=1, prio=2, flags=("timeshift",),
        desc="Steps sideways in time: Hasted and Blurred for 3 turns. Acts first.")
TECHS["chromatic_orb"].kind = "attack"

# A move used when nothing else can be
_add(Tech("struggle", "Struggle", "attack", "STR", "1d4", "bludgeoning", desc="Flails desperately."))


def get(tid):
    return TECHS[tid]
