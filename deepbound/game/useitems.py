"""Using items on the map, and gear."""
from ..core import RNG
from .. import species as SP
from .. import items as IT
from .. import techniques as TQ
from .. import dungeon as DG


class ItemsMixin:
    # ================================================================ items
    def apply_item(self, m, iid, combatant=None, log=None):
        log = log or self.ui.log
        it = IT.get(iid)
        k = it["kind"]
        if k == "heal":
            if m.hp <= 0:
                log("It has no effect on a fainted monster.")
                return False
            amt = it["amount"]
            if m.trait_flag("gluttonous"):
                amt = int(amt * 1.5)
            amt = int(amt * (1 + self.player.perk("heal_pct") / 100.0))
            if combatant is not None and combatant.has("withered"):
                log("%s is withered and can't heal!" % m.label())
                return True
            before = m.hp
            m.hp = min(m.max_hp, m.hp + amt)
            log("%s recovers {green}%d HP{/}." % (m.label(), m.hp - before))
            if combatant is None and m.hp > before and m.personality == "gentle" and m in self.player.party:
                self.bond_gain(m, 1)
                if before * 2 < m.max_hp:           # (tended when it really needed it)
                    self.inspire(m)
        elif k == "revive":
            if m.dead:
                log("%s is dead. No feather can bring it back." % m.label())
                return False
            if m.hp > 0:
                log("%s isn't fainted." % m.label())
                return False
            m.hp = max(1, m.max_hp * it["pct"] // 100)
            m.reset_death()
            log("%s is revived with {green}%d HP{/}!" % (m.label(), m.hp))
        elif k == "cure":
            if combatant is None:
                log("Nothing to cure.")
                return True
            cures = it["cures"]
            from ..conditions import CONDITIONS
            removed = [c for c in list(combatant.st) if (c in cures or ("*" in cures and CONDITIONS[c]["bad"]))]
            for c in removed:
                combatant.st.pop(c, None)
            log("%s is cured%s." % (m.label(), (" of " + ", ".join(removed)) if removed else " (nothing to cure)"))
        elif k == "restore":
            m.restore_uses()
            log("%s's techniques are fully restored." % m.label())
        return True

    def use_sigil(self, iid, it):
        sid = it["summons"]
        name = SP.get(sid)["name"]
        if self.mode != "dungeon":
            self.ui.log("The sigil is cold here. Speak it in the depths.")
            return False
        if self.floor_no < it["min_floor"]:
            self.ui.log("The sigil stays cold. %s dwells on floor %d or deeper." % (name, it["min_floor"]))
            return False
        f = self.floor
        if any(e.kind == "monster" and e.mon.sid == sid for e in f.entities):
            self.ui.log("%s is already on this floor." % name)
            return False
        far = [r for r in f.rooms if r is not f.room_of(*self.pos)] or f.rooms
        spot = None
        for _ in range(20):
            spot = f.free_spot(RNG.choice(far))
            if spot and spot not in f.visible:
                break
        if not spot:
            self.ui.log("The sigil flickers, but finds no room for %s here." % name)
            return False
        self.player.take_item(iid)
        mon = DG.generate(sid, DG.wild_level(self.floor_no, "Legendary"), gleam_odds=self.gleam_odds())
        e = DG.monster_entity(mon, *spot)
        e.data.update(still=True, beacon=True, called=True)
        f.entities.append(e)
        f.explored[spot[1]][spot[0]] = True
        self.ui.dialog("The Sigil Answers", "You speak the true name carved on the sigil.\n\n"
                       "Far off, something vast turns toward you. {magenta}%s{/} has come, and waits for you "
                       "(marked on your map)." % name)
        return True

    def use_field_item(self, iid, target=None):
        """Use an item from the inventory outside battle. Returns True if consumed."""
        p = self.player
        it = IT.get(iid)
        k = it["kind"]
        if k in ("vessel", "bait", "battle", "cure") or it["use"] == "battle":
            self.ui.log("That can only be used in battle.")
            return False
        if iid == "trail_rations":
            for m in p.party:
                if m.hp > 0:
                    m.hp = min(m.max_hp, m.hp + it["amount"])
            p.take_item(iid)
            self.ui.log("The party shares trail rations. {green}+10 HP each.{/}")
            return True
        if iid == "recall_scroll":
            if self.mode != "dungeon":
                self.ui.log("You're already in town.")
                return False
            p.take_item(iid)
            self.ui.log("The scroll crumbles to light...")
            self.return_to_town("safe")
            return True
        if iid == "animate_dead":
            from .. import undeath as UD
            from ..monster import Monster
            recs = UD.raisable_records(self, this_trip=True)
            if self.mode != "dungeon" or not recs:
                self.ui.log("There's no fallen humanoid from this trip to read it over.")
                return False
            mons = [Monster.from_dict(r["mon"]) for r in recs]
            j = self.ui.choose("Raise whom?", ["%s, Lv %d %s" % (m.full_name, m.level, m.kind_name) for m in mons])
            if j is None:
                return False
            p.take_item(iid)
            m = UD.raise_dead(self, recs[j])
            self.ui.log("{magenta}The scroll burns black. %s rises, a %s now, and it remembers.{/}" % (
                m.full_name, m.kind_name))
            return True
        if iid == "torch":
            if self.mode != "dungeon":
                return False
            p.take_item(iid)
            self.floor.torch = True
            self.update_fov()
            self.ui.log("You light a torch. The shadows retreat.")
            return True
        if k == "sigil":
            return self.use_sigil(iid, it)
        if IT.wearable(iid):
            return target is not None and self.equip(target, iid)
        if k == "geas":
            if target is None:
                return False
            if target.geas or target.sworn:
                self.ui.log("%s needs no Geas." % target.label())
                return False
            p.take_item(iid)
            target.geas, target.resentful, target.warned = True, False, False
            self.ui.log("The Geas settles on %s like a chain of light. It will not leave you." % target.label())
            return True
        if iid in ("lure_incense", "ward_chalk"):
            if self.mode != "dungeon":
                self.ui.log("Save that for the dungeon.")
                return False
            p.take_item(iid)
            self.run["lure" if iid == "lure_incense" else "ward"] = 150
            self.ui.log("You light the incense. Rare things stir in the dark..." if iid == "lure_incense"
                        else "You draw warding circles. Weaker monsters will keep their distance.")
            return True
        if target is None:
            return False
        m = target
        if k in ("heal", "revive", "restore"):
            if self.apply_item(m, iid):
                p.take_item(iid)
                return True
            return False
        if k == "catalyst":
            evo = m.sp["evo"]
            if evo and evo.get("item") == iid:
                p.take_item(iid)
                self.do_evolve(m, evo["to"])
                return True
            self.ui.log("The %s has no effect on %s." % (it["name"], m.label()))
            return False
        if k == "growth":
            if m.level >= 20:
                self.ui.log("%s is already at its peak." % m.label())
                return False
            p.take_item(iid)
            need = m.xp_needed() - m.xp
            ev = m.gain_xp(need)
            self.ui.log("%s grew to level %d!" % (m.label(), m.level))
            for e in ev:
                if e[0] == "learned":
                    self.ui.log("%s learned {cyan}%s{/}!" % (m.label(), TQ.get(e[1]).name))
            self.growth(m)
            return True
        if k == "tome":
            opts = [t for t in m.learnable_upto() + m.sp["wild"] if t not in m.techs]
            opts = list(dict.fromkeys(opts))
            if not opts:
                self.ui.log("%s has nothing to relearn." % m.label())
                return False
            i = self.ui.choose_tech("Teach %s which technique?" % m.name, opts, m)
            if i is None:
                return False
            p.take_item(iid)
            m.pending_learn.append(opts[i])
            self.growth(m)
            return True
        return False

    # ================================================================ one key: heal the party
    PARTY_DRAUGHTS = ("healing_draught", "greater_draught", "superior_draught")   # (Supreme Draughts are kept back)

    def heal_party(self):
        """Top up every hurt (not fainted) party member with the fewest draughts that will do it, without
        spending a big draught on a scratch. Returns [(monster, [items used])]."""
        p = self.player
        boost = 1 + p.perk("heal_pct") / 100.0
        done = []
        for m in sorted([x for x in p.party if 0 < x.hp < x.max_hp], key=lambda x: x.hp / x.max_hp):
            used = []
            while m.hp < m.max_hp:
                missing = m.max_hp - m.hp
                have = [(int(IT.get(i)["amount"] * boost * (1.5 if m.trait_flag("gluttonous") else 1)), i)
                        for i in self.PARTY_DRAUGHTS if p.count(i)]
                if not have:
                    break
                enough = sorted(a for a in have if a[0] >= missing)
                amt, iid = enough[0] if enough else max(have)
                if missing < min(have)[0] // 2:
                    break                       # (a scratch: not worth a draught)
                p.take_item(iid)
                self.apply_item(m, iid, log=lambda *_: None)
                used.append(iid)
            if used:
                done.append((m, used))
        for m, used in done:
            self.ui.log("%s drinks %s {gray}(HP %d/%d){/}." % (
                m.label(), ", ".join("%dx %s" % (used.count(i), IT.name(i)) for i in dict.fromkeys(used)),
                m.hp, m.max_hp))
        if not done:
            self.ui.log("{gray}Nobody needs a draught (or you have none left).{/}")
        return done
