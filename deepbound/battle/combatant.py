"""One monster on the field: its conditions, temporary HP and per-battle state."""
from ..conditions import CONDITIONS
from .. import abilities as AB


class Combatant:
    def __init__(self, mon, side):
        self.mon = mon
        self.side = side            # 'ally' or 'foe'
        self.st = {}                # status name -> dict(t, dc, save, val)
        self.temp_hp = 0
        self.init = 0
        self.ac_pen = 0
        self.legres = mon.legres
        self.last_tech = None
        self.took_fire_acid = False
        self.last_dtype = None
        self.turns = 0
        self.blink_broken = False
        self.relentless_used = False
        self.overclocked = False
        self.charged = False
        self.ambush = False
        self.reacted = False        # its reaction (Shield, Parry) this round
        self.stench_immune = False
        self.entered_round = 0
        self.handled = False
        self.mirror_used = False
        self.adapt = None
        self.hoard = 0
        self.cloak_hit = False      # Displacer Cloak: broken until its next turn
        self.periapt_used = False
        self.rallied = False        # bond perks, once per battle
        self.steadfast_used = False
        self.boost = {}             # the summoner's bonuses to its own monsters: hit, ac, saves, init
        self.gone = False           # left the field without fainting (bound or fled, in a double battle)
        self.facing = None          # the opponent it last targeted (double battles)
        self.last_hit_by = None
        self.used = set()           # once-per-battle abilities already spent (Shapechanger, Relentless...)
        self.ma_round = -1          # Martial Advantage: the round it last added its extra damage

    @property
    def name(self):
        return self.mon.label()

    @property
    def alive(self):
        return self.mon.hp > 0 and not self.gone

    def has(self, s):
        return s in self.st

    def ac(self):
        m = self.mon
        a = m.ac - self.ac_pen + self.hoard + self.boost.get("ac", 0)
        if self.has("shielded"):
            a += 5
        if self.has("warded"):
            a += 2
        if self.has("guarding"):
            a += 2
        if self.has("hasted"):
            a += 2
        if self.has("slowed"):
            a -= 2
        if self.has("barkskin"):
            a = max(a, 16)
        if m.hp * 2 < m.max_hp:
            a += AB.of(m).bloodied_ac or (2 if m.trait_flag("cowardly") else 0)
        return a

    def bad_conditions(self):
        return [s for s in self.st if CONDITIONS.get(s, {}).get("bad")]


# techniques that act on the user rather than a foe, and save techniques that sweep every foe
