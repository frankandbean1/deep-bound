"""Conditions (5e-style) and battle buffs."""

# incap: the creature loses its turn.  wake: ends when the creature takes damage.
CONDITIONS = {
    # --- harmful conditions ---
    "poisoned":   dict(label="Poisoned", color="green", bad=True,
                       desc="Disadvantage on attack rolls; takes 1d4 poison per tier each turn."),
    "burning":    dict(label="Burning", color="red", bad=True,
                       desc="Takes 1d6 fire per tier at the start of each turn."),
    "frightened": dict(label="Frightened", color="magenta", bad=True,
                       desc="Disadvantage on attack rolls."),
    "paralyzed":  dict(label="Paralyzed", color="yellow", bad=True, incap=True,
                       desc="Can't act. Fails STR/DEX saves. Attacks against it have advantage; melee hits are critical."),
    "stunned":    dict(label="Stunned", color="yellow", bad=True, incap=True,
                       desc="Can't act. Fails STR/DEX saves. Attacks against it have advantage."),
    "asleep":     dict(label="Asleep", color="blue", bad=True, incap=True, wake=True,
                       desc="Unconscious: can't act, melee hits are critical. Wakes when damaged."),
    "dazed":      dict(label="Dazed", color="magenta", bad=True, incap=True, wake=True,
                       desc="Entranced: can't act. Ends when damaged."),
    "petrified":  dict(label="Petrified", color="gray", bad=True, incap=True,
                       desc="Turned to stone: can't act, resists all damage, fails STR/DEX saves."),
    "restrained": dict(label="Restrained", color="cyan", bad=True,
                       desc="Disadvantage on attacks and DEX saves. Attacks against it have advantage."),
    "prone":      dict(label="Prone", color="white", bad=True,
                       desc="Disadvantage on attacks. Melee attacks against it have advantage."),
    "blinded":    dict(label="Blinded", color="gray", bad=True,
                       desc="Disadvantage on attacks. Attacks against it have advantage."),
    "charmed":    dict(label="Charmed", color="magenta", bad=True,
                       desc="Half the time it can't bring itself to attack."),
    "confused":   dict(label="Confused", color="magenta", bad=True,
                       desc="Half the time it loses its turn babbling."),
    "outlined":   dict(label="Outlined", color="yellow", bad=True,
                       desc="Glowing faerie light: attacks against it have advantage."),
    "marked":     dict(label="Marked", color="yellow", bad=True,
                       desc="The next attack against it has advantage."),
    "hunted":     dict(label="Hunted", color="red", bad=True,
                       desc="The hunter's hits deal an extra 1d6 per tier."),
    "slowed":     dict(label="Slowed", color="cyan", bad=True,
                       desc="-2 AC and always acts last."),
    "distracted": dict(label="Distracted", color="white", bad=True,
                       desc="Disadvantage on its next attack roll."),
    "withered":   dict(label="Withered", color="gray", bad=True,
                       desc="Can't regain hit points."),
    "baned":      dict(label="Baned", color="gray", bad=True,
                       desc="-1d4 to attack rolls and saving throws."),
    "goaded":     dict(label="Goaded", color="red", bad=True,
                       desc="Can only use damaging techniques."),
    "weakened":   dict(label="Weakened", color="gray", bad=True,
                       desc="Deals 1d4 less damage per tier with STR attacks."),
    "linked":     dict(label="Voodoo-Linked", color="magenta", bad=True,
                       desc="Whatever damage the curse's maker takes, it takes too."),
    # --- beneficial effects ---
    "blessed":    dict(label="Blessed", color="yellow", bad=False,
                       desc="+1d4 to attack rolls and saving throws."),
    "shielded":   dict(label="Shielded", color="cyan", bad=False,
                       desc="+5 AC until its next turn."),
    "warded":     dict(label="Warded", color="cyan", bad=False,
                       desc="+2 AC."),
    "dodging":    dict(label="Dodging", color="white", bad=False,
                       desc="Attacks against it have disadvantage until its next turn."),
    "blurred":    dict(label="Blurred", color="blue", bad=False,
                       desc="Attacks against it have disadvantage."),
    "hasted":     dict(label="Hasted", color="yellow", bad=False,
                       desc="+2 AC, advantage on DEX saves, always acts first."),
    "enlarged":   dict(label="Enlarged", color="green", bad=False,
                       desc="STR attacks deal +1d4 per tier damage."),
    "raging":     dict(label="Raging", color="red", bad=False,
                       desc="Resists bludgeoning/piercing/slashing; STR attacks +2 damage per tier."),
    "barkskin":   dict(label="Barkskin", color="green", bad=False,
                       desc="AC can't be lower than 16."),
    "reckless":   dict(label="Reckless", color="red", bad=False,
                       desc="Attacks against it have advantage until its next turn."),
    "elemward":   dict(label="Elemental Ward", color="cyan", bad=False,
                       desc="Resists one damage type."),
    "helped":     dict(label="Helped", color="green", bad=False,
                       desc="Its partner opened the way: advantage on its next attack, or +2 DC on its next save technique."),
    "guarding":   dict(label="Guarding", color="cyan", bad=False,
                       desc="+2 AC, and takes the single-target attacks aimed at its partner, until its next turn."),
}

INCAP_ORDER = tuple(k for k, v in CONDITIONS.items() if v.get("incap"))   # fixed order, for messages
INCAP = set(INCAP_ORDER)
WAKE_ON_DAMAGE = {k for k, v in CONDITIONS.items() if v.get("wake")}
FAILS_STR_DEX = {"paralyzed", "stunned", "petrified", "asleep"}
ADV_AGAINST = {"paralyzed", "stunned", "asleep", "dazed", "petrified", "restrained",
               "blinded", "outlined", "marked"}
MELEE_CRIT_AGAINST = {"paralyzed", "asleep", "dazed"}
DISADV_ON_ATTACK = {"poisoned", "frightened", "restrained", "prone", "blinded", "distracted"}

# conditions removed at the start of the creature's own next turn
START_OF_TURN_EXPIRE = {"shielded", "dodging", "reckless", "guarding"}

# Binding bonus granted by a condition on the target (best one counts)
BIND_COND_BONUS = {
    "asleep": 5, "paralyzed": 5, "stunned": 5, "petrified": 5, "dazed": 5,
    "restrained": 3, "charmed": 3, "confused": 2,
    "frightened": 2, "poisoned": 2, "prone": 2, "blinded": 2, "burning": 1,
}


def cond_label(name):
    return CONDITIONS.get(name, {}).get("label", name.title())


def cond_color(name):
    return CONDITIONS.get(name, {}).get("color", "white")
