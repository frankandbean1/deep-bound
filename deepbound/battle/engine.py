"""The Battle class, assembled from one mixin per part of the engine."""
from .targeting import SUPPORT
from .combatant import Combatant
from .flow import FlowMixin
from .summoner import SummonerMixin
from .binding import BindingMixin
from .turns import TurnsMixin
from .techniques import TechniquesMixin
from .effects import EffectsMixin
from .rewards import RewardsMixin
from .ai import AIMixin
from .lair import LairMixin
from .death import DeathMixin
from .concentration import ConcentrationMixin
from .reactions import ReactionsMixin


class Battle(FlowMixin, SummonerMixin, BindingMixin, TurnsMixin, TechniquesMixin, EffectsMixin, RewardsMixin, AIMixin,
             LairMixin, DeathMixin, ConcentrationMixin, ReactionsMixin):
    """kind: 'wild', 'boss' or 'trainer'. double=True puts two monsters on each side."""

    def __init__(self, game, foes, kind="wild", trainer=None, ambush=False, double=False, band=False, first_strike=False):
        self.game = game
        self.band = bool(band) and len(foes) >= 2   # a war band: foes[0] leads, the rest step in as others fall
        self.band_name = ""         # what the band calls itself ("Gorolf's Raiders")
        self.player = game.player
        self.ui = game.ui
        self.kind = kind
        self.trainer = trainer      # dict(name, title, reward)
        self.foe_list = list(foes)
        self.double = bool(double) and len(self.foe_list) >= 2
        self.round = 0
        self.result = None
        self.log = []
        self.bait = 0
        self.flee_tries = 0
        self.participants = set()
        self.defeated = []          # monsters fainted on foe side
        self.bound = None
        self.gold_won = 0
        self.ambush = ambush
        self.conc = {}              # caster's uid -> the concentration spell it keeps up
        self.first_strike = first_strike      # True: your side acts first, with advantage; "foe": theirs
        self.martyr = {}
        self.linking = False
        self.last_vessel = None
        self.bound_all = []         # every monster bound this battle (a double battle can bind two)
        self.spread = 1.0
        from .. import modes as MD
        diff = MD.difficulty(self.player)
        self.dmg_taken = diff["dmg_taken"]      # difficulty: scales damage to your monsters
        self.diff_dc = diff["bind_dc"]
        self.oathbound = MD.no_bind(game)
        self.summoner_used = False  # double battles: one summoner action per round
        self.undo_name = ""         # double battles: the monster whose move "back" would re-choose
        self._ai = self._fi = 0     # which of your monsters is acting, and which foe the summoner targets
        self.taken = {}             # double battles: how many attacks are aimed at each combatant this round
        self.struck = set()         # (id(attacker), id(target)) for every hit this round, for Pack Tactics
        self.guards = {}            # id(combatant) -> the partner standing guard over it
        self.scattered = False      # a guardian's minions flee once it falls
        self.last_stand_used = False
        fl = game.floor if game.mode == "dungeon" else None
        self.blood_moon = bool(fl is not None and fl.has("blood_moon"))
        if self.blood_moon:
            self.FRENZY_ROUND = 6
        lead = self.player.first_healthy()
        p = self.player
        self.boost = dict(hit=p.perk("mon_hit"), ac=p.perk("mon_ac"), saves=p.perk("mon_saves"),
                          init=p.perk("mon_init"))
        pw = p.power()
        self.power_left = (1 + p.perk("power_uses")) if pw else 0
        self.glyph = 0              # Binding Glyph bonus to binding DC
        leads = [lead]
        if self.double:
            second = next((m for m in p.party if m.hp > 0 and m is not lead), None)
            if second is not None:
                leads.append(second)
        self.allies = [self.ally_combatant(m) for m in leads]
        self.foes = [Combatant(m, "foe") for m in self.foe_list[:2 if self.double else 1]]
        for m in leads:
            self.participants.add(m.uid)

    # the acting monster on your side, and the foe your summoner actions aim at
    @property
    def ally(self):
        return self.allies[min(self._ai, len(self.allies) - 1)]

    @ally.setter
    def ally(self, c):
        self.allies[min(self._ai, len(self.allies) - 1)] = c

    @property
    def foe(self):
        return self.foes[min(self._fi, len(self.foes) - 1)]

    @foe.setter
    def foe(self, c):
        self.foes[min(self._fi, len(self.foes) - 1)] = c

    def enemies(self, c):
        return self.foes if c.side == "ally" else self.allies

    def combatant_of(self, m):
        for c in self.allies + self.foes:
            if c.mon is m:
                return c
        return None

    def side_of(self, c):
        return self.allies if c.side == "ally" else self.foes

    def partners(self, c):
        """The monsters standing beside c (in a double battle, at most one)."""
        return [x for x in self.side_of(c) if x is not c and x.alive]

    def partner(self, c):
        ps = self.partners(c)
        return ps[0] if ps else None

    def is_partner(self, c, x):
        return x is not None and x is not c and x.alive and any(x is y for y in self.side_of(c))

    def target_ref(self, c):
        """A plain reference to a combatant, for an action: a foe index, or ("ally", index)."""
        for i, x in enumerate(self.foes):
            if x is c:
                return i
        for i, x in enumerate(self.allies):
            if x is c:
                return ("ally", i)
        return None

    def from_ref(self, ref):
        if ref is None:
            return None
        if isinstance(ref, (tuple, list)):
            return self.allies[ref[1]] if ref[1] < len(self.allies) else None
        return self.foes[ref]

    def tech_options(self, c):
        """Techniques c can pick this turn: its own with uses left, Help and Guard beside a partner, Struggle."""
        m = c.mon
        return [t for t in m.battle_techs() if m.has_uses(t)] + (list(SUPPORT) if self.double and self.partners(c) else []) + \
            ["struggle"]

    def on_field(self, m):
        return any(c.mon is m and c.alive for c in self.allies)

    def focus_alive_foe(self):
        """Point summoner actions at a foe that is still standing."""
        if not self.foe.alive:
            for i, c in enumerate(self.foes):
                if c.alive:
                    self._fi = i
                    return

    def reserve(self):
        """A rival's monsters that haven't been sent out yet, or a guardian's minions waiting to step in."""
        if (self.kind not in ("trainer", "boss") and not self.band) or self.scattered:
            return []
        out = [c.mon for c in self.foes]
        return [m for m in self.foe_list if m.hp > 0 and not any(m is x for x in out)]

    def is_guardian(self, m):
        return self.kind == "boss" and m is self.foe_list[0]

    def is_chief(self, m):
        """The guardian, or a war band's leader: when it falls, the rest break and run."""
        return (self.kind == "boss" or self.band) and m is self.foe_list[0]

    def scatter(self):
        """The guardian or band leader is down: the rest flee, and none come to replace them."""
        self.scattered = True
        for x in self.foes:
            if x.alive:
                x.gone = x.handled = True
                self.msg("With its %s fallen, %s flees into the dark!" % ("leader" if self.band else "master", x.name))
        left = [m for m in self.foe_list if m.hp > 0 and not any(m is c.mon for c in self.foes)]
        if self.band and left:
            self.msg("The rest of the band (%s) scatters before it can join the fight." % ", ".join(m.name for m in left))

    def ally_combatant(self, m):
        c = Combatant(m, "ally")
        c.boost = {k: v for k, v in self.boost.items() if v}
        return c
