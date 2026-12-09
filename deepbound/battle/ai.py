"""How monsters choose techniques and targets."""
from ..core import RNG, avg_dice
from ..conditions import CONDITIONS, INCAP
from .. import techniques as TQ


class AIMixin:
    # ------------------------------------------------------------------ AI
    def ai_choose(self, me, foe):
        """Pick a technique id for 'me' against 'foe'."""
        m = me.mon
        best, best_s = None, -1e9
        options = [t for t in m.battle_techs() if m.has_uses(t)] + ["struggle"]
        for tid in options:
            t = TQ.get(tid)
            if me.has("goaded") and not t.damaging:
                continue
            s = self.score_tech(me, foe, t) * (0.8 + 0.4 * RNG.random())
            if tid == "struggle":
                s = min(s, 0.5)
            if s > best_s:
                best, best_s = tid, s
        return best or options[0]

    HELP_WORTH = 0.3        # Help is worth this share of the partner's best attack

    def score_support(self, me, pa, t):
        """How much Help or Guard is worth to the AI, on the same scale as score_tech."""
        if pa is None or any(pa.has(c) for c in INCAP):
            return -5
        if "help" in t.flags:
            if pa.has("helped"):
                return -5
            best = 0.0
            for x in pa.mon.techs:
                tq = TQ.get(x)
                if tq.damaging and pa.mon.has_uses(x):
                    for e in self.enemies(pa):
                        if e.alive:
                            best = max(best, self.score_tech(pa, e, tq))
            return self.HELP_WORTH * best
        m, pm = me.mon, pa.mon
        if (self.guards.get(id(pa)) is me and me.has("guarding")) or pm.hp >= pm.max_hp * 0.3 \
                or m.hp < m.max_hp * 0.6:
            return -5
        return 4 + pm.max_hp * 0.25

    def score_tech(self, me, foe, t, ally=None):
        """How much technique t is worth to `me` against `foe`, roughly in expected damage. `ally` is who a
        heal would land on (yourself unless it's your partner)."""
        m, fm = me.mon, foe.mon
        t = m.armed(t)              # weapon techniques hit as hard as the weapon it holds
        rc = ally or me             # the recipient of a heal
        rm = rc.mon
        val = 0.0
        if t.kind in ("attack", "auto") or (t.kind == "save" and t.dice) or "eye_ray" in t.flags or "prismatic" in t.flags:
            dice = t.dice or "2d8"
            avg = avg_dice(dice, m.tier) * t.hits
            dtype = t.dtype
            if "chromatic" in t.flags:
                dtype = self.best_dtype(foe, ["acid", "cold", "fire", "lightning", "poison", "thunder"])
            if t.kind == "attack":
                avg += m.tmod(t) * t.hits
                if t.extra:
                    avg += avg_dice(t.extra[0], m.tier) * t.hits
                need = foe.ac() - self.attack_bonus(me, t)
                p = max(0.05, min(0.95, (21 - need) / 20.0))
                if "autohit_if_blur" in t.flags and me.has("blurred"):
                    p = 1.0
                adv = self.attack_adv(me, foe, t)
                if adv > 0:
                    p = 1 - (1 - p) ** 2
                elif adv < 0:
                    p = p * p
                avg *= p
            elif t.kind == "save":
                dc = self.dc_for(m, t)
                ps = max(0.05, min(0.95, (21 - (dc - fm.save_bonus(t.save))) / 20.0))
                avg *= (1 - ps) + (ps * 0.5 if t.half else 0)
            if dtype in fm.immunes:
                avg = 0
            elif dtype in fm.resists:
                avg *= 0.5
            elif dtype in fm.vulns:
                avg *= 2
            val += min(avg, fm.hp + 5)
            if avg >= fm.hp:
                val += 15
        if t.cond and t.kind in ("save", "attack") and t.cond not in fm.cond_immunes and not foe.has(t.cond):
            w = {"asleep": 0.5, "paralyzed": 0.55, "stunned": 0.45, "dazed": 0.45, "restrained": 0.25,
                 "charmed": 0.3, "frightened": 0.2, "blinded": 0.25, "poisoned": 0.2, "prone": 0.1,
                 "outlined": 0.2, "confused": 0.3, "burning": 0.15, "slowed": 0.1, "goaded": 0.1,
                 "baned": 0.12, "petrified": 0.6, "withered": 0.05, "distracted": 0.05, "marked": 0.05,
                 "weakened": 0.1}.get(t.cond, 0.1)
            pv = t.chance if t.kind == "attack" else 0.55
            val += fm.max_hp * w * pv * (0.6 if t.dice else 1.0)
        if t.kind == "curse" and not foe.has(t.cond):
            val += m.level * 1.5 + 4
        if t.kind == "buff":
            if me.has(t.cond):
                val = -5
            elif t.cond in ("shielded", "dodging"):
                val = 2 + (6 if m.hp < m.max_hp * 0.5 else 0)
            else:
                val = m.level * 1.5 + 5 if self.round <= 3 else m.level * 0.5
        if t.kind in ("heal", "temphp") or "second_wind" in t.flags or "hibernate" in t.flags:
            missing = rm.max_hp - rm.hp
            if rm.hp < rm.max_hp * 0.45:
                val = min(missing, avg_dice(t.dice or "1d8", m.tier) + m.level) * 1.3 + 5
                if "hibernate" in t.flags:
                    val = missing * 0.6
            else:
                val = -5
        if "sleep_pool" in t.flags:
            if fm.hp <= avg_dice("5d8", m.tier) and not foe.has("asleep") and "asleep" not in fm.cond_immunes:
                val = fm.max_hp * 0.5
            else:
                val = 0
        if "pwstun" in t.flags:
            val = fm.max_hp * 0.5 if fm.hp < fm.max_hp * 0.4 and not foe.has("stunned") else -1
        if "mimic" in t.flags:
            val = 8 if foe.last_tech and foe.last_tech not in ("mimic", "struggle") else -5
        if "explode" in t.flags:
            if m.hp > m.max_hp * 0.3:
                val *= 0.2
        if "unholy_only" in t.flags and fm.ctype not in ("Undead", "Fiend"):
            val *= 0.6
        if "dream_eat" in t.flags and (foe.has("asleep") or foe.has("dazed")):
            val *= 4
        if "lay_hands" in t.flags or "purify" in t.flags:
            bad = len(rc.bad_conditions())
            missing = rm.max_hp - rm.hp
            heal = 4 * m.level if "lay_hands" in t.flags else avg_dice("1d4", m.tier)
            val = bad * (m.level + 4) + (min(missing, heal) if rm.hp < rm.max_hp * 0.5 else 0) - \
                (5 if not bad and rm.hp >= rm.max_hp * 0.5 else 0)
        if "dispel" in t.flags:
            good = [k for k in foe.st if not CONDITIONS[k]["bad"]]
            val = len(good) * (m.level + 4) + foe.temp_hp - (5 if not good and not foe.temp_hp else 0)
        if "mitosis" in t.flags:
            val = m.hp * 0.4 if me.temp_hp == 0 and m.hp > m.max_hp * 0.3 else -5
        if "siphon" in t.flags:
            left = sum(fm.uses.get(x, 0) for x in fm.techs if TQ.get(x).uses or TQ.get(x).recharge)
            val = 4 + m.level * 0.5 if left else -5
        if "soul_swap" in t.flags:
            gap = fm.hp / max(1, fm.max_hp) - m.hp / max(1, m.max_hp)
            val = gap * (fm.max_hp + m.max_hp) * 0.5 if gap > 0.3 else -5
        if "timeshift" in t.flags:
            val = -5 if me.has("hasted") else m.level * 1.5 + 6
        if t.uses and me.side == "ally":
            val *= 0.95
        return val
