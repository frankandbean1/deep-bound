"""Things that happen in the dungeon: NPCs, shrines, fountains, cages, waystones."""
from .core import RNG, d20, roll, chance, MAX_FLOOR
from . import items as IT
from . import dungeon as DG
from . import quests as QS
from .battle import Battle


def npc(game, e):
    kind = e.data["npc"]
    {"peddler": peddler, "hermit": hermit, "wounded": wounded, "sphinx": sphinx,
     "rival": rival, "lost": lost}[kind](game, e)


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
    ui.dialog("Wounded Delver", "Ugh... a webling got me. I don't suppose... you could spare a Healing Draught?")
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


RIDDLES = [
    ("I have keys but open no locks, I have space but no room. You can enter, but can't go outside.",
     ["A keyboard", "A dungeon", "A mimic", "A map"], 0),
    ("The more you take, the more you leave behind.", ["Footsteps", "Gold", "Time", "Breaths"], 0),
    ("What has a neck but no head, and wears a cap?", ["A bottle", "A shambler", "A mushroom", "A ghost"], 0),
    ("I'm light as a feather, yet the strongest binder can't hold me for long.",
     ["Breath", "A wisp", "A vessel", "A promise"], 0),
    ("What has one eye but cannot see?", ["A needle", "An oculoth", "A storm", "A cyclops"], 0),
    ("What gets wetter the more it dries?", ["A towel", "An ooze", "A sponge", "The sea"], 0),
    ("I follow you all day but vanish in the dark.", ["Your shadow", "A rival", "A wisp", "Your debts"], 0),
    ("What can fill a room but takes up no space?", ["Light", "A gulpcube", "Smoke", "Gold"], 0),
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
