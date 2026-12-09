"""What each monster ability *does*, as a registry of hooks.

Names and descriptions live in traits.ABILITIES. Behaviour lives here: each ability is a
subclass of Ability registered with @ability("id"), and overrides only the hooks it needs.
The battle engine and Monster call the hooks at fixed points, so adding an ability means
adding one class here rather than threading `if m.ability == ...` through the engine.

Hooks receive the Battle (`b`) and Combatants; they may roll dice, print messages and change
state, exactly as the engine would. Abilities that are also granted by traits (lucky,
vampiric, skittish) are checked with Monster.has() and need no class.
"""
from .core import RNG, roll, roll_dice, d20, chance, parse_dice, PHYSICAL
from .conditions import CONDITIONS
from .traits import FEATS, PEOPLES

REGISTRY = {}
GEAR = {}          # gear item id -> behaviour, for gear with a special effect
BOND = {}          # bond level -> behaviour (the perks that need hooks)


def ability(aid):
    def register(cls):
        REGISTRY[aid] = cls()
        cls.id = aid
        return cls
    return register


def gear(iid):
    def register(cls):
        GEAR[iid] = cls()
        cls.id = iid
        return cls
    return register


class Ability:
    id = None

    # ---- static modifiers, read by Monster
    ac = 0                    # flat AC
    bloodied_ac = 0           # AC while below half HP
    init = 0
    crit = 0                  # widens the crit range
    extra_uses = 0            # extra uses of each limited technique
    resist = ()               # damage types resisted
    cond_immune = ()          # conditions it can't suffer

    def perception(self, m):
        return 0

    # ---- vision
    sees_all = False          # ignores Dodge, Blur and Blink
    ignores_blur = False      # ignores Blur and Blink

    # ---- flags
    flees_freely = False      # always escapes wild battles
    spots_ambush = False
    ambusher = False          # lies in wait and strikes first
    corrodes_constructs = False
    jinx = False              # rerolls the opponent's natural 20s
    salvages = False          # recovers the vessel after a failed bind
    bind_dc = 0               # bonus to bind DC while leading

    def blocks_bind(self, m):
        return False

    # ---- battle hooks
    def on_enter(self, b, c):
        """It comes into battle."""

    def opponent_turn_start(self, b, owner, victim):
        """Its opponent's turn starts (auras)."""

    def regen(self, b, c):
        """HP regained at the start of its turn."""
        return 0

    def turn_start(self, b, c):
        """Its turn starts, after regeneration."""

    def reflects(self, b, target, user, tech):
        """True if the technique bounces back at the user."""
        return False

    def attack_adv(self, b, user, target, tech):
        """+1 for advantage, -1 for disadvantage on its own attack."""
        return 0

    def defend_adv(self, b, target, user, tech, ignores_blur):
        """+1/-1 on attacks made against it."""
        return 0

    def attack_bonus(self, b, user, tech):
        return 0

    def defend_penalty(self, b, target, tech):
        """Subtracted from the attacker's roll."""
        return 0

    def crit_min(self, b, user, target, cm):
        return cm

    def strength_damage(self, b, user, dice, crit):
        """Extra base damage on STR techniques."""
        return 0

    def extra_damage(self, b, user, target, tier, crit, dtype):
        """Extra damage parts on a hit: list of (amount, dtype)."""
        return []

    def contact_damage(self, b, defender, attacker):
        """It was hit in melee (damage reprisals)."""

    def contact_effect(self, b, defender, attacker):
        """It was hit in melee (lingering effects), after trait reprisals."""

    def save_adv(self, b, target, abil, cond):
        return 0

    def resists(self, b, tgt, dtype, attack):
        return False

    def reduce_damage(self, b, tgt, amount, dtype):
        return amount

    def damage_mult(self, b, src, tgt):
        """Multiplier and note on damage it deals."""
        return 1, ""

    def after_damage(self, b, tgt, amount, dtype, quiet):
        """It took damage (and is still standing or not)."""

    def survive(self, b, tgt, amount, dtype):
        """It just dropped to 0 HP; may set HP back above 0."""

    def wounded(self, b, tgt):
        """It took damage and is still standing."""

    def on_kill(self, b, src, tgt):
        """It dropped a foe to 0 HP."""

    def on_faint(self, b, c, opp):
        """It fainted."""

    def on_foe_defeated(self, b, c):
        """A wild foe fainted while it was out."""


NONE = Ability()


class Combined(Ability):
    """An ability and a piece of gear acting together. Every hook runs the ability first,
    then the gear; numeric results add up, yes/no results are true if either says so."""

    def __init__(self, a, g):
        self.a, self.g = a, g
        self.id = a.id
        for k in ("ac", "bloodied_ac", "init", "crit", "extra_uses", "bind_dc"):
            setattr(self, k, getattr(a, k) + getattr(g, k))
        for k in ("sees_all", "ignores_blur", "flees_freely", "spots_ambush", "ambusher", "jinx", "salvages",
                  "corrodes_constructs"):
            setattr(self, k, getattr(a, k) or getattr(g, k))
        self.resist = tuple(a.resist) + tuple(g.resist)
        self.cond_immune = tuple(a.cond_immune) + tuple(g.cond_immune)

    def perception(self, m):
        return self.a.perception(m) + self.g.perception(m)

    def blocks_bind(self, m):
        return self.a.blocks_bind(m) or self.g.blocks_bind(m)

    def on_enter(self, b, c):
        self.a.on_enter(b, c)
        self.g.on_enter(b, c)

    def opponent_turn_start(self, b, owner, victim):
        self.a.opponent_turn_start(b, owner, victim)
        if owner.alive and victim.alive:
            self.g.opponent_turn_start(b, owner, victim)

    def regen(self, b, c):
        return self.a.regen(b, c) + self.g.regen(b, c)

    def turn_start(self, b, c):
        self.a.turn_start(b, c)
        self.g.turn_start(b, c)

    def reflects(self, b, target, user, tech):
        return self.a.reflects(b, target, user, tech) or self.g.reflects(b, target, user, tech)

    def attack_adv(self, b, user, target, tech):
        return self.a.attack_adv(b, user, target, tech) + self.g.attack_adv(b, user, target, tech)

    def defend_adv(self, b, target, user, tech, ignores_blur):
        return (self.a.defend_adv(b, target, user, tech, ignores_blur)
                + self.g.defend_adv(b, target, user, tech, ignores_blur))

    def attack_bonus(self, b, user, tech):
        return self.a.attack_bonus(b, user, tech) + self.g.attack_bonus(b, user, tech)

    def defend_penalty(self, b, target, tech):
        return self.a.defend_penalty(b, target, tech) + self.g.defend_penalty(b, target, tech)

    def crit_min(self, b, user, target, cm):
        return self.g.crit_min(b, user, target, self.a.crit_min(b, user, target, cm))

    def strength_damage(self, b, user, dice, crit):
        return self.a.strength_damage(b, user, dice, crit) + self.g.strength_damage(b, user, dice, crit)

    def extra_damage(self, b, user, target, tier, crit, dtype):
        return (self.a.extra_damage(b, user, target, tier, crit, dtype)
                + self.g.extra_damage(b, user, target, tier, crit, dtype))

    def contact_damage(self, b, defender, attacker):
        self.a.contact_damage(b, defender, attacker)
        self.g.contact_damage(b, defender, attacker)

    def contact_effect(self, b, defender, attacker):
        self.a.contact_effect(b, defender, attacker)
        self.g.contact_effect(b, defender, attacker)

    def save_adv(self, b, target, abil, cond):
        return self.a.save_adv(b, target, abil, cond) + self.g.save_adv(b, target, abil, cond)

    def resists(self, b, tgt, dtype, attack):
        return self.a.resists(b, tgt, dtype, attack) or self.g.resists(b, tgt, dtype, attack)

    def reduce_damage(self, b, tgt, amount, dtype):
        return self.g.reduce_damage(b, tgt, self.a.reduce_damage(b, tgt, amount, dtype), dtype)

    def damage_mult(self, b, src, tgt):
        m1, n1 = self.a.damage_mult(b, src, tgt)
        m2, n2 = self.g.damage_mult(b, src, tgt)
        return m1 * m2, n1 + n2

    def after_damage(self, b, tgt, amount, dtype, quiet):
        self.a.after_damage(b, tgt, amount, dtype, quiet)
        self.g.after_damage(b, tgt, amount, dtype, quiet)

    def survive(self, b, tgt, amount, dtype):
        self.a.survive(b, tgt, amount, dtype)
        if tgt.mon.hp <= 0:
            self.g.survive(b, tgt, amount, dtype)

    def wounded(self, b, tgt):
        self.a.wounded(b, tgt)
        self.g.wounded(b, tgt)

    def on_kill(self, b, src, tgt):
        self.a.on_kill(b, src, tgt)
        self.g.on_kill(b, src, tgt)

    def on_faint(self, b, c, opp):
        self.a.on_faint(b, c, opp)
        self.g.on_faint(b, c, opp)

    def on_foe_defeated(self, b, c):
        self.a.on_foe_defeated(b, c)
        self.g.on_foe_defeated(b, c)


_COMBINED = {}


def of(m):
    """The behaviour of a monster: its ability, plus its feats, its gear and its bond with you where
    those do anything in battle. Hooks run in that order."""
    a = REGISTRY.get(m.ability, NONE)
    hooks = [FEATS[f].get("hook") for f in getattr(m, "feats", ())]
    if getattr(m, "people", ""):
        hooks.append(PEOPLES[m.people].get("hook"))
    hooks = tuple(h for h in hooks if h in REGISTRY and h != m.ability)
    g = GEAR.get(getattr(m, "gear", "").partition("+")[0])     # reinforced gear keeps its effect
    bl = m.bond_level if hasattr(m, "bond") else 0
    bd = BOND.get(bl)
    if g is None and bd is None and not hooks:
        return a
    key = (m.ability, hooks, m.gear if g else "", bl if bd else 0)
    if key not in _COMBINED:
        x = a
        for part in [REGISTRY[h] for h in hooks] + [g, bd]:
            if part is not None:
                x = Combined(x, part)
        _COMBINED[key] = x
    return _COMBINED[key]


def _dc(m, stat="CON"):
    return 8 + m.prof + m.mod(stat)


def _cleanse(c):
    for k in [k for k in c.st if CONDITIONS[k]["bad"]]:
        c.st.pop(k, None)


# ---------------------------------------------------------------- static ability modifiers
@ability("thick_hide")
class ThickHide(Ability):
    ac = 2


@ability("incorporeal")
class Incorporeal(Ability):
    resist = ("bludgeoning", "piercing", "slashing")


@ability("amorphous")
class Amorphous(Ability):
    cond_immune = ("restrained", "prone")


@ability("savage")
class Savage(Ability):
    crit = 1


@ability("swift")
class Swift(Ability):
    init = 5


@ability("keen_senses")
class KeenSenses(Ability):
    init = 3
    spots_ambush = True

    def perception(self, m):
        return 2 + m.prof


@ability("spellsurge")
class Spellsurge(Ability):
    extra_uses = 1


@ability("nimble_escape")
class NimbleEscape(Ability):
    bloodied_ac = 2
    flees_freely = True


# ---------------------------------------------------------------- senses and defences
@ability("echolocation")
class Echolocation(Ability):
    sees_all = True
    cond_immune = ("blinded",)


@ability("all_seeing")
class AllSeeing(Echolocation):
    pass


@ability("devils_sight")
class DevilsSight(Ability):
    ignores_blur = True
    cond_immune = ("blinded",)


@ability("luminous")
class Luminous(DevilsSight):
    pass


@ability("blink")
class Blink(Ability):
    def defend_adv(self, b, target, user, tech, ignores_blur):
        return -1 if not target.blink_broken and not ignores_blur else 0


@ability("shadowmeld")
class Shadowmeld(Ability):
    def defend_adv(self, b, target, user, tech, ignores_blur):
        return -1 if b.round - target.entered_round <= 1 else 0


@ability("flyby")
class Flyby(Ability):
    cond_immune = ("prone",)

    def defend_penalty(self, b, target, tech):
        return 1 if tech.melee else 0


@ability("magic_resistance")
class MagicResistance(Ability):
    def save_adv(self, b, target, abil, cond):
        return 1


@ability("sure_footed")
class SureFooted(Ability):
    def save_adv(self, b, target, abil, cond):
        return 1 if abil in ("STR", "DEX") else 0


@ability("telepathic")
class Telepathic(Ability):
    cond_immune = ("dazed", "confused")

    def save_adv(self, b, target, abil, cond):
        return 1 if abil in ("INT", "WIS", "CHA") else 0


@ability("fey_ancestry")
class FeyAncestry(Ability):
    cond_immune = ("asleep",)

    def save_adv(self, b, target, abil, cond):
        return 1 if cond == "charmed" else 0


@ability("stalwart")
class Stalwart(Ability):
    cond_immune = ("prone",)

    def save_adv(self, b, target, abil, cond):
        return 1 if cond in ("charmed", "frightened") else 0


@ability("stone_skin")
class StoneSkin(Ability):
    def reduce_damage(self, b, tgt, amount, dtype):
        return max(0, amount - 2 * tgt.mon.tier) if dtype in PHYSICAL else amount


@ability("adaptive")
class Adaptive(Ability):
    def resists(self, b, tgt, dtype, attack):
        return tgt.adapt == dtype

    def after_damage(self, b, tgt, amount, dtype, quiet):
        if amount > 0 and tgt.adapt != dtype and tgt.mon.hp > 0:
            tgt.adapt = dtype
            if not quiet:
                b.msg("  {gray}%s's hide shifts to resist %s.{/}" % (tgt.name, dtype))


@ability("swarm")
class Swarm(Ability):
    def resists(self, b, tgt, dtype, attack):
        m = tgt.mon
        return attack and m.hp * 2 > m.max_hp


@ability("spell_mirror")
class SpellMirror(Ability):
    def reflects(self, b, target, user, tech):
        if target.mirror_used or not tech.damaging or tech.melee:
            return False
        target.mirror_used = True
        b.msg("  {magenta}%s's mirrored hide flings the %s back!{/}" % (target.name, tech.name))
        return True


# ---------------------------------------------------------------- melee reprisals
class _ContactDamage(Ability):
    dtype = None

    def contact_damage(self, b, defender, attacker):
        if not defender.alive:
            return
        dm = defender.mon
        d = roll(dm.tier, 4)
        b.msg("  %s is hurt by %s's %s!" % (attacker.name, defender.name, _name(self.id)))
        b.deal_damage(defender, attacker, d, self.dtype, quiet_crit=True)


@ability("thorny_body")
class ThornyBody(_ContactDamage):
    dtype = "piercing"


@ability("heated_body")
class HeatedBody(_ContactDamage):
    dtype = "fire"


@ability("static_body")
class StaticBody(_ContactDamage):
    dtype = "lightning"


@ability("acidic_body")
class AcidicBody(_ContactDamage):
    dtype = "acid"

    def contact_damage(self, b, defender, attacker):
        if not defender.alive:
            return
        super().contact_damage(b, defender, attacker)
        if attacker.ac_pen < 4:
            attacker.ac_pen += 1


class _ContactSave(Ability):
    save, cond, dur = "CON", None, 1

    def contact_effect(self, b, defender, attacker):
        if not attacker.alive:
            return
        dm = defender.mon
        dc = _dc(dm)
        if not attacker.has(self.cond) and not b.saving_throw(attacker, self.save, dc, quiet=True, cond=self.cond):
            b.msg("  %s's %s affects %s!" % (defender.name, _name(self.id), attacker.name))
            b.apply_cond(attacker, self.cond, self.dur, dc, self.save)


@ability("poison_skin")
class PoisonSkin(_ContactSave):
    save, cond, dur = "CON", "poisoned", 2


@ability("adhesive")
class Adhesive(_ContactSave):
    save, cond, dur = "STR", "restrained", 1


@ability("blinding_dust")
class BlindingDust(_ContactSave):
    save, cond, dur = "CON", "blinded", 1


# ---------------------------------------------------------------- auras on the foe's turn
@ability("stench")
class Stench(Ability):
    def opponent_turn_start(self, b, owner, victim):
        if victim.stench_immune or "poisoned" in victim.mon.cond_immunes:
            return
        if b.saving_throw(victim, "CON", _dc(owner.mon), quiet=True):
            victim.stench_immune = True
        else:
            b.msg("%s gags on %s's stench!" % (victim.name, owner.name))
            b.apply_cond(victim, "poisoned", 1, None, None)


class _AuraCondition(Ability):
    save, cond, text = "CON", None, ""
    cond_on_save = False      # pass the condition to the save (for condition-specific advantage)

    def opponent_turn_start(self, b, owner, victim):
        if self.cond in victim.mon.cond_immunes or victim.has(self.cond):
            return
        kw = dict(cond=self.cond) if self.cond_on_save else {}
        if not b.saving_throw(victim, self.save, _dc(owner.mon), quiet=True, **kw):
            b.msg(self.text % (owner.name, victim.name))
            b.apply_cond(victim, self.cond, 1, None, None)


@ability("gibbering")
class Gibbering(_AuraCondition):
    save, cond, text = "WIS", "confused", "%s's gibbering fills %s's mind!"
    cond_on_save = True


@ability("chilling_aura")
class ChillingAura(_AuraCondition):
    save, cond, text = "CON", "slowed", "%s's chilling aura numbs %s."


@ability("radiant_aura")
class RadiantAura(Ability):
    def opponent_turn_start(self, b, owner, victim):
        if victim.mon.ctype in ("Undead", "Fiend"):
            b.msg("%s's holy radiance sears %s!" % (owner.name, victim.name))
            b.deal_damage(owner, victim, roll(owner.mon.tier, 6), "radiant")


# ---------------------------------------------------------------- recovery
@ability("regeneration")
class Regeneration(Ability):
    def regen(self, b, c):
        if c.took_fire_acid:
            b.msg("{gray}%s's wounds smoulder and don't regenerate.{/}" % c.name)
            return 0
        return roll(c.mon.tier, 6)


@ability("verdant_mend")
class VerdantMend(Ability):
    def regen(self, b, c):
        return roll(c.mon.tier, 4)


@ability("photosynth")
class Photosynth(Ability):
    def regen(self, b, c):
        if any(x.field == "light" and x.hp > 0 for x in b.player.party):
            return roll(c.mon.tier, 4)
        return 0


@ability("wellspring")
class Wellspring(Ability):
    def turn_start(self, b, c):
        from . import techniques as TQ
        m = c.mon
        spent = [t for t in m.techs if TQ.get(t).uses and m.uses.get(t, 0) < m.max_uses(t)]
        if spent and roll(1, 6) >= 5:
            t = RNG.choice(spent)
            m.uses[t] = m.uses.get(t, 0) + 1
            b.msg("{gray}%s's wellspring restores a use of %s.{/}" % (c.name, TQ.get(t).name))


@ability("undead_fortitude")
class UndeadFortitude(Ability):
    def survive(self, b, tgt, amount, dtype):
        m = tgt.mon
        if dtype != "radiant" and d20()[0] + m.save_bonus("CON") >= 5 + amount:
            m.hp = 1
            b.msg("  {green}%s refuses to fall! (Undead Fortitude){/}" % tgt.name)


@ability("reassemble")
class Reassemble(Ability):
    def survive(self, b, tgt, amount, dtype):
        if not tgt.relentless_used:
            tgt.relentless_used = True
            tgt.mon.hp = 1
            b.msg("  {green}%s clatters back together! (1 HP){/}" % tgt.name)


@ability("rebirth")
class Rebirth(Ability):
    def survive(self, b, tgt, amount, dtype):
        if not tgt.relentless_used:
            m = tgt.mon
            tgt.relentless_used = True
            m.hp = max(1, m.max_hp // 2)
            _cleanse(tgt)
            b.msg("  {yellow}%s bursts into flame and is reborn from the ashes! (%d HP){/}" % (tgt.name, m.hp))


@ability("overclock")
class Overclock(Ability):
    def wounded(self, b, tgt):
        m = tgt.mon
        if not tgt.overclocked and m.hp * 2 < m.max_hp:
            tgt.overclocked = True
            tgt.st["hasted"] = dict(t=3)
            b.msg("  %s's gears whine: {yellow}Overclock!{/} It's hasted!" % tgt.name)


# ---------------------------------------------------------------- offence
@ability("pack_tactics")
class PackTactics(Ability):
    def attack_bonus(self, b, user, tech):
        m = user.mon
        return min(3, sum(1 for x in b._side_party(user) if x is not m and x.hp > 0))

    def attack_adv(self, b, user, target, tech):
        return 1 if any((id(p), id(target)) in b.struck for p in b.partners(user)) else 0


@ability("blood_frenzy")
class BloodFrenzy(Ability):
    def attack_adv(self, b, user, target, tech):
        tm = target.mon
        return 1 if tm.hp * 2 < tm.max_hp and target is not user else 0


@ability("web_walker")
class WebWalker(Ability):
    cond_immune = ("restrained",)

    def crit_min(self, b, user, target, cm):
        return min(cm, 18) if target.has("restrained") else cm


@ability("metal_eater")
class MetalEater(Ability):
    corrodes_constructs = True

    def crit_min(self, b, user, target, cm):
        return min(cm, 18) if target.ac() >= 16 else cm


# ---------------------------------------------------------------- signature abilities (true to the stat blocks)
@ability("shapechanger")
class Shapechanger(Ability):
    def wounded(self, b, tgt):
        m = tgt.mon
        if "shapechanger" not in tgt.used and m.hp * 2 < m.max_hp:
            tgt.used.add("shapechanger")
            _cleanse(tgt)
            tgt.temp_hp = max(tgt.temp_hp, roll(m.tier, 8))
            b.msg("  {magenta}%s twists into another shape, shaking off what ailed it!{/} (%d temporary HP)" % (
                tgt.name, tgt.temp_hp))


@ability("swallow")
class Swallow(Ability):
    def extra_damage(self, b, user, target, tier, crit, dtype):
        if target.has("restrained") or target.has("grappled"):
            if "swallow_msg" not in user.used:
                user.used.add("swallow_msg")
                b.msg("  {red}%s swallows %s whole!{/}" % (user.name, target.name))
            return [(roll(tier * (2 if crit else 1), 6), "acid")]
        return []


@ability("petrifying_gaze")
class PetrifyingGaze(_AuraCondition):
    save, cond, text = "CON", "restrained", "%s's gaze turns %s's limbs to stone!"


@ability("two_heads")
class TwoHeads(Ability):
    def perception(self, m):
        return 3

    def save_adv(self, b, target, abil, cond):
        return 1 if cond in ("charmed", "frightened", "stunned", "asleep") else 0


@ability("martial_advantage")
class MartialAdvantage(Ability):
    def extra_damage(self, b, user, target, tier, crit, dtype):
        if user.ma_round == b.round:
            return []
        if any(x is not user.mon and x.hp > 0 for x in b._side_party(user)) or b.partners(user):
            user.ma_round = b.round
            return [(roll(tier * (2 if crit else 1), 6), dtype)]
        return []


@ability("relentless")
class Relentless(Ability):
    def survive(self, b, tgt, amount, dtype):
        m = tgt.mon
        if "relentless" not in tgt.used and amount <= 7 * m.tier:
            tgt.used.add("relentless")
            m.hp = 1
            b.msg("  {green}%s shrugs off the blow and keeps coming! (Relentless){/}" % tgt.name)


@ability("grappler")
class Grappler(Ability):
    def attack_adv(self, b, user, target, tech):
        return 1 if (target.has("restrained") or target.has("grappled")) and tech.melee else 0


@ability("mind_shield")
class MindShield(Ability):
    cond_immune = ("charmed", "frightened")


@ability("true_sight")
class TrueSight(Ability):
    sees_all = True


@ability("unbound")
class Unbound(Ability):
    cond_immune = ("restrained", "paralyzed")


@ability("chameleon_skin")
class ChameleonSkin(Ability):
    def defend_adv(self, b, target, user, tech, ignores_blur):
        return -1 if b.round <= 1 and not ignores_blur else 0


@ability("soul_eater")
class SoulEater(Ability):
    def on_kill(self, b, src, tgt):
        if src is not None and src.alive:
            b.heal(src, roll(src.mon.tier, 10), "feeds on the fallen soul and heals")


@ability("brute")
class Brute(Ability):
    def strength_damage(self, b, user, dice, crit):
        return roll_dice("1d%d" % (parse_dice(dice)[1] or 4), 1, crit)


@ability("opportunist")
class Opportunist(Ability):
    def extra_damage(self, b, user, target, tier, crit, dtype):
        if target.bad_conditions():
            return [(roll(tier * (2 if crit else 1), 6), dtype)]
        return []


@ability("charge")
class Charge(Ability):
    def extra_damage(self, b, user, target, tier, crit, dtype):
        if user.charged:
            return []
        user.charged = True
        part = (roll(tier * (2 if crit else 1), 8), dtype)
        b.msg("  %s charges in!" % user.name)
        return [part]


@ability("siege_monster")
class SiegeMonster(Ability):
    def damage_mult(self, b, src, tgt):
        return (2, " {yellow}(siege){/}") if tgt.mon.ctype == "Construct" else (1, "")


@ability("consume_life")
class ConsumeLife(Ability):
    def on_kill(self, b, src, tgt):
        b.heal(src, roll(2 * src.mon.tier, 8), "consumes the fading life and heals")


@ability("rampage")
class Rampage(Ability):
    def on_kill(self, b, src, tgt):
        sm = src.mon
        src.temp_hp = max(src.temp_hp, sm.level)
        b.msg("  %s rampages! (+%d temp HP)" % (src.name, sm.level))


# ---------------------------------------------------------------- entering and leaving
@ability("dragons_hoard")
class DragonsHoard(Ability):
    def on_enter(self, b, c):
        c.hoard = min(3, b.player.run_gold // 300) if c.side == "ally" else 2
        if c.hoard:
            b.msg("%s's eyes glitter at the hoard. (+%d AC and to hit)" % (c.name, c.hoard))


@ability("menacing")
class Menacing(Ability):
    def on_enter(self, b, c):
        targets = [e for e in b.enemies(c) if e.alive] if b.double else [b.other(c)]
        if targets and targets[0].alive:
            dc = 8 + c.mon.prof + c.mon.mod("CHA")
            b.msg("%s looms menacingly!" % c.name)
            for o in targets:
                if not b.saving_throw(o, "WIS", dc, cond="frightened"):
                    b.apply_cond(o, "frightened", 1, dc, "WIS")


@ability("martyr")
class Martyr(Ability):
    def on_faint(self, b, c, opp):
        b.martyr[c.side] = True


@ability("death_burst")
class DeathBurst(Ability):
    def on_faint(self, b, c, opp):
        if opp.alive:
            b.msg("%s explodes in a burst of flame!" % c.name)
            dmg = roll(2 * c.mon.tier, 6)
            ok = b.saving_throw(opp, "DEX", _dc(c.mon))
            b.deal_damage(None, opp, dmg // 2 if ok else dmg, "fire")


@ability("sticky_fingers")
class StickyFingers(Ability):
    def on_foe_defeated(self, b, c):
        if chance(0.35):
            from .dungeon import roll_loot
            from . import items as IT
            iid = roll_loot(max(1, b.game.floor_no))
            b.player.add_item(iid)
            b.msg("%s pockets something shiny: {cyan}%s{/}!" % (c.name, IT.name(iid)))


# ---------------------------------------------------------------- binding
@ability("binding_aura")
class BindingAura(Ability):
    bind_dc = 2


@ability("jinx")
class Jinx(Ability):
    jinx = True


@ability("salvager")
class Salvager(Ability):
    salvages = True


@ability("sovereign")
class Sovereign(Ability):
    def blocks_bind(self, m):
        return m.hp * 2 > m.max_hp


# ---------------------------------------------------------------- handled elsewhere
# lucky, vampiric, skittish: shared with trait flags, checked through Monster.has().
@ability("false_appearance")
class FalseAppearance(Ability):
    ambusher = True           # dungeon.py also places these monsters as still lurkers


# ---------------------------------------------------------------- gear with special effects
@gear("mending_ring")
class MendingRing(Ability):
    def regen(self, b, c):
        return roll(c.mon.tier, 4)


@gear("berserker_torc")
class BerserkerTorc(Ability):
    def extra_damage(self, b, user, target, tier, crit, dtype):
        m = user.mon
        if m.hp * 2 < m.max_hp:
            return [(roll(tier * (2 if crit else 1), 6), dtype)]
        return []


@gear("displacer_cloak")
class DisplacerCloak(Ability):
    def defend_adv(self, b, target, user, tech, ignores_blur):
        return -1 if not target.cloak_hit and not ignores_blur else 0

    def after_damage(self, b, tgt, amount, dtype, quiet):
        if amount > 0 and not tgt.cloak_hit:
            tgt.cloak_hit = True
            if tgt.mon.hp > 0 and not quiet:
                b.msg("  {gray}%s's displacement flickers and fails.{/}" % tgt.name)

    def turn_start(self, b, c):
        c.cloak_hit = False


@gear("periapt_of_closure")
class PeriaptOfClosure(Ability):
    def survive(self, b, tgt, amount, dtype):
        if not tgt.periapt_used:
            tgt.periapt_used = True
            tgt.mon.hp = 1
            b.msg("  {green}%s's periapt flares - the wound closes! (1 HP){/}" % tgt.name)


# ---------------------------------------------------------------- bond perks
class BondPerks(Ability):
    """Trusting (2): rally once per battle. Loyal (3) and up: also refuse to fall once."""

    def __init__(self, level):
        self.level = level

    def turn_start(self, b, c):
        m = c.mon
        if not c.rallied and 0 < m.hp and m.hp * 4 < m.max_hp:
            c.rallied = True
            b.msg("{green}%s hears your voice and rallies!{/}" % c.name)
            b.heal(c, roll(m.tier, 6), "regains")

    def survive(self, b, tgt, amount, dtype):
        if self.level >= 3 and not tgt.steadfast_used:
            tgt.steadfast_used = True
            tgt.mon.hp = 1
            b.msg("  {green}%s won't let you down! It stays standing. (1 HP){/}" % tgt.name)


for _lv in (2, 3, 4):
    BOND[_lv] = BondPerks(_lv)
    BOND[_lv].id = "bond%d" % _lv


def _name(aid):
    from .traits import ability_name
    return ability_name(aid)


HANDLED_BY_FLAGS = ("lucky", "vampiric", "skittish")
