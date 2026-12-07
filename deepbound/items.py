"""Items: consumables, binding vessels, catalysts and curios."""

# kind: heal | revive | cure | restore | vessel | bait | battle | field | catalyst | key | growth
# use: 'battle', 'field', 'both' or None (passive / sold only)
ITEMS = {}


def item(id, name, kind, price, desc, use="both", **kw):
    d = dict(id=id, name=name, kind=kind, price=price, desc=desc, use=use)
    d.update(kw)
    ITEMS[id] = d


# --- healing
item("healing_draught", "Healing Draught", "heal", 25, "Restores 20 HP.", amount=20)
item("greater_draught", "Greater Draught", "heal", 70, "Restores 50 HP.", amount=50)
item("superior_draught", "Superior Draught", "heal", 160, "Restores 120 HP.", amount=120)
item("supreme_draught", "Supreme Draught", "heal", 350, "Restores all HP.", amount=9999)
item("revival_feather", "Revival Feather", "revive", 150, "Revives a fainted monster at half HP.", pct=50)
item("phoenix_ash", "Phoenix Ash", "revive", 450, "Revives a fainted monster at full HP.", pct=100)
item("antitoxin", "Antitoxin", "cure", 15, "Cures Poisoned and Burning.", use="battle",
     cures=["poisoned", "burning"])
item("smelling_salts", "Smelling Salts", "cure", 30, "Ends Asleep, Paralyzed, Stunned, Dazed, Charmed and Confused.",
     use="battle", cures=["asleep", "paralyzed", "stunned", "dazed", "charmed", "confused"])
item("panacea", "Panacea", "cure", 80, "Ends every harmful condition.", use="battle", cures=["*"])
item("focus_elixir", "Focus Elixir", "restore", 110, "Restores all technique uses and recharges of one monster.")
item("trail_rations", "Trail Rations", "heal", 12, "Out of battle only: the whole party restores 10 HP.",
     use="field", amount=10, party=True)
# --- binding vessels: bonus to binding DC
item("clay_vessel", "Clay Vessel", "vessel", 20, "A simple binding vessel. +0 to binding DC.", use="battle", bonus=0)
item("silver_vessel", "Silver Vessel", "vessel", 60, "Silver-chased binding vessel. +3 to binding DC.", use="battle", bonus=3)
item("runed_vessel", "Runed Vessel", "vessel", 150, "Etched with binding runes. +5 to binding DC.", use="battle", bonus=5,
     unlock=5)
item("astral_vessel", "Astral Vessel", "vessel", 400, "Holds a fragment of the night sky. +8 to binding DC.",
     use="battle", bonus=8, unlock=15)
item("dusk_vessel", "Dusk Vessel", "vessel", 120, "+6 vs Undead and Fiends, otherwise +1.", use="battle", bonus=1,
     vs={"Undead": 6, "Fiend": 6}, unlock=5)
item("verdant_vessel", "Verdant Vessel", "vessel", 120, "+6 vs Beasts, Plants and Fey, otherwise +1.", use="battle",
     bonus=1, vs={"Beast": 6, "Plant": 6, "Fey": 6})
item("gearlock_vessel", "Gearlock Vessel", "vessel", 120, "+6 vs Constructs, Elementals and Oozes, otherwise +1.",
     use="battle", bonus=1, vs={"Construct": 6, "Elemental": 6, "Ooze": 6}, unlock=10)
item("wyrm_vessel", "Wyrm Vessel", "vessel", 200, "+6 vs Dragons, Aberrations, Celestials and Monstrosities, otherwise +1.",
     use="battle", bonus=1, vs={"Dragon": 6, "Aberration": 6, "Celestial": 6, "Monstrosity": 6}, unlock=10)
item("lullaby_vessel", "Lullaby Vessel", "vessel", 110, "+7 if the target is Asleep, Paralyzed, Stunned, Petrified or Dazed.",
     use="battle", bonus=0, helpless=7)
item("quick_vessel", "Quick Vessel", "vessel", 100, "+7 if thrown in the first round of battle, otherwise +0.",
     use="battle", bonus=0, quick=7)
item("heart_vessel", "Heart Vessel", "vessel", 160, "+2. The bound monster is fully healed and gains 50% more XP for life.",
     use="battle", bonus=2, heart=True)
item("cracked_vessel", "Cracked Vessel", "vessel", 5, "A chipped old vessel. -2 to binding DC.", use="battle", bonus=-2)
item("sovereign_seal", "Sovereign Seal", "vessel", 0, "A seal of the old binder-kings. +25 to binding DC.",
     use="battle", bonus=25)
# --- battle tools
item("honey_bait", "Honeyed Bait", "bait", 15, "Thrown to a wild monster: +2 binding DC this battle (max +6).",
     use="battle")
item("binding_net", "Binding Net", "battle", 35, "Thrown: DEX save (DC 13 + floor/4) or Restrained for 2 turns.",
     use="battle", cond="restrained", save="DEX", dur=2)
item("sleep_dust", "Sleep Dust", "battle", 70, "Thrown: CON save (DC 13 + floor/4) or Asleep for 2 turns.",
     use="battle", cond="asleep", save="CON", dur=2)
item("smoke_bomb", "Smoke Bomb", "battle", 40, "Escape any wild battle. (Not bosses or rival binders.)", use="battle")
item("alchemist_fire", "Alchemist's Fire", "battle", 45, "Thrown: 3d6 fire and sets the target Burning.",
     use="battle", dmg="3d6", dtype="fire", cond="burning", dur=3)
# --- field items
item("recall_scroll", "Recall Scroll", "field", 120, "Returns you safely to Lanternfall with everything you carry.",
     use="field")
item("torch", "Torch", "field", 10, "+2 light radius for the rest of this floor.", use="field")
item("lure_incense", "Lure Incense", "field", 90, "For 150 turns rare monsters appear 3x as often, and Gleaming ones 2x.",
     use="field")
item("ward_chalk", "Ward Chalk", "field", 50, "For 150 turns weaker monsters won't approach you.", use="field")
item("skeleton_key", "Skeleton Key", "key", 40, "Opens a locked chest.", use=None)
# --- growth
item("tincture_of_growth", "Tincture of Growth", "growth", 600, "A monster gains one level.", use="field")
item("tome_of_technique", "Tome of Technique", "tome", 300, "A monster may relearn any technique it could have learned.",
     use="field")
# --- ascension catalysts
item("sun_shard", "Sun Shard", "catalyst", 450, "A sliver of trapped daylight. Ascends a Glimmerwisp.", use="field")
item("moonstone", "Moonstone", "catalyst", 450, "Cool, pale and humming. Ascends a Chrysalith.", use="field")
item("heartwood_seed", "Heartwood Seed", "catalyst", 350, "Warm to the touch. Ascends a Fangvine.", use="field")
item("ember_core", "Ember Core", "catalyst", 450, "A coal that never cools. Ascends a Slagmander.", use="field")
item("storm_shard", "Storm Shard", "catalyst", 450, "Crackles in the hand. Ascends a Voltwisp.", use="field")
item("titan_core", "Titan Core", "catalyst", 600, "A heart of mountain-stone. Ascends a Boulderkin.", use="field")
item("dream_pearl", "Dream Pearl", "catalyst", 500, "A pearl with a sleeping face inside. Ascends a Dream Eater.", use="field")
item("eternal_flame", "Eternal Flame", "catalyst", 1200,
     "A flame in a glass bead that has never gone out. Ascends a Cinderfeather.", use="field")
# --- key items (not lost on wipe)
item("gleamcharm", "Gleamcharm", "keyitem", 0, "Doubles the chance of meeting Gleaming monsters. (Never lost.)", use=None)
item("binders_lens", "Binder's Lens", "keyitem", 0, "Shows a wild monster's binding odds before you throw. (Never lost.)",
     use=None)

# --- legendary sigils: one per wild Legendary. Used on its floors, it calls that Legendary to the floor.
SIGIL_STOCK = []    # (item id, deepest floor needed before Thessaly will sell it)


def _make_sigils():
    from . import species as SP
    for sid, s in SP.SPECIES.items():
        if s["rarity"] != "Legendary" or not s["floors"]:
            continue
        lo = s["floors"][0]
        short = s["name"].split(",")[0]
        iid = "sigil_" + sid
        item(iid, "Sigil of %s" % short, "sigil", 900 + 60 * lo,
             "Carved with %s's true name. Used on floor %d or deeper, it calls %s to that floor and marks "
             "where it waits. Called legendaries arrive drained: one less Legendary Resistance." % (short, lo, short),
             use="field", summons=sid, min_floor=lo)
        SIGIL_STOCK.append((iid, lo))


_make_sigils()

SHOP_STOCK = [
    ("healing_draught", 0), ("greater_draught", 5), ("superior_draught", 10), ("supreme_draught", 20),
    ("revival_feather", 0), ("phoenix_ash", 15), ("antitoxin", 0), ("smelling_salts", 0), ("panacea", 10),
    ("focus_elixir", 5), ("trail_rations", 0), ("honey_bait", 0), ("binding_net", 0), ("sleep_dust", 5),
    ("smoke_bomb", 0), ("alchemist_fire", 5), ("recall_scroll", 0), ("torch", 0), ("lure_incense", 5),
    ("ward_chalk", 0), ("skeleton_key", 0),
]
VESSEL_STOCK = ["clay_vessel", "silver_vessel", "verdant_vessel", "quick_vessel", "lullaby_vessel", "heart_vessel",
                "runed_vessel", "dusk_vessel", "gearlock_vessel", "wyrm_vessel", "astral_vessel"]
CATALYST_STOCK = [("heartwood_seed", 5), ("sun_shard", 5), ("moonstone", 10), ("ember_core", 10), ("storm_shard", 15),
                  ("titan_core", 15), ("dream_pearl", 15), ("eternal_flame", 20),
                  ("tome_of_technique", 0), ("tincture_of_growth", 10)]


def get(iid):
    return ITEMS[iid]


def name(iid):
    return ITEMS[iid]["name"]
