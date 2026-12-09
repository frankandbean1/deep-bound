"""Individual monsters: stats, variance, growth, ascension."""
import dataclasses
import itertools
import zlib

from .core import (RNG, ABILS, mod, prof_for, tier_for, xp_to_next, MAX_LEVEL, RARITY_WILL, roll,
                   weighted_choice, chance)
from . import species as SP
from . import techniques as TQ
from .traits import TRAITS, FEATS, PEOPLES, PERSONALITIES, PERSONALITY_ORDER, SCHOOLS
from . import names as NM
from . import abilities as AB
from . import items as IT

ASI_LEVELS = (4, 8, 12, 16, 19)
_uid = itertools.count(int(RNG.random() * 1e6))


def new_uid():
    return "m%x%04x" % (next(_uid), RNG.randint(0, 0xFFFF))


# Bond with the binder: (points needed, name, what it adds). Perks are cumulative.
BOND_LEVELS = [
    (0, "Wary", "No perks yet. Fight beside it and take it deeper to build trust."),
    (15, "Familiar", "+1 to every saving throw and 10% more experience."),
    (40, "Trusting", "Once per battle, rallies at your voice when it starts a turn below a quarter of its HP: "
                     "regains 1d6 HP per tier."),
    (80, "Loyal", "Once per battle, refuses to fall: a blow that would knock it out leaves it at 1 HP."),
    (140, "Soulbound", "+1 AC and +1 to hit."),
]
BOND_MODS = {1: dict(saves=1), 4: dict(ac=1, hit=1)}   # added at that level and every level after

# Potential: how far a kind of creature can grow, 1-5 stars from its challenge rating. Species without a
# challenge rating (the original bestiary) have none and grow the old way. See docs/monster-overhaul.md.
POTENTIAL_NAMES = {1: "Humble", 2: "Promising", 3: "Heroic", 4: "Epic", 5: "Mythic"}
POT_PEAK = {1: 8, 2: 11, 3: 14, 4: 17, 5: MAX_LEVEL}     # grows at full speed up to this level, half after
POT_GROWTH = {1: 0.45, 2: 0.48, 3: 0.5, 4: 0.53, 5: 0.56}   # HP growth per level before the peak
POT_ASI = {1: 2, 2: 3, 3: 4, 4: 5, 5: 5}                 # ability score improvements over its life
POT_XP = {1: 0.8, 2: 0.9, 3: 1.0, 4: 1.15, 5: 1.3}       # experience needed per level
POT_WILL = {1: 0, 2: 1, 3: 3, 4: 6, 5: 10}               # added to its will against binding
def stars(p):
    """Potential as filled and empty stars."""
    return "\u2605" * p + "\u2606" * (5 - p)


POT_FEATS = {1: (6, 11, 16), 2: (11, 16), 3: (16,), 4: (), 5: ()}   # levels where it picks a feat

GRADE_PEAK = {"S": 3, "A": 2, "B": 1, "C": 0, "D": -1, "F": -1}

GRADES = [(12, "S"), (8, "A"), (4, "B"), (0, "C"), (-4, "D"), (-99, "F")]
GRADE_COLOR = {"S": "yellow", "A": "magenta", "B": "cyan", "C": "green", "D": "white", "F": "gray"}


class Monster:
    def __init__(self, sid, level=1):
        self.uid = new_uid()
        self.sid = sid
        self.nick = ""
        self.level = level
        self.xp = 0
        self.apt = {a: 0 for a in ABILS}
        self.asi = {a: 0 for a in ABILS}
        self.traits = []
        self.ability = SP.get(sid)["abilities"][0]
        self.techs = []
        self.uses = {}
        self.hp = 1
        self.gleaming = False
        self.heart = False
        self.elite = False
        self.boss_hp = 2.4      # HP multiplier while elite (floor guardians)
        self.pending_asi = 0
        self.pending_learn = []
        self.caught_floor = 0
        self.school = ""        # a caster's school of magic (traits.toml), which adds its spells
        self.hd_spent = 0       # Hit Dice spent on short rests since its last long rest (in town)
        self.death_succ = 0     # Nuzlocke rules: death saves while dying (at 0 HP)
        self.death_fail = 0
        self.stable = False     # at 0 HP but no longer dying
        self.dead = False
        self.faction = ""       # a war band member's faction (reputation.py)
        self.kills = 0
        self.gear = ""          # item id of the trinket it holds, or ""
        self.weapon = ""        # creatures with hands (see KITS in species.py): weapon or focus,
        self.offhand = ""       # shield,
        self.armor = ""         # and armour
        self.stray = False      # a wild stray, far above its usual depths (dungeon.roll_stray)
        self.notable = False    # a wild notable: carrying rare arms you can see (dungeon.make_notable)
        self.infusions = []     # Ione's grafts (see crafting.py)
        self.tech_xp = {}       # technique -> times a monster of yours has used it (it grows: crafting.py)
        self.inspired = False   # Heroic Inspiration: one reroll of a missed attack or failed save
        self.pact_strain = 0    # a bound fiend straining at its pact (see pacts.py)
        self.attuned = ""       # the one Very Rare or better piece it is attuned to (others work as plain arms)
        self.bond = 0           # bond points with the binder (see BOND_LEVELS)
        self.breakthrough = 0   # extra Potential stars earned by breaking through its peak
        self.feats = []         # feats it chose (see FEATS in traits.py)
        self.people = ""        # humanoids: what it was born as (see PEOPLES in traits.py)
        self.given = ""         # its own name, if its kind has names ("Gorolf", "Sir Monred")
        self.wage = 0           # hired swords (see hiring.py): gold a trip, morale 0-5, sworn for good
        self.morale = 0
        self.sworn = False
        self.warned = False     # morale hit 0 last trip: it leaves if it still is next time
        self.own_arms = []      # the arms it came with, which it takes if it leaves
        self.resentful = False  # bound by force: may slip away in town until its bond is Familiar
        self.escape_warned = False
        self.geas = False       # held by a Geas scroll: never escapes, bond grows slowly
        self.surname = ""       # the rest of its name, shown on its sheet
        self.pending_feat = 0

    # ------------------------------------------------------------------ identity
    @property
    def sp(self):
        return SP.get(self.sid)

    @property
    def name(self):
        return self.nick or self.given or self.sp["name"]

    @property
    def kind_name(self):
        """What it is: "drow Guard", "Fire Mage", or just the species name."""
        name = self.sp["name"]
        if self.school in SCHOOLS:
            name = "%s %s" % (SCHOOLS[self.school]["adj"], name)
        if self.people and not name.lower().startswith(PEOPLES[self.people]["adj"].lower()):
            return "%s %s" % (PEOPLES[self.people]["adj"], name)
        return name

    @property
    def learnset(self):
        """What it learns as it grows: its kind's techniques, and its school's spells."""
        out = list(self.sp["learnset"])
        if self.school in SCHOOLS:
            out = sorted(out + SCHOOLS[self.school]["spells"], key=lambda e: e[0])
        return out

    @property
    def full_name(self):
        """Its whole name with surname, or its kind if it has none."""
        if self.nick:
            return self.nick
        if self.given:
            return ("%s %s" % (self.given, self.surname)).strip()
        return self.sp["name"]

    def full_label(self):
        """Its label, plus what it is when its name doesn't say so: "Gorolf (orc Guard)"."""
        if self.nick or self.given or self.people:
            return "%s {gray}(%s){/}" % (self.label(), self.kind_name)
        return self.label()

    @property
    def rarity(self):
        return self.sp["rarity"]

    @property
    def ctype(self):
        return self.sp["ctype"]

    @property
    def glyph(self):
        return self.sp["glyph"]

    @property
    def color(self):
        return self.sp["gcolor"] if self.gleaming else self.sp["color"]

    @property
    def potential(self):
        """Stars of Potential (1-5), or None for a species from the original bestiary."""
        p = self.sp.get("potential")
        return None if p is None else min(5, p + self.breakthrough)

    @property
    def potential_name(self):
        p = self.potential
        return POTENTIAL_NAMES[p] if p else ""

    @property
    def peak(self):
        """The level after which it grows at half speed (MAX_LEVEL: never slows)."""
        p = self.potential
        if p is None or p >= 5:
            return MAX_LEVEL
        return max(1, min(MAX_LEVEL, POT_PEAK[p] + GRADE_PEAK[self.grade()]))

    def asi_levels(self):
        p = self.potential
        return ASI_LEVELS if p is None else ASI_LEVELS[:POT_ASI[p]]

    def feat_levels(self):
        """Levels where it picks a feat: weaker kinds get more. Fixed by its species, so a Breakthrough
        doesn't take any away."""
        p = self.sp.get("potential")
        return () if p is None else POT_FEATS[p]

    def feat_options(self):
        """Feats it could pick now."""
        own = {self.ability, PEOPLES[self.people].get("hook") if self.people else None}
        return [f for f, d in FEATS.items() if f not in self.feats and d.get("hook") not in own
                and not (f == "lucky" and self.trait_flag("lucky"))]

    def perks(self):
        """The modifier tables from its traits and feats."""
        out = [TRAITS[t] for t in self.traits] + [FEATS[f] for f in self.feats]
        out += [self.item(s) for s, i in self.worn() if s != "gear"]  # (magic arms; the trinket is gear_data)
        if self.infusions:
            from .crafting import INFUSIONS
            out += [INFUSIONS[x] for x in self.infusions if x in INFUSIONS]
        if self.people:
            out.append(PEOPLES[self.people])
        return out

    def xp_needed(self):
        """Experience to reach the next level."""
        p = self.potential
        need = xp_to_next(self.level)
        return need if p is None else max(1, int(need * POT_XP[p]))

    def breakthrough_ready(self):
        """True once it has reached its peak with a Loyal bond and can break through, once in its life."""
        p = self.potential
        return (p is not None and p < 5 and not self.breakthrough and self.level >= self.peak
                and self.bond_level >= self.LOYAL)

    def break_through(self):
        """Raise its Potential one star. Returns the ability score improvements it is now owed."""
        old = len([lv for lv in self.asi_levels() if lv <= self.level])
        frac = self.hp / max(1, self.max_hp)
        self.breakthrough += 1
        owed = len([lv for lv in self.asi_levels() if lv <= self.level]) - old
        self.pending_asi += owed
        self.hp = max(1, int(round(self.max_hp * frac))) if self.hp > 0 else 0
        return owed

    def label(self):
        """Markup name with gleam star."""
        star = "{yellow}*{/}" if self.gleaming else ""
        return "{%s}%s{/}%s" % (self.color, self.name, star)

    # ------------------------------------------------------------------ stats
    def score(self, a):
        s = self.sp["scores"][ABILS.index(a)] + self.apt[a] + self.asi[a]
        for t in self.perks():
            s += t.get("mods", {}).get(a, 0)
        s += self.gear_data.get("mods", {}).get(a, 0)
        if self.gleaming:
            s += 2
        return max(1, min(30, s))

    def mod(self, a):
        return mod(self.score(a))

    @property
    def prof(self):
        return prof_for(self.level)

    @property
    def tier(self):
        return tier_for(self.level)

    @property
    def bond_level(self):
        lv = 0
        for i, (need, _, _) in enumerate(BOND_LEVELS):
            if self.bond >= need:
                lv = i
        return lv

    LOYAL = 3

    @property
    def personality(self):
        """Fixed for life, and drawn from the monster's id, so it never costs a dice roll. Only the id's
        last four digits count: they come from the seeded dice (the rest is a per-session counter), so a
        seeded game always deals the same personalities."""
        try:
            n = int(self.uid[-4:], 16)
        except ValueError:
            n = zlib.crc32(self.uid.encode())
        return PERSONALITY_ORDER[n % len(PERSONALITY_ORDER)]

    @property
    def bond_tech(self):
        """Its personality's bond technique, once its bond is Loyal; otherwise None."""
        if self.bond_level < self.LOYAL:
            return None
        return PERSONALITIES[self.personality]["tech"]

    def battle_techs(self):
        """The techniques it can use in battle: its four, plus its bond technique."""
        bt = self.bond_tech
        if not bt or bt in self.techs:
            return list(self.techs)
        if bt not in self.uses:
            self.uses[bt] = self.max_uses(bt)
        return list(self.techs) + [bt]

    def tech_stat(self, t):
        if "best_stat" in t.flags:
            return max(ABILS, key=lambda a: (self.mod(a), -ABILS.index(a)))
        return t.stat

    def tmod(self, t):
        """The ability modifier that powers technique t for this monster."""
        return self.mod(self.tech_stat(t))

    @property
    def bond_name(self):
        return BOND_LEVELS[self.bond_level][1]

    def bond_mod(self, key):
        return sum(d.get(key, 0) for lv, d in BOND_MODS.items() if self.bond_level >= lv)

    # ------------------------------------------------------------------ arms
    def slots(self):
        """The gear slots its body allows: weapon, offhand, armor, gear (trinket)."""
        return SP.KITS[self.sp.get("kit", "trinket")]

    def can_wear(self, iid):
        slot = IT.slot_of(iid)
        return slot is not None and slot in self.slots()

    def worn(self):
        """(slot, item id) for everything it wears."""
        return [(s, getattr(self, s)) for s in ("weapon", "offhand", "armor", "gear") if getattr(self, s)]

    def item(self, slot):
        """What it wears in slot, as it works for it. A Very Rare or better piece needs attunement, and a
        creature attunes to one piece at a time: the others work as their plain arms (no bonus, no magic),
        and an unattuned trinket does nothing."""
        iid = getattr(self, slot)
        if not iid:
            return {}
        it = IT.get(iid)
        if iid == self.attuned or not IT.needs_attunement(iid):
            return it
        return IT.ITEMS[it["base"]] if it.get("base") in IT.ITEMS else {}

    def unattuned(self):
        """Worn pieces that need attunement but aren't attuned (working as plain arms)."""
        return [(s, i) for s, i in self.worn() if IT.needs_attunement(i) and i != self.attuned]

    def attune_best(self):
        """If it isn't attuned to anything it wears, attune to its best Very Rare or better piece."""
        worn = [i for _, i in self.worn()]
        if self.attuned in worn and IT.needs_attunement(self.attuned):
            return
        cands = [i for i in worn if IT.needs_attunement(i)]
        self.attuned = max(cands, key=lambda i: IT.ATTUNE_RANK[IT.get(i)["rarity"]]) if cands else ""

    @property
    def weapon_data(self):
        return self.item("weapon")

    @property
    def two_handed(self):
        return "two_handed" in self.weapon_data.get("props", ())

    @property
    def focus(self):
        """+N to its INT/WIS/CHA attacks and save DCs from a wand or holy symbol it holds."""
        w = self.weapon_data
        return w.get("focus", 0) + w.get("plus", 0) if w.get("focus") else 0

    def weapon_stat(self):
        props = self.weapon_data.get("props", ())
        if "ranged" in props:
            return "DEX"
        if "finesse" in props and self.mod("DEX") > self.mod("STR"):
            return "DEX"
        return "STR"

    def armed(self, t):
        """Technique t as this creature uses it: a weapon technique takes on its weapon's dice, damage type,
        magic and mastery. Anything else comes back unchanged."""
        w = self.weapon_data
        if "weapon" not in t.flags or not w.get("dice"):
            return t
        stat = self.weapon_stat()
        return dataclasses.replace(t, dice=w["dice"], dtype=w["dtype"], stat=stat, bonus=w.get("plus", 0),
                                   melee="ranged" not in w.get("props", ()), mastery=w["mastery"])

    @property
    def slowed_by_armor(self):
        return self.item("armor").get("str", 0) > self.score("STR")

    @property
    def gear_data(self):
        return self.item("gear")

    def trait_sum(self, key):
        """Total of a numeric modifier over its traits, gear and bond."""
        return (sum(t.get(key, 0) for t in self.perks()) + self.gear_data.get(key, 0)
                + self.bond_mod(key))

    def trait_flag(self, flag):
        """True if a trait or its gear grants this flag."""
        return (any(flag in t.get("flags", ()) for t in self.perks())
                or flag in self.gear_data.get("flags", ()))

    def riders(self):
        """Damage types its hits add 1d4 of (from traits and gear)."""
        out = [t["rider"] for t in self.perks() if t.get("rider")]
        if self.gear_data.get("rider"):
            out.append(self.gear_data["rider"])
        return out

    def has(self, ability):
        """Innate ability or equivalent trait flag."""
        return self.ability == ability or self.trait_flag(ability)

    @property
    def max_hp(self):
        lv, p = self.level, self.potential
        if p is None:
            growth = 0.5 * lv
        else:
            g, pk = POT_GROWTH[p], self.peak
            growth = g * min(lv, pk) + g / 2 * max(0, lv - pk)
        base = (self.sp["hd"] + self.mod("CON")) * (1 + growth)
        base += self.trait_sum("hp_per_level") * lv
        base *= 1 + self.trait_sum("hp_pct") / 100.0
        if self.elite:
            base *= self.boss_hp
        return max(self.level + 4, int(round(base)))

    @property
    def ac(self):
        if self.armor:
            a = self.item("armor")
            dex = {"light": self.mod("DEX"), "medium": min(2, self.mod("DEX")), "heavy": 0}[a["cat"]]
            ac = max(a["armor_ac"] + a.get("plus", 0) + dex, self.natural_ac())
        else:
            ac = self.natural_ac()
        if self.offhand and not self.two_handed:
            sh = self.item("offhand")
            ac += sh["shield"] + sh.get("plus", 0)
        ac += self.trait_sum("ac")
        ac += AB.of(self).ac
        if self.gleaming:
            ac += 1
        return ac

    def natural_ac(self):
        """AC without armour or shield: its species' AC, shifted by how its DEX differs from the norm."""
        base_dex = mod(self.sp["scores"][1])
        return self.sp["ac"] + max(-2, min(2, self.mod("DEX") - base_dex))

    @property
    def resists(self):
        r = set(self.sp["res"])
        for t in self.perks():
            r.update(t.get("resist", ()))
        r.update(self.gear_data.get("resist", ()))
        r.update(AB.of(self).resist)
        return r

    @property
    def vulns(self):
        v = set(self.sp["vul"])
        for t in self.perks():
            v.update(t.get("vuln", ()))
        v.update(self.gear_data.get("vuln", ()))
        return v

    @property
    def immunes(self):
        return set(self.sp["imm"])

    @property
    def cond_immunes(self):
        c = set(self.sp["cimm"])
        c.update(AB.of(self).cond_immune)
        c.update(self.gear_data.get("cond_immune", ()))
        return c

    def save_bonus(self, a):
        b = self.mod(a) + self.trait_sum("saves")
        if a in self.sp["saves"] or any(a in f.get("save_prof", ()) for f in self.perks()):
            b += self.prof
        return b

    @property
    def hit_bonus(self):
        return self.trait_sum("hit")

    @property
    def crit_min(self):
        c = 20 - self.trait_sum("crit")
        c -= AB.of(self).crit
        return c

    @property
    def init_bonus(self):
        b = self.mod("DEX") + self.trait_sum("init")
        b += AB.of(self).init
        if self.armor and self.slowed_by_armor:
            b -= 2
        return b

    @property
    def passive_perception(self):
        p = 10 + self.mod("WIS")
        p += AB.of(self).perception(self)
        return p

    @property
    def xp_mult(self):
        m = 1.0
        for t in self.perks():
            m *= t.get("xp", 1.0)
        m *= self.gear_data.get("xp", 1.0)
        if self.bond_level >= 1:
            m *= 1.1
        if self.heart:
            m *= 1.5
        return m

    @property
    def will(self):
        """Bonus to its saves against binding."""
        p = self.potential
        w = max(self.mod("WIS"), self.mod("CHA")) + (RARITY_WILL[self.rarity] if p is None else POT_WILL[p])
        w += self.level // 4
        w += self.trait_sum("will") + 2 * self.sp.get("hard", 0)
        if self.gleaming:
            w += 2
        if self.elite:
            w += 3
        return w

    @property
    def legres(self):
        return self.sp["legres"] + (1 if self.elite and self.sp["legres"] == 0 else 0)

    @property
    def field(self):
        return self.sp["field"]

    def grade(self):
        total = sum(self.apt.values())
        for th, g in GRADES:
            if total >= th:
                return g
        return "F"

    def power(self):
        """Rough strength rating for AI and display."""
        return sum(self.score(a) for a in ABILS) + self.ac * 2 + self.level * 6

    # ------------------------------------------------------------------ techniques
    def max_uses(self, tid):
        t = TQ.get(tid)
        if t.uses == 0:
            return 0
        n = t.uses
        if self.trait_flag("gifted"):
            n += 1
        n += AB.of(self).extra_uses
        if self.tech_xp.get(tid, 0) >= 20:      # (practised: see crafting.py)
            n += 1
        return n

    def reset_death(self):
        """Back on its feet (or freshly stable): the death saves start over."""
        self.death_succ = self.death_fail = 0
        self.stable = False

    @property
    def dying(self):
        """At 0 HP, not yet stable and not dead (Nuzlocke rules)."""
        return self.hp <= 0 and not self.stable and not self.dead

    def restore(self):
        if self.dead:
            return
        self.hp = self.max_hp
        self.hd_spent = 0
        self.reset_death()
        self.restore_uses()

    # ------------------------------------------------------------------ hit dice (short rests)
    @property
    def hit_die(self):
        """The die it heals with on a short rest: its kind's hit die (d4 to d12)."""
        return max(4, min(12, int(self.sp["hd"]) // 2 * 2))

    @property
    def hit_dice(self):
        """How many Hit Dice it has: one per level, and never fewer than two."""
        return max(2, self.level)

    @property
    def hit_dice_left(self):
        return max(0, self.hit_dice - self.hd_spent)

    def spend_hit_die(self):
        """Spend one Hit Die: heal its roll + CON modifier (at least 1). Returns the HP regained."""
        if self.hit_dice_left <= 0 or self.hp <= 0:
            return 0
        self.hd_spent += 1
        gain = max(1, roll(1, self.hit_die) + self.mod("CON"))
        gain = min(gain, self.max_hp - self.hp)
        self.hp += gain
        return gain

    def restore_uses(self):
        self.uses = {t: self.max_uses(t) for t in self.techs}
        bt = self.bond_tech
        if bt:
            self.uses[bt] = self.max_uses(bt)

    def has_uses(self, tid):
        t = TQ.get(tid)
        if t.uses == 0 and not t.recharge:
            return True
        return self.uses.get(tid, 0) > 0

    def learnable_upto(self, level=None):
        level = level or self.level
        seen = []
        sid = self.sid
        chain = []
        while sid:
            chain.append(sid)
            sid = SP.get(sid)["prevo"]
        for s in reversed(chain):
            for lv, t in SP.get(s)["learnset"]:
                if lv <= level and t not in seen:
                    seen.append(t)
        for lv, t in (SCHOOLS[self.school]["spells"] if self.school in SCHOOLS else []):
            if lv <= level and t not in seen:
                seen.append(t)
        return seen

    def learn(self, tid, replace=None):
        if tid in self.techs:
            return
        if replace is not None and replace in self.techs:
            i = self.techs.index(replace)
            self.techs[i] = tid
            self.uses.pop(replace, None)
        elif len(self.techs) < 4:
            self.techs.append(tid)
        else:
            return
        self.uses[tid] = self.max_uses(tid)

    # ------------------------------------------------------------------ growth
    def gain_xp(self, amount):
        """Returns list of event tuples."""
        events = []
        if self.level >= MAX_LEVEL:
            return events
        self.xp += int(amount)
        while self.level < MAX_LEVEL and self.xp >= self.xp_needed():
            self.xp -= self.xp_needed()
            events += self.level_up()
        if self.level >= MAX_LEVEL:
            self.xp = 0
        return events

    def level_up(self):
        old_max = self.max_hp
        self.level += 1
        self.hp = min(self.max_hp, self.hp + (self.max_hp - old_max)) if self.hp > 0 else 0
        ev = [("level", self.level)]
        if self.level in self.asi_levels():
            self.pending_asi += 1
            ev.append(("asi", None))
        if self.level in self.feat_levels():
            self.pending_feat += 1
            ev.append(("feat", None))
        for lv, t in self.learnset:
            if lv == self.level and t not in self.techs:
                if len(self.techs) < 4:
                    self.learn(t)
                    ev.append(("learned", t))
                else:
                    self.pending_learn.append(t)
                    ev.append(("can_learn", t))
        if self.evo_ready():
            ev.append(("can_evolve", self.sp["evo"]["to"]))
        return ev

    def apply_asi(self, a, b=None):
        """+2 to a (or +1/+1 to a and b)."""
        if b and b != a:
            self.asi[a] += 1
            self.asi[b] += 1
        else:
            self.asi[a] += 2
        self.pending_asi = max(0, self.pending_asi - 1)
        self.hp = min(self.hp, self.max_hp)

    def auto_asi(self):
        while self.pending_asi > 0:
            self.apply_asi(self.best_stat())

    def best_stat(self):
        uses = {}
        for t in self.techs:
            st = TQ.get(t).stat
            uses[st] = uses.get(st, 0) + 1
        if uses:
            top = max(uses, key=lambda k: (uses[k], self.score(k)))
            if self.score(top) < 22 and not chance(0.25):
                return top
        return RNG.choice(["CON", "DEX", top if uses else "STR"])

    def evo_ready(self):
        evo = self.sp["evo"]
        if evo and evo.get("level") and self.level >= evo["level"] and self.bond_level >= evo.get("bond", 0):
            return evo["to"]
        return None

    def evo_options(self):
        """Every form it could ascend into: the usual one first, then any alternatives (a choice)."""
        evo = self.sp["evo"]
        return [evo["to"]] + list(evo.get("alt", [])) if evo else []

    def evo_waits_on_bond(self):
        """The bond level its ascension still needs (it is old enough, but not close enough), or 0."""
        evo = self.sp["evo"]
        if evo and evo.get("level") and self.level >= evo["level"] and self.bond_level < evo.get("bond", 0):
            return evo["bond"]
        return 0

    def evolve(self, to):
        old = self.sp
        frac = self.hp / max(1, self.max_hp)
        idx = old["abilities"].index(self.ability) if self.ability in old["abilities"] else -1
        self.sid = to
        new = self.sp
        if idx >= 0:
            self.ability = new["abilities"][min(idx, len(new["abilities"]) - 1)]
        elif self.ability == old["hidden"]:
            self.ability = new["hidden"]
        self.hp = max(1, int(round(self.max_hp * frac))) if self.hp > 0 else 0
        if self.school not in new["schools"]:           # (a caster keeps its school if the new kind has it)
            self.school = RNG.choice(new["schools"]) if new["schools"] else ""
        new_techs = [t for lv, t in new["learnset"] if lv <= 1 and t not in self.techs]
        for t in self.techs:
            self.uses[t] = min(self.uses.get(t, 0), self.max_uses(t)) if TQ.get(t).uses else 0
        return new_techs

    # ------------------------------------------------------------------ serialization
    def to_dict(self):
        return dict(uid=self.uid, sid=self.sid, nick=self.nick, level=self.level, xp=self.xp, apt=self.apt,
                    asi=self.asi, traits=self.traits, ability=self.ability, techs=self.techs, uses=self.uses,
                    hp=self.hp, gleaming=self.gleaming, heart=self.heart, elite=self.elite, boss_hp=self.boss_hp,
                    pending_asi=self.pending_asi, pending_learn=self.pending_learn,
                    caught_floor=self.caught_floor, kills=self.kills, gear=self.gear, bond=self.bond,
                    breakthrough=self.breakthrough, feats=self.feats, pending_feat=self.pending_feat,
                    people=self.people, given=self.given, surname=self.surname, weapon=self.weapon,
                    offhand=self.offhand, armor=self.armor, attuned=self.attuned, pact_strain=self.pact_strain, inspired=self.inspired, infusions=self.infusions, tech_xp=self.tech_xp, notable=self.notable, stray=self.stray, wage=self.wage, morale=self.morale,
                    sworn=self.sworn, warned=self.warned, own_arms=self.own_arms, resentful=self.resentful,
                    escape_warned=self.escape_warned, geas=self.geas, school=self.school, hd_spent=self.hd_spent,
                    death_succ=self.death_succ, death_fail=self.death_fail, stable=self.stable, dead=self.dead, faction=self.faction)

    @classmethod
    def from_dict(cls, d):
        m = cls(d["sid"], d["level"])
        for k, v in d.items():
            setattr(m, k, v)
        if "attuned" not in d:                  # (saved before attunement: keep its best piece working)
            m.attune_best()
        return m


# ---------------------------------------------------------------------- generation
def roll_aptitude(gleaming):
    a = roll(1, 6) - 3
    if gleaming:
        a = max(a, roll(1, 6) - 3)
    return a


def roll_traits(gleaming):
    r = RNG.random()
    n = 0 if r < 0.35 else (1 if r < 0.85 else 2)
    picks = []
    pool = list(TRAITS.items())
    if gleaming:
        good = [(k, v["weight"]) for k, v in pool if v["good"] == 1]
        picks.append(weighted_choice(good))
        n = max(0, n - 1) + (1 if chance(0.4) else 0)
    for _ in range(n):
        cand = [(k, v["weight"]) for k, v in pool if k not in picks]
        t = weighted_choice(cand)
        picks.append(t)
    # avoid contradictory pairs
    if "docile" in picks and "feral" in picks:
        picks.remove("feral")
    if "runt" in picks and "hulking" in picks:
        picks.remove("hulking")
    return picks


def choose_techs(m):
    learn = m.learnable_upto()
    # favour recent techniques, keep some randomness
    weighted = list(learn)
    chosen = []
    recent = list(reversed(weighted))
    for t in recent:
        if len(chosen) >= 4:
            break
        if chance(0.8) or len(recent) - recent.index(t) <= 4 - len(chosen):
            chosen.append(t)
    for t in recent:
        if len(chosen) >= 4:
            break
        if t not in chosen:
            chosen.append(t)
    # wild technique (like an egg move): 10%
    if m.sp["wild"] and chance(0.10):
        w = RNG.choice(m.sp["wild"])
        if w not in chosen:
            if len(chosen) >= 4:
                chosen[RNG.randrange(len(chosen))] = w
            else:
                chosen.append(w)
    # make sure there's an at-will damaging technique
    if not any(TQ.get(t).uses == 0 and not TQ.get(t).recharge and TQ.get(t).damaging for t in chosen):
        atwill = [t for t in learn if TQ.get(t).uses == 0 and not TQ.get(t).recharge and TQ.get(t).damaging]
        if atwill:
            if len(chosen) >= 4:
                chosen[-1] = atwill[0]
            else:
                chosen.insert(0, atwill[0])
    return chosen[:4]


def roll_people(sid, floor):
    """A people for a humanoid role, favouring those common on this floor; "" for other kinds."""
    peoples = SP.get(sid)["peoples"]
    if not peoples:
        return ""
    opts = []
    for p in peoples:
        d = PEOPLES[p]
        lo, hi = d.get("common", (0, -1))
        opts.append((p, d["weight"] * (4 if lo <= floor <= hi else 1)))
    return weighted_choice(opts)


def give_name(m):
    """Name it, if its kind has names: by its people's culture, or its species' own."""
    culture = PEOPLES[m.people]["names"] if m.people else m.sp["names"]
    if culture:
        m.given, m.surname = NM.name_for(culture, m.sp["titles"])


def generate(sid, level, gleaming=None, gleam_odds=160, elite=False, hidden_bonus=0.0, floor=None):
    level = max(1, min(MAX_LEVEL, level))
    m = Monster(sid, level)
    m.people = roll_people(sid, floor if floor is not None else round(level / 0.8))
    give_name(m)
    for a in m.sp["arms"]:                 # it comes carrying the arms its kind carries
        setattr(m, IT.slot_of(a), a)
    if gleaming is None:
        gleaming = RNG.randrange(gleam_odds) == 0
    m.gleaming = gleaming
    m.apt = {a: roll_aptitude(gleaming) for a in ABILS}
    m.traits = roll_traits(gleaming)
    s = m.sp
    if chance(0.05 + hidden_bonus + (0.15 if gleaming else 0)):
        m.ability = s["hidden"]
    else:
        m.ability = RNG.choice(s["abilities"])
    m.elite = elite
    m.school = RNG.choice(s["schools"]) if s["schools"] else ""
    m.techs = choose_techs(m)
    m.pending_asi = sum(1 for lv in m.asi_levels() if lv <= level)
    m.auto_asi()
    for lv in m.feat_levels():
        if lv <= level and m.feat_options():
            m.feats.append(RNG.choice(m.feat_options()))
    m.restore()
    return m


def ascension_chain(sid):
    """All species in this monster's line, base first."""
    base = sid
    while SP.get(base)["prevo"]:
        base = SP.get(base)["prevo"]
    chain = [base]
    while SP.get(chain[-1])["evo"]:
        chain.append(SP.get(chain[-1])["evo"]["to"])
    return chain
