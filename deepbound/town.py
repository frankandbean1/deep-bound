"""Lanternfall: the town above the Undervault."""
import random

from .core import RNG, ABILS, ABIL_NAMES, MAX_FLOOR, fmt_mod, strip_markup
from . import items as IT
from . import species as SP
from . import quests as QS
from . import modes as MD
from .traits import TRAITS

TW, TH = 64, 21


# what each building offers, shown under its sign
OFFERS = {"maren": "healing", "bram": "supplies", "wick": "vessels", "ysolde": "contracts", "hob": "inn, rumors",
          "thessaly": "ascension", "garrick": "gear", "ollo": "your monsters"}


class NPC:
    def __init__(self, nid, name, title, x, y, color):
        self.id, self.name, self.title = nid, name, title
        self.x, self.y, self.color = x, y, color


BUILDINGS = [
    # label, x, y, w, h, npc id, npc name, title, color
    ("SHRINE", 2, 2, 12, 5, "maren", "Sister Maren", "Shrine Keeper (healing)", "white"),
    ("PROVISIONS", 16, 2, 14, 5, "bram", "Bram", "Quartermaster (supplies)", "yellow"),
    ("VESSELWRIGHT", 32, 2, 14, 5, "wick", "Wick", "Vesselwright (binding vessels)", "cyan"),
    ("DELVERS GUILD", 48, 2, 15, 5, "ysolde", "Captain Ysolde", "Delvers' Guild (contracts)", "red"),
    ("LAST LANTERN", 2, 13, 14, 5, "hob", "Hob", "Innkeeper (rumors, save, downtime)", "yellow"),
    ("ARCANIST", 19, 13, 12, 5, "thessaly", "Thessaly", "Arcanist (ascension, rites)", "magenta"),
    ("HARNESS", 32, 13, 11, 5, "garrick", "Garrick", "Harnessmaker (monster gear)", "white"),
    ("MENAGERIE", 45, 13, 16, 5, "ollo", "Ollo", "Menagerie Keeper (vault & storage)", "green"),
]


class Town:
    def __init__(self, game):
        self.game = game
        rnd = random.Random(7)
        g = [["." for _ in range(TW)] for _ in range(TH)]
        for y in range(TH):
            for x in range(TW):
                if x in (0, TW - 1) or y in (0, TH - 1):
                    g[y][x] = "#"
                elif rnd.random() < 0.10:
                    g[y][x] = '"'
        self.npcs = []
        self.signs = set()          # the letters of the shop signs (not trees or doors)
        self.buildings = []         # (x, y, w, h, the person inside)
        for label, bx, by, bw, bh, nid, name, title, color in BUILDINGS:
            for y in range(by, by + bh):
                for x in range(bx, bx + bw):
                    edge_y = y in (by, by + bh - 1)
                    edge_x = x in (bx, bx + bw - 1)
                    g[y][x] = "+" if (edge_x and edge_y) else ("-" if edge_y else ("|" if edge_x else " "))
            mid = by + bh // 2
            lx = bx + (bw - len(label)) // 2
            for i, ch in enumerate(label):
                g[mid][lx + i] = ch
                self.signs.add((lx + i, mid))
            door = bx + bw // 2
            g[by + bh - 1][door] = "D"
            npc = NPC(nid, name, title, door, by + bh, color)
            self.npcs.append(npc)
            self.buildings.append((bx, by, bw, bh, npc))
        for x in range(1, TW - 1):
            g[9][x] = g[9][x] if g[9][x] not in ('"',) else "."
        # trees along the edge
        for x in range(1, TW - 1, 3):
            if g[1][x] in '."':
                g[1][x] = "T"
            if g[TH - 2][x] in '."':
                g[TH - 2][x] = "T"
        self.well = (33, 10)
        g[10][33] = ">"
        for (x, y) in ((32, 9), (34, 9), (32, 11), (34, 11)):
            g[y][x] = "o"
        g[9][33] = "="
        self.npcs.append(NPC("pell", "Old Pell", "Retired Binder (bestiary rewards)", 28, 10, "white"))
        self.npcs.append(NPC("tamsin", "Tamsin", "Monster-mad kid (judges potential)", 39, 11, "green"))
        self.npcs.append(NPC("brask", "Brask", "The Broken Shield (sellswords for hire)", 44, 10, "red"))
        self.npcs.append(NPC("mortimer", "Mortimer", "Necromancer (raises the fallen)", 60, 10, "magenta"))
        self.npcs.append(NPC("ione", "Ione", "Grafter (infusions from essences)", 18, 10, "cyan"))
        self.npcs.append(NPC("kel", "Master Kel", "Tutor (teaches techniques)", 52, 11, "yellow"))
        for (x, y) in ((18, 10), (52, 11)):
            g[y][x] = "."
        self.grid = g
        self.spawn = (33, 12)

    def walkable(self, x, y):
        if not (0 <= x < TW and 0 <= y < TH):
            return False
        return self.grid[y][x] in '."T>' and self.grid[y][x] != "T"

    def building_at(self, x, y):
        """The person who keeps the building at (x, y) (its walls, sign or door), or None."""
        for bx, by, bw, bh, npc in self.buildings:
            if bx <= x < bx + bw and by <= y < by + bh:
                return npc
        return None

    def npc_at(self, x, y):
        for n in self.npcs:
            if (n.x, n.y) == (x, y):
                return n
        return None

    def adjacent_npc(self):
        px, py = self.game.pos
        for n in self.npcs:
            if max(abs(n.x - px), abs(n.y - py)) <= 1:
                return n
        return None

    def try_move(self, dx, dy):
        g = self.game
        nx, ny = g.pos[0] + dx, g.pos[1] + dy
        n = self.npc_at(nx, ny)
        if n:
            self.talk(n)
            return True
        if not self.walkable(nx, ny):
            if 0 <= ny < TH and 0 <= nx < TW and self.grid[ny][nx] == "D":
                b = [n for n in self.npcs if n.x == nx and n.y == ny + 1]
                if b:
                    self.talk(b[0])
            return False
        g.pos = (nx, ny)
        if (nx, ny) == self.well:
            self.enter_well()
        return True

    def enter_well(self):
        g = self.game
        p = g.player
        start = 0
        while True:
            cids = [c for c in p.flags.get("challenges", []) if c in MD.CHALLENGES]
            date = MD.today()
            opts, acts = ["Floor 1 - %s" % SP.biome_for(1)[0]], [("floor", 1)]
            for w in sorted(p.waystones):
                if w + 1 <= MAX_FLOOR + 100:
                    name, _ = SP.biome_for(w + 1)
                    opts.append("Floor %d - %s (waystone)" % (w + 1, name))
                    acts.append(("floor", w + 1))
            best = MD.daily_best(p, date)
            opts.append("{cyan}Daily Delve{/} %s%s" % (date, "  (best %d)" % best if best is not None else ""))
            acts.append(("daily", date))
            opts.append("Challenges: %s" % ("{magenta}%s{/}" % MD.summary(cids) if cids else "none"))
            acts.append(("challenges", None))

            def desc(i):
                if i >= len(acts):
                    return _well_desc(g, None)
                kind, v = acts[i]
                if kind == "daily":
                    return _daily_desc(g, v)
                if kind == "challenges":
                    return _challenge_desc(cids)
                s = _well_desc(g, v, 2 if "surge" in cids else 0)
                if cids:
                    s += "\n{magenta}%s: +%d%% gold{/}" % (MD.summary(cids), int(100 * MD.gold_bonus(cids)))
                return s
            i = g.ui.choose("Descend into the Undervault - where do you start?", opts + ["Not yet"], desc=desc,
                            start=start)
            if i is None or i >= len(acts):
                g.pos = (g.pos[0], g.pos[1] + 1)
                return
            start = i
            kind, v = acts[i]
            if kind == "challenges":
                self.challenge_menu()
                continue
            if kind == "daily":
                if not g.ui.confirm("Take Pell's loaned monsters into today's Daily Delve? "
                                    "Your own party and items wait in town."):
                    continue
                g.start_run(1, daily=v)
                return
            g.start_run(v, challenges=cids)
            return

    def challenge_menu(self):
        g = self.game
        p = g.player
        i = 0
        while True:
            cids = [c for c in p.flags.get("challenges", []) if c in MD.CHALLENGES]
            opts = ["[%s] %s  {gray}+%d%% gold{/}" % ("x" if c in cids else " ", MD.CHALLENGES[c]["name"],
                                                     int(100 * MD.CHALLENGES[c]["bonus"]))
                    for c in MD.CHALLENGE_ORDER]
            i = g.ui.choose("Challenges for your runs (Enter toggles, Esc when done)", opts, start=i,
                            desc=lambda j: "%s\n\n%s" % (MD.CHALLENGES[MD.CHALLENGE_ORDER[j]]["desc"],
                                                          _challenge_desc(cids)))
            if i is None:
                return
            c = MD.CHALLENGE_ORDER[i]
            p.flags["challenges"] = [x for x in MD.CHALLENGE_ORDER if (x in cids) != (x == c)]

    def talk(self, n):
        getattr(self, "npc_" + n.id)(n)

    # ------------------------------------------------------------------ NPCs
    def npc_maren(self, n):
        g = self.game
        p = g.player
        hurt = [m for m in p.party + p.vault if m.hp < m.max_hp or any(
            m.uses.get(t, 0) < m.max_uses(t) for t in m.techs)]
        line = RNG.choice([
            "Light keep you, binder. Let me see to your companions.",
            "Another long night below? Come, rest them by the candles.",
            "Every creature that comes back up deserves a little kindness.",
        ])
        g.ui.dialog("Sister Maren", line)
        p.heal_all()
        g.ui.dialog("Sister Maren", "Your monsters are fully healed{}.".format(
            "" if hurt else " (they were already in fine shape)") +
            "\n\n{gray}The shrine heals your party and every monster in the Menagerie, free of charge.{/}")

    def npc_brask(self, n):
        """The Broken Shield: hire sellswords, pay a bonus, let one go."""
        from . import hiring as HR
        g = self.game
        p = g.player
        ui = g.ui
        ui.dialog("Brask", RNG.choice([
            "Swords for hire, binder. Honest ones, mostly. Pay them on time and they'll die for you.",
            "Every delver needs someone to stand in front of them. That's what the Broken Shield is for.",
            "Mind the wages. A sellsword who isn't paid remembers where the door is.",
        ]))
        while True:
            offers = HR.board(g)
            hired = HR.hirelings(p)
            bonus = HR.bonus_cost(p)
            opts = ["Hire a sellsword (%d on the board)" % len(offers),
                    "Pay your hired swords a bonus (%dg): +1 morale" % bonus if bonus else "{gray}Pay a bonus{/}",
                    "Let a hired sword go", "Leave"]
            k = ui.choose("The Broken Shield  -  Gold: %d" % p.gold, opts)
            if k is None or k == 3:
                return
            if k == 0:
                if not offers:
                    ui.dialog("Brask", "That's everyone for now. Come back after your next trip.")
                    continue
                rows = ["%-20s Lv %-2d %s" % (m.name, m.level, m.kind_name) for m in offers]

                def desc(i, offers=offers):
                    m = offers[i]
                    return "{yellow}%dg{/} to sign, then {yellow}%dg{/} a trip.\n\n%s" % (
                        HR.fee_for(m), HR.wage_for(m), ui.mon_brief(m))
                i = ui.choose("Sellswords for hire", rows, desc=desc)
                if i is None:
                    continue
                m = offers[i]
                from . import skills as SK
                acts = ["Hire %s for %dg, then %dg a trip" % (m.name, HR.fee_for(m), HR.wage_for(m))]
                if getattr(m, "haggle", None) is None:
                    acts.append("Haggle over the fee (%s)" % SK.label(g, "persuasion"))
                acts.append("Back")
                j = ui.choose("%s, Lv %d %s" % (m.full_name, m.level, m.kind_name), acts)
                if j is None or acts[j] == "Back":
                    continue
                if acts[j].startswith("Haggle"):
                    ok, note = HR.haggle(g, i)
                    m = HR.board(g)[i]
                    ui.dialog("Brask", ("\"Fine, fine. %d, and not a copper less.\" %s" if ok else
                                        "\"The price is the price, binder.\" %s") % (HR.fee_for(m), note))
                    if not ui.confirm("Hire %s for %dg, then %dg a trip?" % (m.name, HR.fee_for(m), HR.wage_for(m))):
                        continue
                got = HR.hire(g, i)
                if isinstance(got, str):
                    ui.dialog("Brask", got)
                else:
                    ui.dialog("Brask", "%s will fight for you. %s" % (
                        got.full_name, "Pay it on time." if got in p.party else "It's waiting in the Menagerie."))
            elif k == 1:
                if not bonus:
                    ui.dialog("Brask", "You've nobody on the payroll.")
                elif HR.pay_bonus(g):
                    ui.dialog("Brask", "Coin in the hand works wonders. Your hired swords are in better spirits.")
                else:
                    ui.dialog("Brask", "You can't afford that.")
            elif k == 2:
                if not hired:
                    ui.dialog("Brask", "You've nobody on the payroll.")
                    continue
                i = ui.choose("Let which one go?", ["%s (%dg a trip)" % (m.name, m.wage) for m in hired])
                if i is not None and ui.confirm("Let %s go? It leaves with its own arms." % hired[i].name):
                    HR.dismiss(g, hired[i])
                    ui.dialog("Brask", "No hard feelings. Mostly.")

    def npc_ione(self, n):
        """Ione the Grafter: works essences into a monster for a small permanent bonus (crafting.py)."""
        from . import crafting as CR
        g = self.game
        p = g.player
        ui = g.ui
        ui.dialog("Ione", RNG.choice([
            "Bring me what's left of the things you beat: a scale, a sliver of ichor, a pinch of grave dust. "
            "I'll work it into one of yours.",
            "Every creature has a little room for something more. Not much. I don't do miracles, binder.",
            "A dragon scale under the skin, a giant's marrow in the bones. They take it well, mostly.",
        ]))
        while True:
            have = CR.carried(p)
            ess = ", ".join("%s x%d" % (CR.ESSENCES[e]["name"], k) for e, k in sorted(have.items())) or "none"
            k = ui.choose("Ione's grafts  -  Gold: %d" % p.total_gold(), ["Infuse a monster", "Take an infusion out",
                                                                          "Leave"],
                          desc=lambda i: ("Your essences: %s.\n\nMinor infusions take 4 essences and 100 gold; major "
                                          "ones 8 essences and 300 gold, from level %d. A monster has 1 slot, 2 from "
                                          "level 8, 3 from level 15. Beaten monsters drop their kind's essence now "
                                          "and then; guardians always drop two." % (ess, CR.MAJOR_LEVEL)))
            if k is None or k == 2:
                return
            mons = p.party + p.vault
            if k == 1:
                mons = [m for m in mons if m.infusions]
                if not mons:
                    ui.dialog("Ione", "None of yours carry any of my work yet.")
                    continue
                j = ui.choose_monster("Take an infusion out of which monster?", mons)
                if j is None:
                    continue
                m = mons[j]
                i = ui.choose("Take out which? (the essences are lost)", [CR.INFUSIONS[x]["name"] for x in m.infusions],
                              desc=lambda i: CR.INFUSIONS[m.infusions[i]]["desc"])
                if i is not None and ui.confirm("Take the %s out of %s? The essences are lost." % (
                        CR.INFUSIONS[m.infusions[i]]["name"], m.name)):
                    CR.unweave(g, m, m.infusions[i])
                continue
            j = ui.choose_monster("Infuse which monster?", mons)
            if j is not None:
                infuse_menu(g, mons[j], gold=True)

    def npc_kel(self, n):
        """Master Kel, the tutor: teaches a technique beyond a monster's own list (crafting.py)."""
        from . import crafting as CR
        g = self.game
        p = g.player
        ui = g.ui
        ui.dialog("Master Kel", RNG.choice([
            "A wolf can learn a feint. A skeleton can learn to dodge. Everything can learn something.",
            "I teach what its kind already knows. Nothing more: I'm a tutor, not a wizard.",
            "Use a move often enough and it grows with you. Practise, then master.",
        ]))
        while True:
            mons = [m for m in p.party + p.vault if not m.dead]
            j = ui.choose_monster("Teach whom? (%dg)" % p.total_gold(), mons)
            if j is None:
                return
            m = mons[j]
            opts = CR.tutor_options(m)
            if not opts:
                ui.dialog("Master Kel", "Nothing I can teach %s yet. Bring it back when it's grown." % m.name)
                continue
            i = ui.choose_tech("Teach %s which technique? (cost by its level)" % m.name, [t for t, _ in opts], m,
                               prices=[CR.tutor_cost(lv) for _, lv in opts])
            if i is None:
                continue
            t, lv = opts[i]
            cost = CR.tutor_cost(lv)
            if not g.spend(cost):
                ui.dialog("Master Kel", "%d gold. Lessons aren't free." % cost)
                continue
            m.pending_learn.append(t)
            g.growth(m)
            if t in m.techs:
                ui.dialog("Master Kel", "There. It'll need practice, but it has it.")
            if not ui.confirm("Another lesson?"):
                return

    RITES = [("Rite of Cleansing - remove a flaw", 250), ("Rite of Reshaping - one trait for one of three", 300),
             ("Rite of Retraining - choose its ability score increases again", 150)]

    def rites(self):
        """Thessaly's rites for a monster's nature: precise, not a gamble."""
        from . import crafting as CR
        g = self.game
        p = g.player
        ui = g.ui
        while True:
            r = ui.choose("Rites of nature  -  Gold: %d" % p.total_gold(),
                          ["%s (%dg)" % x for x in self.RITES] + ["Back"],
                          desc=lambda r: [
                              "Take one flaw out of a monster (Clumsy, Cowardly...). The rest stay as they are.",
                              "Choose one of its traits (or an empty place, if it has fewer than two) and replace it "
                              "with one of three new traits you pick from. Never a flaw.",
                              "Take back every ability score increase it has had, and choose them again.", ""][r])
            if r is None or r == len(self.RITES):
                return
            name, cost = self.RITES[r]
            mons = [m for m in p.party + p.vault if not m.dead]
            if r == 0:
                mons = [m for m in mons if CR.flaws(m)]
                if not mons:
                    ui.dialog("Thessaly", "None of yours carry a flaw worth the chalk.")
                    continue
            if r == 2:
                mons = [m for m in mons if CR.asi_points(m)]
                if not mons:
                    ui.dialog("Thessaly", "None of yours has grown enough to retrain yet.")
                    continue
            k = ui.choose_monster("%s: which monster?" % name.split(" - ")[0], mons)
            if k is None:
                continue
            m = mons[k]
            if p.total_gold() < cost:
                ui.dialog("Thessaly", "%d gold. The rite eats silver." % cost)
                continue
            if r == 0:
                fl = CR.flaws(m)
                j = ui.choose("Remove which flaw?", [TRAITS[t]["name"] for t in fl],
                              desc=lambda j: TRAITS[fl[j]].get("desc", ""))
                if j is None:
                    continue
                g.spend(cost)
                m.traits.remove(fl[j])
                m.hp = min(m.hp, m.max_hp)
                ui.dialog("Thessaly", "The chalk smokes, and %s is free of %s." % (m.name, TRAITS[fl[j]]["name"]))
            elif r == 1:
                places = list(m.traits) + ([""] if len(m.traits) < 2 else [])
                j = ui.choose("Replace which?", [TRAITS[t]["name"] if t else "(an empty place)" for t in places],
                              desc=lambda j: TRAITS[places[j]].get("desc", "") if places[j] else
                              "It has room for another trait.")
                if j is None:
                    continue
                offer = CR.three_traits(m)
                q = ui.choose("Choose its new trait", [TRAITS[t]["name"] for t in offer],
                              desc=lambda q: TRAITS[offer[q]].get("desc", ""))
                if q is None:
                    continue
                g.spend(cost)
                if places[j]:
                    m.traits[m.traits.index(places[j])] = offer[q]
                else:
                    m.traits.append(offer[q])
                m.hp = min(m.hp, m.max_hp)
                ui.dialog("Thessaly", "There. %s now has: %s." % (m.name, ", ".join(TRAITS[t]["name"] for t in m.traits)))
            else:
                if not ui.confirm("Take back %s's ability score increases and choose them again (%dg)?" % (m.name, cost)):
                    continue
                g.spend(cost)
                n = CR.retrain_asi(m)
                ui.dialog("Thessaly", "Breathe out, little one. Now: %d increase%s to choose again." % (n, "" if n == 1 else "s"))
                g.growth(m)

    def npc_mortimer(self, n):
        """Mortimer, by the old graves: raises a dead humanoid as undead, for gold; sells Animate Dead."""
        from . import undeath as UD, modes as MD
        from .monster import Monster
        g = self.game
        p = g.player
        ui = g.ui
        ui.dialog("Mortimer", RNG.choice([
            "Death is a door, binder. I merely know where the hinges are.",
            "They come back hungry, and they come back angry. But they come back.",
            "Bring me the names of your fallen. People only: beasts don't remember enough to return.",
        ]))
        if not MD.nuzlocke(p):
            ui.dialog("Mortimer", "Your companions merely faint, I hear. How... quaint. Nothing for me to do here.")
            return
        while True:
            recs = UD.raisable_records(g)
            opts = ["Raise one of your fallen (%d)" % len(recs), "Buy an Animate Dead scroll (900g)", "Leave"]
            k = ui.choose("Mortimer, necromancer  -  Gold: %d" % p.gold, opts)
            if k is None or k == 2:
                return
            if k == 1:
                if g.spend(900):
                    p.add_item("animate_dead")
                    ui.dialog("Mortimer", "Read it over the body before the soul wanders too far. This trip, not "
                                          "the next.")
                else:
                    ui.dialog("Mortimer", "Nine hundred. The dead are patient; my creditors are not.")
                continue
            if not recs:
                ui.dialog("Mortimer", "None of your fallen were people. I can't raise what never had a mind.")
                continue
            mons = [Monster.from_dict(r["mon"]) for r in recs]
            j = ui.choose("Raise whom?", ["%s, Lv %d %s  -  %dg" % (m.full_name, m.level, m.kind_name, UD.cost(m))
                                          for m in mons],
                          desc=lambda j: "It will rise as a {magenta}%s{/}, keeping its name, its nature and "
                                         "half its bond. It will remember dying, and resent you for it." % (
                                             SP.get(UD.form_for(mons[j]))["name"]))
            if j is None:
                continue
            if not g.spend(UD.cost(mons[j])):
                ui.dialog("Mortimer", "Not enough. Death is free; returning from it is not.")
                continue
            m = UD.raise_dead(g, recs[j])
            ui.dialog("Mortimer", "The candles gutter. %s opens its eyes: a %s now, and it knows what you did."
                      % (m.full_name, m.kind_name))

    def npc_bram(self, n):
        g = self.game
        p = g.player
        g.ui.dialog("Bram", RNG.choice([
            "Draughts, salts, rations, rope - well, no rope. Rope's for amateurs.",
            "Buy two healing draughts. Then buy two more. Trust me.",
            "Back again? Good. Dead customers are bad for business.",
        ]))
        deep = max(p.waystones + [0])
        stock = [(i, IT.get(i)["price"]) for i, unlock in IT.SHOP_STOCK if deep >= unlock]
        shop(g, "Bram's Provisions", stock, sell=True)

    def npc_wick(self, n):
        g = self.game
        p = g.player
        g.ui.dialog("Wick", RNG.choice([
            "A vessel's only as good as the circle you draw round it. And the monster's mood. And luck.",
            "Wounds, sleep, bait. Stack the odds, then throw. That's the whole secret.",
            "The fancy ones? Waystones unlock my better kilns. Get deeper, I'll make better.",
        ]))
        deep = max(p.waystones + [0])
        stock = [(i, IT.get(i)["price"]) for i in IT.VESSEL_STOCK if deep >= IT.get(i).get("unlock", 0)]
        locked = [IT.name(i) for i in IT.VESSEL_STOCK if deep < IT.get(i).get("unlock", 0)]
        if locked:
            g.ui.log("{gray}Wick's locked kilns (attune deeper waystones): %s{/}" % ", ".join(locked))
        shop(g, "Wick's Vesselwright", stock, sell=False)

    def npc_garrick(self, n):
        g = self.game
        p = g.player
        g.ui.dialog("Garrick", RNG.choice([
            "Collars, charms, bracers - every critter fights better with something to wear.",
            "One piece each, mind. Stack two charms on a giant rat and it just chews them both.",
            "The good stuff - cloaks, periapts, brands that burn? That's guardian hoard. Bring me stories.",
            "Bring me any piece you've got - even hoard gear - and I'll reinforce it. Twice, if you go deep enough.",
            "Swords, mail, shields: anything with hands can carry them. Magic blades? Those you find, not buy.",
        ]))
        deep = max(p.waystones + [0])
        wares = IT.GEAR_STOCK + IT.ARMS
        stock = [(i, IT.get(i)["price"]) for i in wares if deep >= IT.get(i).get("unlock", 0)]
        locked = [i for i in wares if deep < IT.get(i).get("unlock", 0)]
        if locked:
            nxt = min(IT.get(i)["unlock"] for i in locked)
            g.ui.log("{gray}Garrick's back room holds %d more pieces; the next unlock with the floor %d waystone.{/}"
                     % (len(locked), nxt))
        while True:
            k = g.ui.choose("Garrick's Harnessry", ["Browse his wares", "Reinforce a piece of gear",
                                                    "Fit gear on your monsters", "Leave"])
            if k is None or k == 3:
                return
            if k == 0:
                shop(g, "Garrick's Harnessry", stock, sell=False)
            elif k == 1:
                reinforce_menu(g)
            else:
                g.ui.gear_menu()

    def npc_ysolde(self, n):
        g = self.game
        p = g.player
        ui = g.ui
        done = [q for q in p.quests if q["done"]]
        for q in done:
            QS.turn_in(g, q)
        while True:
            opts = ["Contract board (%d posted)" % len(p.offers),
                    "Active contracts (%d/%d)" % (len(p.quests), QS.MAX_ACTIVE),
                    "Recover lost monsters (%d lost)" % len(p.lost),
                    "Guild records", "Leave"]
            i = ui.choose("Delvers' Guild - Captain Ysolde", opts)
            if i is None or i == 4:
                return
            if i == 0:
                if not p.offers:
                    ui.dialog("Captain Ysolde", "Board's empty. Check back after your next delve.")
                    continue
                j = ui.choose("Contract board", [q["title"] + "  {yellow}%dg{/}" % q["reward_gold"] for q in p.offers],
                              desc=lambda j: _quest_desc(p.offers[j]))
                if j is None:
                    continue
                q = p.offers[j]
                if len(p.quests) >= QS.MAX_ACTIVE:
                    ui.dialog("Captain Ysolde", "You've got three contracts already. Finish one or drop one first.")
                elif ui.confirm("Accept '%s'?" % q["title"]):
                    QS.accept(g, q)
                    ui.dialog("Captain Ysolde", "It's yours. Don't die.")
            elif i == 1:
                if not p.quests:
                    ui.dialog("Captain Ysolde", "You've no contracts. The board's right there.")
                    continue
                j = ui.choose("Active contracts", ["%s  %s" % (q["title"], _qstatus(q)) for q in p.quests],
                              desc=lambda j: _quest_desc(p.quests[j]))
                if j is not None and ui.confirm("Abandon '%s'?" % p.quests[j]["title"]):
                    p.quests.pop(j)
            elif i == 2:
                self.recover_lost()
            elif i == 3:
                s = p.stats
                ui.dialog("Guild Records", "\n".join([
                    "Binder %s - Rank %d (%s)" % (p.name, p.rank(), p.rank_title()),
                    "Deepest floor reached: %d" % p.deepest,
                    "Waystones attuned: %s" % (", ".join(str(w) for w in p.waystones) or "none"),
                    "Guardians felled: %s" % (", ".join(str(b) for b in sorted(p.bosses)) or "none"),
                    "Runs: %d   Wipes: %d   Victories: %d" % (p.runs, p.wipes, p.victories),
                    "Monsters bound: %d   (Gleaming: %d)" % (s.get("bound", 0), s.get("gleam_bound", 0)),
                    "Monsters defeated: %d   Rival binders beaten: %d" % (s.get("defeated", 0), s.get("rivals", 0)),
                    "Bestiary: %d seen, %d bound of %d" % (p.seen_species(), p.bound_species(), len(SP.SPECIES)),
                    "Contracts completed: %d" % p.done_quests,
                ]))

    def recover_lost(self):
        g = self.game
        p = g.player
        ui = g.ui
        if not p.lost:
            ui.dialog("Captain Ysolde", "Nobody of yours is lost down there. Let's keep it that way.")
            return
        while p.lost:
            costs = [40 * m.level + (200 if m.gleaming else 0) for m in p.lost]
            j = ui.choose("Recovery crews (you have %d gold)" % p.gold,
                          ["%s Lv%d - %d gold" % (m.label(), m.level, c) for m, c in zip(p.lost, costs)] + ["Done"],
                          desc=lambda j: "Ysolde's crews will go down and fetch it. Pricey, but they always come back."
                          if j < len(p.lost) else "")
            if j is None or j >= len(p.lost):
                return
            if not g.spend(costs[j]):
                ui.dialog("Captain Ysolde", "That's not enough coin. Crews don't work for thanks.")
                continue
            m = p.lost.pop(j)
            m.restore()
            where = p.add_monster(m)
            ui.dialog("Captain Ysolde", "%s is back, a little dusty. It's in your %s." % (
                m.name, "party" if where == "party" else "Menagerie vault"))

    def npc_thessaly(self, n):
        g = self.game
        p = g.player
        ui = g.ui
        ui.dialog("Thessaly", RNG.choice([
            "Ascension is not growth. It is becoming. Some need time, some need a catalyst, some need both.",
            "Ah, a binder. Do you know what a Giant Rat becomes under moonlight? A moonstone, a full moon... no one believes me.",
            "Traits are the soul's handwriting. I can... smudge it, for a fee.",
        ]))
        while True:
            i = ui.choose("Thessaly's Arcanum (you have %d gold)" % p.gold,
                          ["Buy catalysts & tomes", "Rites of nature - remove a flaw, choose a trait, retrain scores",
                           "Awaken hidden ability (800g)", "Ascension lore", "Legendary sigils",
                           "Rite of Unlearning - retrain your talents (%dg)" % (100 * max(1, len(p.talents))),
                           "Leave"])
            if i is None or i == 6:
                return
            if i == 5:
                cost = 100 * max(1, len(p.talents))
                if not p.talents:
                    ui.dialog("Thessaly", "You have nothing to unlearn yet. Bind more kinds of monster; your "
                                          "rank will rise, and with it your craft.")
                elif p.gold < cost:
                    ui.dialog("Thessaly", "Forgetting is harder than learning. %d gold, please." % cost)
                elif ui.confirm("Forget all %d of your talents and choose again for %d gold?" % (len(p.talents), cost)):
                    p.gold -= cost
                    p.talents = []
                    ui.dialog("Thessaly", "Breathe out. Let it go. Now - who will you be this time?")
                    g.check_talents()
                continue
            if i == 4:
                stock = [(it, IT.get(it)["price"]) for it, lo in IT.SIGIL_STOCK if p.deepest >= lo]
                if not stock:
                    ui.dialog("Thessaly", "The old names only answer to those who have walked near them. "
                              "Reach floor 9 and come back to me.")
                    continue
                ui.dialog("Thessaly", "Every legendary has a true name. Carve it, speak it on the right floor, "
                          "and it will come. Whether you can hold it once it arrives... that part is yours.\n\n"
                          "{gray}Bring control techniques to strip its Legendary Resistance, wear it down, put it "
                          "to sleep, and throw your best vessel. The Binder's Lens will tell you the odds.{/}")
                shop(g, "Thessaly's Sigils", stock, sell=False)
                continue
            if i == 0:
                deep = max(p.waystones + [0])
                stock = [(it, IT.get(it)["price"]) for it, unlock in IT.CATALYST_STOCK if deep >= unlock]
                shop(g, "Thessaly's Arcanum", stock, sell=False)
            elif i == 1:
                self.rites()
            elif i == 2:
                k = ui.choose_monster("Awaken whose hidden ability?", p.party)
                if k is None:
                    continue
                m = p.party[k]
                from .traits import ability_name
                if m.ability == m.sp["hidden"]:
                    ui.dialog("Thessaly", "It's already awake.")
                    continue
                if p.gold < 800:
                    ui.dialog("Thessaly", "Eight hundred gold, binder. Hidden things are expensive to find.")
                    continue
                if ui.confirm("Replace %s's %s with its hidden ability, %s?" % (
                        m.name, ability_name(m.ability), ability_name(m.sp["hidden"]))):
                    g.spend(800)
                    m.ability = m.sp["hidden"]
                    ui.dialog("Thessaly", "There. %s has awakened %s." % (m.name, ability_name(m.ability)))
            elif i == 3:
                lines = []
                for sid in SP.ORDER:
                    s = SP.get(sid)
                    e = s["evo"]
                    if not e or not p.dex(sid)["seen"]:
                        continue
                    to = " or ".join(SP.get(t)["name"] if p.dex(t)["seen"] else "???"
                                     for t in [e["to"]] + list(e.get("alt", [])))
                    how = "level %d" % e["level"] if e.get("level") else IT.name(e["item"])
                    lines.append("%s -> %s (%s)" % (s["name"], to, how))
                ui.dialog("Ascension Lore", "\n".join(lines) if lines else
                          "Show me more monsters and I'll tell you what they become.")

    def npc_ollo(self, n):
        g = self.game
        ui = g.ui
        ui.dialog("Ollo", RNG.choice([
            "Welcome to the Menagerie! Mind the gelatinous cube, it's friendly. Mostly.",
            "Everyone in the vault's safe as houses, no matter what happens below.",
            "Swap 'em in, swap 'em out. A good party has answers to everything.",
        ]))
        ui.menagerie()

    def npc_hob(self, n):
        g = self.game
        ui = g.ui
        while True:
            from . import downtime as DT
            i = ui.choose("The Last Lantern", ["Listen for rumors", "Save your progress",
                                               "Spend downtime (%d days)" % DT.days(g), "Leave"])
            if i is None or i == 3:
                return
            if i == 2:
                DT.menu(g)
            elif i == 0:
                ui.dialog("Hob", RNG.choice(RUMORS))
            else:
                g.save()
                ui.dialog("Hob", "I've written it all in the ledger. Your story's safe with me.")

    def npc_pell(self, n):
        g = self.game
        p = g.player
        ui = g.ui
        b = p.bound_species()
        claimed = p.flags.setdefault("pell", [])
        gave = []
        for need, iid, qty in PELL_REWARDS:
            if b >= need and need not in claimed:
                claimed.append(need)
                p.add_item(iid, qty)
                gave.append("%s%s" % (IT.name(iid), " x%d" % qty if qty > 1 else ""))
        nxt = [need for need, _, _ in PELL_REWARDS if need not in claimed]
        msg = RNG.choice([
            "Back in my day we bound with string and spit. You've got it easy.",
            "Don't sleep on the weak ones. My first Pseudodragon put a red wyrmling to sleep for me.",
            "A wounded monster is half bound. A sleeping one is three-quarters. A wounded, sleeping one with bait in its belly? That's a friend.",
            "Gleaming ones... I've seen three in forty years. Lure incense helps. Patience helps more.",
            "Pay attention to damage types, binder. A crypt-thing laughs off poison but weeps at radiant light.",
        ])
        text = msg + "\n\nYou've bound {cyan}%d{/} kinds of monster." % b
        if gave:
            text += "\n{yellow}Pell rummages in his coat and gives you: %s{/}" % ", ".join(gave)
        if nxt:
            text += "\n{gray}Next reward at %d species bound.{/}" % nxt[0]
        ui.dialog("Old Pell", text)

    def npc_tamsin(self, n):
        g = self.game
        p = g.player
        ui = g.ui
        k = ui.choose_monster("Tamsin: 'Ooh! Which one do I get to look at?'", p.party)
        if k is None:
            ui.dialog("Tamsin", "Aww. Next time, okay?")
            return
        m = p.party[k]
        words = {-2: "kinda weak", -1: "a bit soft", 0: "pretty normal", 1: "nice!", 2: "really good!",
                 3: "AMAZING!"}
        best = max(ABILS, key=lambda a: m.apt[a])
        lines = ["%-12s %s" % (ABIL_NAMES[a], "{%s}%s{/} (%s)" % (
            "green" if m.apt[a] > 0 else ("gray" if m.apt[a] < 0 else "white"), words[m.apt[a]], fmt_mod(m.apt[a])))
            for a in ABILS]
        overall = {"S": "This one's a once-in-a-lifetime monster. Seriously!",
                   "A": "This one's REALLY special.", "B": "This one's got good blood.",
                   "C": "It's... fine! Totally fine!", "D": "Hmm. It tries hard, I bet.",
                   "F": "Um. It's got a good heart?"}[m.grade()]
        ui.dialog("Tamsin", "Okay okay okay, %s...\n\n%s\n\nIts best is %s! %s (Grade %s)" % (
            m.name, "\n".join(lines), ABIL_NAMES[best], overall, m.grade()))


PELL_REWARDS = [(3, "silver_vessel", 3), (5, "binders_lens", 1), (8, "lure_incense", 2), (12, "runed_vessel", 3),
                (16, "focus_elixir", 2), (20, "tincture_of_growth", 1), (25, "gleamcharm", 1),
                (32, "astral_vessel", 3), (40, "sovereign_seal", 1), (55, "phoenix_ash", 3)]

RUMORS = [
    "Thessaly carves sigils with the true names of legendaries. Speak one deep enough and the legend comes to you.",
    "Legendary Resistance runs out, you know. Make the big ones resist your sleep and holds before you throw a vessel.",
    "They say a Pseudodragon's sting can put even a drake to sleep. A sleeping monster is easy to bind.",
    "A Fire Beetle's glands light up the dark like a lantern. Cheaper than torches, and it doesn't go out.",
    "Saw a chest bite a man's arm off on floor three. Watch for chests that breathe.",
    "Rust monsters eat locks. And armor. And, once, my good spoon.",
    "Skeletons hate a good bonk. Bludgeoning, see? Their bones just shatter.",
    "Undead don't care about poison. Hit 'em with radiant light instead.",
    "A Giant Bat hears its way through the dark. Never get lost again.",
    "Old Pell swears a Shrieker Fungus planted in heartwood grows into something deadly. Everyone laughs at him.",
    "Lure incense draws out the rare ones. Costs a fortune, mind.",
    "There's a little dragon on the third floor no bigger than a cat. Cute thing. Stung me to sleep and ate my lunch.",
    "If a monster's charming its foe, bind it then. Or put it to sleep. Pell says sleep works best.",
    "Some binders sing to a monster before they seal it. Pell says a lullaby works better than a club.",
    "Corvin Ashgrave's been down there again. Mean as a hook horror, that one.",
    "Each waystone you touch lets you start deeper next time. And Wick bakes better vessels.",
    "Gleaming monsters shine different colors. Stronger, too. Worth more than this whole inn.",
    "Hit a regenerating thing with fire or acid. Stops the healing cold.",
    "Breath weapons need to recharge. Roll a 5 or 6 and the dragon's ready again.",
    "Monsters with high Charisma help you bind. Something about the presence in the circle.",
    "Legendary things shrug off your first binding seals. Bring a lot of vessels.",
    "The deeper you go, the meaner it gets. Floor twenty-five? Nobody's come back from there to tell.",
    "A Mimic looks like a chest until it doesn't. The real chests are worth the risk, mostly.",
    "Gold you carry down there? Lose it if you fall. Waystones and the stairs home keep it safe.",
]


def _well_desc(g, floor, bonus=0):
    if floor is None:
        return "Stay in Lanternfall a while longer."
    p = g.player
    name, _ = SP.biome_for(floor)
    lv = min(20, 1 + round((min(floor, 25) - 1) * 0.8) + bonus)
    party = ", ".join("%s Lv%d" % (m.name, m.level) for m in p.party)
    return "%s\nWild monsters around level %d.\nYour party: %s\nCarrying %d items." % (
        name, lv, party, sum(p.inv.values()))


def _challenge_desc(cids):
    s = ("Challenges make a run harder and pay more: the gold you bring home is raised by each one's "
         "bonus. They stay set for every run until you turn them off.")
    if cids:
        s += "\n\n{magenta}Now: %s (+%d%% gold){/}" % (MD.summary(cids), int(100 * MD.gold_bonus(cids)))
    return s


def _daily_desc(g, date):
    plan = MD.daily_plan(date)
    best = MD.daily_best(g.player, date)
    team = ", ".join(SP.get(s)["name"] for s in plan["team"])
    return ("The same floors for every binder today. Pell lends you three level %d monsters (%s) and a small "
            "kit. Your own party and items stay safe in town.\n\n"
            "Today's rule: %s\n\n"
            "Score: 100 per floor cleared, 25 per monster bound, 5 per monster defeated, 50 for getting home. "
            "Monsters you bind are yours to keep.%s" % (
                MD.DAILY_LEVEL, team,
                "{magenta}%s{/} - %s" % (MD.CHALLENGES[plan["challenge"]]["name"],
                                         MD.CHALLENGES[plan["challenge"]]["desc"]) if plan["challenge"] else "none",
                "\n\n{yellow}Your best today: %d{/}" % best if best is not None else ""))


def _qstatus(q):
    if q["done"]:
        return "{green}[DONE]{/}"
    if q["type"] == "rescue":
        return "{cyan}[found]{/}" if q.get("found") else "[searching]"
    return "[%d/%d]" % (q["have"], q["need"])


def _quest_desc(q):
    items = ", ".join(IT.name(i) for i in q["reward_items"])
    return "%s\n\nReward: %d gold%s" % (q["desc"], q["reward_gold"], (" + " + items) if items else "")


def shop(game, title, stock, sell=False):
    ui = game.ui
    p = game.player
    pct = p.perk("price_pct")
    stock = [(i, max(1, int(round(pr * (1 + pct / 100.0))))) for i, pr in stock]
    while True:
        opts = ["%-18s {yellow}%4dg{/}  {gray}x{/}%d" % (IT.name(i)[:18], pr, p.count(i)) for i, pr in stock]
        if sell:
            opts.append("{cyan}Sell items{/}")
        opts.append("{gray}Leave{/}")

        def detail(i):
            purse = "You have {yellow}%d gold{/}%s." % (p.gold, " (+%d carried)" % p.run_gold if p.run_gold else "")
            if i >= len(stock):
                return [purse, "", "Sell what you don't need for half its price." if sell and i == len(stock)
                        else "Back to the square."]
            iid, price = stock[i]
            it = IT.get(iid)
            afford = "" if p.gold + p.run_gold >= price else "  {red}(you can't afford it){/}"
            return [purse, "", "{yellow}%s{/}" % it["name"], "{yellow}%dg{/} each%s   {gray}you have %d{/}" % (
                price, afford, p.count(iid)), "", it["desc"], "", "{gray}Enter to buy.{/}"]
        i = ui.pick("%s  {yellow}%dg{/}" % (title, p.gold), opts, detail,
                    hint="{yellow}Enter{/} buy   {yellow}Esc{/} leave")
        if i is None or i == len(opts) - 1:
            return
        if sell and i == len(stock):
            sell_menu(game)
            continue
        iid, price = stock[i]
        q = ui.choose("Buy how many %s? (%dg each)" % (IT.name(iid), price),
                      ["1  (%dg)" % price, "3  (%dg)" % (price * 3), "5  (%dg)" % (price * 5),
                       "10 (%dg)" % (price * 10)])
        if q is None:
            continue
        n = [1, 3, 5, 10][q]
        if not game.spend(price * n):
            ui.dialog(title, "You can't afford that.")
            continue
        p.add_item(iid, n)
        ui.log("Bought %d x %s." % (n, IT.name(iid)))


def reinforceable(game):
    """Every piece of gear you could have reinforced: (owner or None for the pack, item id)."""
    p = game.player
    out = [(None, i) for i in sorted(p.inv, key=IT.name) if IT.get(i)["kind"] == "gear"]
    out += [(m, m.gear) for m in p.party + p.vault if m.gear]
    return out


def reinforce(game, owner, iid):
    """Pay Garrick to reinforce one piece (worn by `owner`, or from the pack). Returns a reason it
    can't be done, or None once it is."""
    p = game.player
    nxt = IT.reinforced_id(iid)
    if nxt is None:
        return "That piece can't take any more work."
    step = IT.split(nxt)[1]
    if max(p.waystones + [0]) < IT.PLUS_UNLOCK[step]:
        return "Garrick needs better stock for +%d work. (Attune the floor %d waystone.)" % (step, IT.PLUS_UNLOCK[step])
    cost = IT.reinforce_cost(iid)
    if not game.spend(cost):
        return "You can't afford that (%dg)." % cost
    if owner is None:
        p.take_item(iid)
        p.add_item(nxt)
    else:
        owner.gear = nxt
        owner.hp = min(owner.hp, owner.max_hp)
    game.ui.log("Garrick hammers and stitches: {cyan}%s{/}%s." % (
        IT.name(nxt), (" for %s" % owner.label()) if owner is not None else ""))
    return None


def reinforce_menu(game):
    ui = game.ui
    p = game.player
    while True:
        pieces = reinforceable(game)
        if not pieces:
            ui.dialog("Garrick", "Bring me something to work on - a collar, a charm, anything you've fitted.")
            return
        labels = []
        for owner, iid in pieces:
            nxt = IT.reinforced_id(iid)
            where = owner.name if owner is not None else "pack"
            labels.append("%-22s %-10s %s" % (IT.name(iid), where, ("{yellow}%dg{/}" % IT.reinforce_cost(iid))
                                                                   if nxt else "{gray}max{/}"))

        def desc(k):
            owner, iid = pieces[k]
            nxt = IT.reinforced_id(iid)
            s = IT.get(iid)["desc"]
            if nxt:
                step = IT.split(nxt)[1]
                s += "\n\n{cyan}%s{/}: %s" % (IT.name(nxt), IT.get(nxt)["desc"])
                if max(p.waystones + [0]) < IT.PLUS_UNLOCK[step]:
                    s += "\n{gray}(Needs the floor %d waystone.){/}" % IT.PLUS_UNLOCK[step]
            return s
        k = ui.choose("Reinforce which piece?  -  Gold: %d%s" % (p.gold, (" (+%d carried)" % p.run_gold)
                                                                if p.run_gold else ""), labels, desc=desc)
        if k is None:
            return
        owner, iid = pieces[k]
        if IT.reinforced_id(iid) and not ui.confirm("Reinforce the %s for %dg?" % (IT.name(iid), IT.reinforce_cost(iid))):
            continue
        why = reinforce(game, owner, iid)
        if why:
            ui.dialog("Garrick", why)


def sell_menu(game):
    ui = game.ui
    p = game.player
    while True:
        inv = [(i, c) for i, c in sorted(p.inv.items()) if IT.get(i)["price"] > 0]
        if not inv:
            ui.dialog("Shop", "You have nothing to sell.")
            return
        opts = ["%-20s x%-3d sells for {yellow}%dg{/}" % (IT.name(i), c, IT.get(i)["price"] // 2) for i, c in inv]
        j = ui.choose("Sell what?", opts + ["Done"])
        if j is None or j >= len(inv):
            return
        iid = inv[j][0]
        p.take_item(iid)
        if game.mode == "dungeon":
            p.run_gold += IT.get(iid)["price"] // 2
        else:
            p.gold += IT.get(iid)["price"] // 2
        ui.log("Sold %s." % IT.name(iid))


def infuse_menu(game, m, gold=True):
    """Pick an infusion for m (in town, or at camp with gold=False). True if one was made."""
    from . import crafting as CR
    g = game
    p = g.player
    ui = g.ui
    opts = CR.infusion_options(m, p)
    opts.sort(key=lambda o: (o[1] is not None, CR.INFUSIONS[o[0]]["essence"], CR.INFUSIONS[o[0]]["tier"]))

    def label(o):
        inf = CR.INFUSIONS[o[0]]
        n, cost = CR.INFUSION_COST[inf["tier"]]
        head = "%s {gray}(%s, %d %s%s){/}" % (inf["name"], "major" if inf["tier"] == 2 else "minor", n,
                                             CR.ESSENCES[inf["essence"]]["name"], ", %dg" % cost if gold else "")
        return head if o[1] is None else "{gray}%s{/}" % strip_markup(head)

    def desc(i):
        iid, why = opts[i]
        inf = CR.INFUSIONS[iid]
        return "%s\n\n%s\n\n{gray}%s has %d of %d slots used: %s.{/}" % (
            inf["desc"], "{green}Ready.{/}" if why is None else "{red}Can't yet: %s.{/}" % why, m.name,
            len(m.infusions), CR.slots(m), ", ".join(CR.INFUSIONS[x]["name"] for x in m.infusions) or "none")
    while True:
        i = ui.choose("Infuse %s" % m.name, [label(o) for o in opts] + ["Back"],
                      desc=lambda i: desc(i) if i < len(opts) else "")
        if i is None or i == len(opts):
            return False
        iid, why = opts[i]
        if why:
            ui.dialog("Ione" if gold else "Camp", "Not yet: %s." % why)
            continue
        n, cost = CR.INFUSION_COST[CR.INFUSIONS[iid]["tier"]]
        if gold and p.total_gold() < cost:
            ui.dialog("Ione", "That's %d gold for my time." % cost)
            continue
        if CR.infuse(g, m, iid, gold=gold):
            return True
