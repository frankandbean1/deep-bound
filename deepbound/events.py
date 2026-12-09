"""Things that happen in the dungeon: NPCs, shrines, fountains, cages, waystones."""
from .core import RNG, d20, chance
from . import items as IT
from . import dungeon as DG
from . import quests as QS
from .battle import Battle


def npc(game, e):
    kind = e.data["npc"]
    {"peddler": peddler, "hermit": hermit, "wounded": wounded, "sphinx": sphinx,
     "rival": rival, "lost": lost, "adventurer": adventurer, "prisoners": prisoners, "ritual": ritual,
     "lair": lair, "trader": trader, "champion": champion, "slavers": slavers, "rift": rift}[kind](game, e)


def peddler(game, e):
    from .town import shop
    ui = game.ui
    ui.dialog("Pip the Peddler", RNG.choice([
        "Psst! Binder! Pip's got wares. Fair prices. Well. Prices.",
        "You look like someone who needs a vessel and doesn't want to walk back up. Pip understands.",
        "Pip takes run-gold or Guild notes. Pip is very modern.",
    ]))
    stock = [(i, int(IT.get(i)["price"] * 1.3) or 50) for i in e.data["stock"]]
    shop(game, "Pip's Pack", stock, sell=True)


def hermit(game, e):
    ui = game.ui
    if e.data.get("used"):
        ui.dialog("Hermit Ezra", "The fire's burned low, friend. Move along, and mind the dark.")
        return
    if ui.confirm("Hermit Ezra offers you a seat by his campfire. Rest a while? (Heals your party)"):
        for m in game.player.party:
            m.restore()
        e.data["used"] = True
        ui.dialog("Hermit Ezra", "There now. Even monsters need a warm fire and a bad story. "
                                 "Your party is fully rested.")


def wounded(game, e):
    ui = game.ui
    p = game.player
    if e.data.get("used"):
        ui.dialog("Wounded Delver", "Thanks again, friend. I'll make it out. Probably.")
        return
    ui.dialog("Wounded Delver", "Ugh... a giant spider got me. I don't suppose... you could spare a Healing Draught?")
    heal = next((i for i in ("healing_draught", "greater_draught", "superior_draught") if p.count(i)), None)
    if not heal:
        ui.log("You have no draught to spare.")
        return
    if ui.confirm("Give the delver a %s?" % IT.name(heal)):
        p.take_item(heal)
        e.data["used"] = True
        reward = DG.roll_loot(game.floor_no + 3)
        p.add_item(reward)
        if chance(0.25):
            p.add_item("silver_vessel", 2)
            extra = " and two Silver Vessels"
        else:
            extra = ""
        ui.dialog("Wounded Delver", "Bless you! Here, take this. I found it deeper down. ({cyan}%s{/}%s)" % (
            IT.name(reward), extra))
        m = e.data.get("mon")
        if m is not None and ui.confirm("%s, a %s, is back on its feet. \"I owe you my life. Let me fight beside "
                                        "you, no pay asked.\" Accept?" % (m.full_name, m.kind_name)):
            join(game, m, grateful=True)


RIDDLES = [
    ("I have keys but open no locks, I have space but no room. You can enter, but can't go outside.",
     ["A keyboard", "A dungeon", "A mimic", "A map"], 0),
    ("The more you take, the more you leave behind.", ["Footsteps", "Gold", "Time", "Breaths"], 0),
    ("What has a neck but no head, and wears a cap?", ["A bottle", "A myconid", "A mushroom", "A ghost"], 0),
    ("I'm light as a feather, yet the strongest binder can't hold me for long.",
     ["Breath", "A wisp", "A vessel", "A promise"], 0),
    ("What has one eye but cannot see?", ["A needle", "A nothic", "A storm", "A cyclops"], 0),
    ("What gets wetter the more it dries?", ["A towel", "An ooze", "A sponge", "The sea"], 0),
    ("I follow you all day but vanish in the dark.", ["Your shadow", "A rival", "A wisp", "Your debts"], 0),
    ("What can fill a room but takes up no space?", ["Light", "A gelatinous cube", "Smoke", "Gold"], 0),
]


def sphinx(game, e):
    ui = game.ui
    if e.data.get("used"):
        ui.dialog("Stone Sphinx", "The statue's eyes are dark. It has nothing more to ask.")
        return
    q, ans, right = RNG.choice(RIDDLES)
    ui.dialog("Stone Sphinx", "A stone sphinx's eyes flare to life.\n\"ANSWER, BINDER, AND BE REWARDED.\"\n\n" + q)
    order = list(range(len(ans)))
    RNG.shuffle(order)
    i = ui.choose("Your answer:", [ans[j] for j in order], cancel=False)
    e.data["used"] = True
    if i is not None and order[i] == right:
        p = game.player
        a, b = DG.roll_loot(game.floor_no + 4), DG.roll_loot(game.floor_no + 4)
        p.add_item(a)
        p.add_item(b)
        for m in p.party:
            if m.hp > 0:
                m.gain_xp(m.level * 12)
        ui.dialog("Stone Sphinx", "\"CORRECT.\" Stone grinds open, revealing {cyan}%s{/} and {cyan}%s{/}.\n"
                                  "Your party feels wiser. (+XP)" % (IT.name(a), IT.name(b)))
        game.growth_all()
    else:
        lead = game.lead()
        dmg = max(1, lead.max_hp // 4)
        lead.hp = max(1, lead.hp - dmg)
        ui.dialog("Stone Sphinx", "\"WRONG.\" A bolt of force strikes %s for %d damage. The sphinx falls silent." % (
            lead.name, dmg))


def rival(game, e):
    ui = game.ui
    d = e.data
    ui.dialog(d["name"], d["quote"])
    if d.get("corvin") or ui.confirm("%s challenges you to a binder's %s (%d monsters). Accept?" % (
            d["name"], "double battle, two monsters at a time" if d.get("double") else "duel", len(d["team"]))):
        res = game.trainer_battle(e)
        if res == "win" and e in (game.floor.entities if game.floor else []):
            game.floor.entities.remove(e)
    else:
        ui.log("%s shrugs and wanders off." % d["name"])
        game.floor.entities.remove(e)


def slavers(game, e):
    """Slavers with a captive in chains: fight them, buy the captive, or talk them out of it."""
    from . import skills as SK
    ui = game.ui
    d = e.data
    cap = d["captive"]
    lead, band = d["leader"], [m for m in d["band"] if m.hp > 0]
    opts = ["Fight them to free the captive", "Buy the captive (%d gold)" % d["price"]]
    if not d.get("talked"):
        opts.append("Talk them into letting it go (%s)" % SK.label(game, "persuasion"))
    opts.append("Leave")
    k = ui.choose("%s's %s lead a captive in chains: %s (Lv %d), a long way from home." % (
        lead.name, d.get("band_name") or "slavers", cap.kind_name, cap.level), opts)
    if k is None or opts[k] == "Leave":
        return
    freed, first = False, False
    if opts[k].startswith("Buy"):
        if not game.spend(d["price"]):
            ui.log("{gray}You can't afford them (%d gold).{/}" % d["price"])
            return
        ui.log("%s counts the coins and hands over the chain." % lead.name)
        freed = True
    elif opts[k].startswith("Talk"):
        d["talked"] = True
        ok, note = SK.check(game, "persuasion", SK.dc_for(game, 13, len(band)))
        if ok:
            ui.log("{green}%s shrugs: \"Not worth the trouble.\" They leave the captive behind.{/} %s" % (lead.name, note))
            freed = True
        else:
            ui.log("{red}\"Nice try.\"{/} %s" % note)
            first = "foe"
    if not freed:
        b = Battle(game, [lead] + band, kind="wild", double=True, band=True, first_strike=first)
        b.band_name = d.get("band_name", "")
        freed = game.fight(b, None) in ("win", "bound", "foe_fled")
    if not freed or e not in game.floor.entities:
        return
    game.floor.entities.remove(e)
    if ui.confirm("The %s, free of its chains, looks to you. Take it with you?" % cap.kind_name):
        ui.dialog(cap.name, "It follows you, grateful, a long way from home.")
        join(game, cap, grateful=True)
    else:
        ui.log("The %s slips away into the dark, free." % cap.kind_name)


def rift(game, e):
    """A planar rift: something from another plane steps through. Fight it, or bind it."""
    ui = game.ui
    m = e.data["mon"]
    if not ui.confirm("A tear hangs in the air, and something moves on the other side. Step closer?"):
        return
    ui.dialog("The Rift", "The tear widens, and a %s steps through, as surprised to be here as you are to see it." %
              m.kind_name)
    game.see(m)
    res = game.fight(Battle(game, [m], kind="wild"), None)
    if res in ("win", "bound", "foe_fled", "fled") and e in game.floor.entities:
        game.floor.entities.remove(e)
        if res == "win":
            ui.log("{gray}The rift seals itself behind it with a sound like a held breath let go.{/}")


def champion(game, e):
    """A Champion: a very strong binder waiting for a challenger. High risk, high reward."""
    from . import trainers as TR, crafting as CR, forge as FG
    ui = game.ui
    p = game.player
    d = e.data
    lv = TR.champion_level(d["team"])
    ui.dialog(d["name"], "%s\n\n{gray}A Champion: %s, with %d monsters up to level %d, trained as hard as a binder "
                         "can. Losing is a defeat like any other. Win, and the purse is %d gold, with a fine piece "
                         "of gear and their seal.{/}" % (d["quote"], d.get("title") or "a binder", len(d["team"]), lv,
                                                       d["reward"]))
    if not ui.confirm("Challenge %s (%s, %d monsters up to level %d)?" % (
            d["name"], "double battle" if d.get("double") else "one at a time", len(d["team"]), lv)):
        ui.log("%s nods. \"I'll be here, if you find your nerve.\"" % d["name"])
        return
    res = game.trainer_battle(e)
    if res != "win":
        return
    if e in game.floor.entities:
        game.floor.entities.remove(e)
    prize = FG.forge(rarity=FG.roll_rarity(game.floor_no + 8, magic=True), owner=d["name"].replace("Champion ", ""),
                     depth=game.floor_no)
    p.add_item(prize)
    got = ["{cyan}%s{/}" % IT.name(prize)]
    ess = CR.essence_of(d["team"][0]) if d["team"] else None
    if ess:
        p.add_item(CR.ESSENCES[ess]["item"], 3)
        got.append("{magenta}%s x3{/}" % CR.ESSENCES[ess]["name"])
    p.flags.setdefault("champions", []).append(dict(name=d["name"], title=d.get("title", ""), floor=game.floor_no))
    p.stats["champions"] = p.stats.get("champions", 0) + 1
    ui.dialog("Champion's Seal", "%s presses their seal into your hand. Among their things you find %s.\n\n"
                                 "{yellow}Champions beaten: %d.{/}" % (d["name"], " and ".join(got),
                                                                       p.stats["champions"]))


def lost(game, e):
    ui = game.ui
    who = e.data["who"]
    ui.dialog(who[0].upper() + who[1:], "You came for me? Oh, thank the lanterns! I'll stick close to you. "
                                        "Just get us back to town!")
    QS.on_rescue(game, e.data["qid"])
    game.floor.entities.remove(e)
    ui.log("{cyan}%s is following you. Return to town alive to complete the contract.{/}" % who)


def fountain(game, e):
    ui = game.ui
    if e.data.get("used"):
        ui.log("The fountain is dry.")
        return
    if ui.confirm("A fountain of clear, glowing water. Let your party drink?"):
        e.data["used"] = True
        for m in game.player.party:
            if m.hp > 0:
                m.hp = min(m.max_hp, m.hp + m.max_hp // 2)
        ui.log("{cyan}The water is cold and sweet.{/} Your party recovers half their HP.")
        e.color = "gray"


def shrine(game, e):
    ui = game.ui
    p = game.player
    if e.data.get("used"):
        ui.log("The shrine's candles have gone out.")
        return
    if not ui.confirm("A shrine to the Twin Dice. Pray and roll? (d20: fortune favors the bold)"):
        return
    e.data["used"] = True
    e.color = "gray"
    r = d20()[0]
    lead = game.lead()
    if r == 1:
        lead.hp = max(1, lead.hp - lead.max_hp // 3)
        ui.dialog("Shrine of the Twin Dice", "You rolled a {red}1{/}. The dice frown.\n%s is struck by a curse!" % lead.name)
    elif r <= 9:
        ui.dialog("Shrine of the Twin Dice", "You rolled a %d. Nothing happens. The dice are indifferent." % r)
    elif r <= 15:
        for m in p.party:
            if m.hp > 0:
                m.hp = min(m.max_hp, m.hp + m.max_hp // 3)
                m.restore_uses()
        ui.dialog("Shrine of the Twin Dice", "You rolled a {green}%d{/}. A warm light washes over your party.\n"
                                             "(Healed and techniques restored)" % r)
    elif r <= 17:
        from . import crafting as CR
        ui.dialog("Shrine of the Twin Dice", "You rolled a {green}%d{/}. The dice offer you a blessing." % r)
        if CR.offer_boon(game, "The Twin Dice smile") is None:
            p.add_item(DG.roll_loot(game.floor_no + 5))
    elif r <= 19:
        i = DG.roll_loot(game.floor_no + 5)
        p.add_item(i)
        ui.dialog("Shrine of the Twin Dice", "You rolled a {green}%d{/}! A {cyan}%s{/} appears on the altar." % (r, IT.name(i)))
    else:
        game.run["lure"] = 200
        p.add_item("astral_vessel")
        ui.dialog("Shrine of the Twin Dice", "{yellow}NATURAL 20!{/} The dice smile on you!\n"
                                             "You receive an {cyan}Astral Vessel{/}, and rare monsters stir on this floor...")


def waystone(game, e):
    ui = game.ui
    p = game.player
    fl = game.floor_no
    if fl not in p.waystones:
        p.waystones.append(fl)
        p.waystones.sort()
        ui.dialog("Waystone", "The waystone hums as you touch it. {cyan}Attuned to floor %d!{/}\n"
                              "From now on you can start runs from floor %d." % (fl, fl + 1))
    if ui.confirm("Return to Lanternfall through the waystone? (Run gold is banked.)"):
        game.return_to_town("safe")


def cage(game, e):
    ui = game.ui
    m = e.mon
    game.see(m)
    if not ui.confirm("A %s (Lv %d, %s) is trapped in a rusted cage. Free it?" % (m.label(), m.level, m.rarity)):
        return
    lead = game.lead()
    dc = 10 + m.will // 2
    r = d20()[0]
    tot = r + max(lead.mod("CHA"), lead.mod("WIS"))
    game.floor.entities.remove(e)
    if tot >= dc:
        ui.dialog("Freed!", "You pry the cage open. The %s sniffs %s, then nuzzles your hand.\n"
                            "{green}It chooses to join you!{/} {gray}[%s's calm: %d vs DC %d]{/}" % (
                                m.name, lead.name, lead.name, tot, dc))
        game.on_bind(m)
    else:
        ui.dialog("Freed!", "The cage springs open, and the %s lunges! {gray}[%d vs DC %d]{/}" % (m.name, tot, dc))
        game.fight(Battle(game, [m], kind="wild"), None)


# ---------------------------------------------------------------- the new encounters
def join(game, m, grateful=False):
    """Someone joins you of their own free will: no resentment, and (grateful) already Familiar."""
    p = game.player
    m.restore()
    m.resentful = False
    if grateful:
        m.bond = max(m.bond, 15)
    (p.party if len(p.party) < 6 else p.vault).append(m)
    p.dex(m.sid).update(seen=True, bound=True)
    game.ui.log("{green}%s joins you%s.{/}" % (m.label(), " (in the Menagerie)" if m in p.vault else ""))


def adventurer(game, e):
    """A fellow delver: trade, hire, duel, or swap news."""
    from . import hiring as HR
    from .town import shop
    ui = game.ui
    p = game.player
    m = e.data["mon"]
    game.see(m)
    from . import skills as SK
    while e in game.floor.entities:
        opts = ["Trade", "Ask %s to join you (%dg, then %dg a trip)" % (m.name, HR.fee_for(m), HR.wage_for(m)),
                "Challenge %s to a duel" % m.name, "Swap news" if not e.data.get("news") else "{gray}Swap news{/}",
                "Leave"]
        if getattr(m, "haggle", None) is None:
            opts.insert(2, "Talk %s into a better rate (%s)" % (m.name, SK.label(game, "persuasion")))
        k = ui.choose("%s, a delving %s (Lv %d)" % (m.full_name, m.kind_name, m.level), opts)
        if k is None or opts[k] == "Leave":
            return
        if opts[k].startswith("Talk"):
            ok, note = SK.check(game, "persuasion", SK.dc_for(game, 11, m.level // 4))
            m.haggle = 0.5 if ok else 1.0
            ui.dialog(m.name, ("\"For a fellow delver? Half, then.\" %s" if ok else
                               "\"Nice try. My price is my price.\" %s") % note)
            continue
        k = ["Trade", "Ask", "Challenge", "Swap"].index(opts[k].split()[0].replace("{gray}Swap", "Swap"))
        if k == 0:
            stock = [(i, int(IT.get(i)["price"] * 1.2) or 50) for i in e.data["goods"] if p.count(i) == 0]
            shop(game, "%s's pack" % m.name, stock, sell=True)
            e.data["goods"] = [i for i in e.data["goods"] if p.count(i) == 0]
        elif k == 1:
            fee = HR.fee_for(m)
            if game.spend(fee):
                m.wage, m.morale = HR.wage_for(m), HR.MORALE_START
                m.own_arms = [i for s_, i in m.worn() if s_ != "gear"]
                join(game, m)
                game.floor.entities.remove(e)
                ui.dialog(m.name, "\"Coin's coin. Lead on.\"")
            else:
                ui.dialog(m.name, "\"That's not enough, friend.\"")
        elif k == 2:
            res = game.fight(Battle(game, [m], kind="trainer", trainer=dict(
                name=m.full_name, reward=40 + 20 * game.floor_no,
                quote_lose="Well fought. The dark is yours, then.")), e)
            if res == "win" and e in game.floor.entities:
                game.floor.entities.remove(e)
            return
        elif k == 3 and not e.data.get("news"):
            e.data["news"] = True
            game.floor.reveal_all()
            ui.dialog(m.name, "\"Stairs are that way. Watch for the band in the east halls.\" "
                              "{cyan}Your map fills in.{/}")
            game.update_fov()


def prisoners(game, e):
    """Captives held by a war band: win them free, and one of them joins you."""
    ui = game.ui
    d = e.data
    captive = d["captive"]
    lead, band = d["leader"], [m for m in d["band"] if m.hp > 0]
    from . import skills as SK
    k = ui.choose("%s's band (%s) is guarding a bound prisoner: %s, a %s." % (
        lead.name, d.get("band_name", "a war band"), captive.full_name, captive.kind_name),
        ["Fight them to free the prisoner", "Demand they hand the prisoner over (%s)" % SK.label(game, "intimidation"),
         "Leave"] if not d.get("demanded") else ["Fight them to free the prisoner", "Leave"])
    if k is None or k == (2 if not d.get("demanded") else 1):
        return
    first = False
    if k == 1:
        d["demanded"] = True
        ok, note = SK.check(game, "intimidation", SK.dc_for(game, 12, 1 + len(band)))
        if ok:
            ui.log("{green}%s weighs you up, spits, and leaves the prisoner behind.{/} %s" % (lead.name, note))
            res = "win"
        else:
            ui.log("{red}\"Take it from us, then.\"{/} %s" % note)
            first = "foe"
    if k == 0 or first:
        b = Battle(game, [lead] + band, kind="wild", double=True, band=True, first_strike=first)
        b.band_name = d.get("band_name", "")
        res = game.fight(b, None)
    if res in ("win", "bound", "foe_fled") and e in game.floor.entities:
        game.floor.entities.remove(e)
        from . import reputation as REP
        REP.change(game, REP.faction_of(lead), -1, "you took their prisoner")
        if d.get("impostor"):
            unmask(game, d["impostor"], captive)
            return
        ui.dialog(captive.name, "\"You came for me! I'm %s. I'll follow you anywhere.\"" % captive.full_name)
        join(game, captive, grateful=True)


def unmask(game, imp, captive):
    """The prisoner wasn't one. Insight sees it before it strikes; otherwise it strikes first."""
    from . import skills as SK
    ok, note = SK.check(game, "insight", SK.dc_for(game, 12))
    game.see(imp)
    if ok:
        game.ui.dialog(captive.name, "\"Thank the gods, you came for me...\"\n\nBut the eyes are wrong, and the "
                                     "gratitude is a beat too slow. {green}You see through it:{/} %s, a %s! %s" % (
                                         imp.full_name, imp.kind_name, note))
        first = False
    else:
        game.ui.dialog(captive.name, "\"Thank the gods, you came for me...\"\n\nAs you cut the ropes, its face "
                                     "slides like wax. {red}It's %s, a %s!{/} %s" % (imp.full_name, imp.kind_name, note))
        first = "foe"
    game.fight(Battle(game, [imp], kind="wild", first_strike=first), None)


RITUAL_TURNS = 70


def ritual(game, e):
    """A cult at its altar. Reach it before the chant ends and fight the cult; arrive late and fight what
    it called."""
    ui = game.ui
    d = e.data
    lead, band = d["leader"], [m for m in d["band"] if m.hp > 0]
    from . import skills as SK
    k = ui.choose("%s's %s chants around a blood-red altar." % (lead.name, d.get("band_name", "cult")),
                  ["Charge in and break the ritual", "Creep up and strike first (%s)" % SK.label(game, "stealth"),
                   "Leave"])
    if k is None or k == 2:
        return
    first = False
    if k == 1:
        ok, note = SK.check(game, "stealth", SK.dc_for(game, 11, 1 + len(band)))
        ui.log(("{green}Lost in their chant, they never hear you coming.{/} %s" if ok else
                "{red}The chant breaks off: they've seen you.{/} %s") % note)
        first = bool(ok)
    b = Battle(game, [lead] + band, kind="wild", double=True, band=True, first_strike=first)
    b.band_name = d.get("band_name", "")
    res = game.fight(b, None)
    if res in ("win", "bound", "foe_fled") and e in game.floor.entities:
        game.floor.entities.remove(e)
        from . import reputation as REP
        REP.change(game, REP.faction_of(lead), -1, "you broke their ritual")
        from . import forge as FG
        relic = FG.forge(rarity=FG.roll_rarity(game.floor_no + 4, magic=True), depth=game.floor_no)
        game.player.add_item(relic)
        ui.dialog("The Altar", "The chant breaks. On the altar lies {cyan}%s{/}." % IT.name(relic))


def ritual_tick(game):
    """Each step, the chanting goes on; when it ends, what the cult called arrives at the altar."""
    f = game.floor
    if f is None or game.mode != "dungeon":
        return
    for e in [x for x in f.entities if x.kind == "npc" and x.data.get("npc") == "ritual"]:
        e.data["turns"] -= 1
        if e.data["turns"] == 15:
            game.ui.log("{red}The chanting rises to a howl. Something is coming.{/}")
        if e.data["turns"] <= 0:
            fiend = e.data["fiend"]
            f.entities.remove(e)
            ne = DG.monster_entity(fiend, e.x, e.y)
            ne.color = "red"
            f.entities.append(ne)
            game.ui.dialog("The Ritual", "{red}The chanting stops. Something answered.{/}\n\n%s (Lv %d) stands "
                                         "where the altar was, and the cultists are gone." % (fiend.full_label(),
                                                                                              fiend.level))


def lair(game, e):
    """A dragon asleep on its hoard: creep in for some of it, or wake it for all of it."""
    ui = game.ui
    p = game.player
    d = e.data
    m = d["dragon"]
    game.see(m)
    k = ui.choose("%s (Lv %d) sleeps on a hoard of gold." % (m.full_label(), m.level),
                  ["Creep in and take what you can (stealth)", "Wake it and fight for the whole hoard", "Leave"])
    if k is None or k == 2:
        return
    if k == 0:
        from . import skills as SK
        ok, note = SK.check(game, "stealth", SK.dc_for(game, 12))
        if ok:
            p.run_gold += d["gold"] // 2
            game.floor.entities.remove(e)
            ui.dialog("The Lair", "You slip in and out with {yellow}%d gold{/}. The dragon snores on. %s"
                      % (d["gold"] // 2, note))
            return
        ui.dialog("The Lair", "A coin slides and rings on the stone. One great eye opens. %s" % note)
        ambush = True
    else:
        ambush = False
    res = game.fight(Battle(game, [m], kind="wild", first_strike="foe" if ambush else False), None)
    if res in ("win", "bound") and e in game.floor.entities:
        game.floor.entities.remove(e)
        from . import forge as FG
        relic = FG.forge(rarity=FG.roll_rarity(game.floor_no + 6, magic=True), owner=m.name, depth=game.floor_no)
        p.run_gold += d["gold"]
        p.add_item(relic)
        ui.dialog("The Hoard", "The hoard is yours: {yellow}%d gold{/} and {cyan}%s{/}." % (d["gold"], IT.name(relic)))


def trader(game, e):
    """A duergar trader with fine arms for sale."""
    from .town import shop
    ui = game.ui
    ui.dialog(e.data["name"], RNG.choice([
        "\"Steel from the deep forges. Fair weight, unfair prices.\"",
        "\"You look like someone who breaks things. Buy something that breaks back.\"",
    ]))
    p = game.player
    from . import skills as SK
    if "haggle" not in e.data and ui.confirm("Haggle with %s first? (%s)" % (e.data["name"], SK.label(game, "persuasion"))):
        ok, note = SK.check(game, "persuasion", SK.dc_for(game, 12))
        e.data["haggle"] = 0.8 if ok else 1.1
        ui.dialog(e.data["name"], ("\"Hmph. You drive a hard bargain. A fifth off, then.\" %s" if ok else
                                   "\"Insulting. For that, prices just went up.\" %s") % note)
    rate = e.data.get("haggle", 1.0)
    stock = [(i, int(IT.get(i)["price"] * 1.4 * rate) or 60) for i in e.data["goods"] if p.count(i) == 0]
    stock += [("greater_draught", int(100 * rate)), ("superior_draught", int(230 * rate))]
    shop(game, "%s's wares" % e.data["name"], stock, sell=True)
    e.data["goods"] = [i for i in e.data["goods"] if p.count(i) == 0]
