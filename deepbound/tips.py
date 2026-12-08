"""Tips for new players: a guided first run. Each tip shows once, the first time its moment comes
(the first monster in sight, the first battle, a monster weak enough to bind...), so the game is
learned by playing it rather than from a wall of rules.

Whether tips are on, and which have been seen, live in the save (player.flags), so a replay shows the
same tips at the same moments. Nothing here rolls dice.
"""
from . import travel as TR

FOOTER = ("\n\n{gray}Tips like this appear the first time something happens. "
          "Turn them off in Options (press O).{/}")

TIPS = {
    # ---- on the map
    "town": ("Lanternfall",
             "This town is your home base.\n\n"
             "Walk with the {yellow}arrow keys{/} (or {yellow}W A S D{/}), or click where you want to go. "
             "To talk to someone, or to use anything, just walk into it (or click it).\n\n"
             "Bram at {yellow}Provisions{/} sells healing draughts, and Wick the {yellow}Vesselwright{/} sells "
             "vessels for binding monsters. You already carry a few of each.\n\n"
             "When you're ready, walk onto the {yellow}well (>){/} in the middle of the square to go down."),
    "dungeon": ("The Undervault",
                "You're underground. {white}@{/} is you.\n\n"
                "Press {yellow}o{/} to explore by yourself: it walks around, picks up gold and items, and "
                "stops when a monster comes into view.\n\n"
                "Press {yellow}?{/} any time for every key, and {yellow}i{/} or {yellow}p{/} for your items "
                "and your monsters."),
    "monster": ("A wild monster!",
                "The letter that just came into view is a wild monster. Its colour shows how rare it is.\n\n"
                "{yellow}Walk into it{/} to start a battle. Exploring with {yellow}o{/} waits while a monster "
                "is in sight, so fight it or walk away from it."),
    "loot": ("Carried gold",
             "Gold you pick up shows at the top of the screen as {yellow}carried{/}.\n\n"
             "It only becomes yours to spend once you get back to town safely. If your whole team is "
             "beaten down here, it's lost."),
    "stairs": ("The way down",
               "That {yellow}>{/} is the stairs. Press {yellow}>{/} to walk to them, then {yellow}>{/} again "
               "to go down. Deeper floors have tougher monsters and better treasure.\n\n"
               "To go home with what you've found, walk back to the {yellow}<{/} where you came in (it's only "
               "on the first floor of each trip), or read a Recall Scroll."),
    "hurt": ("A monster is hurt",
             "{name} is badly hurt. Press {yellow}i{/} to give it a Healing Draught, or {yellow}p{/} to "
             "choose a healthier monster to lead.\n\n"
             "If your whole team faints, the trip ends and you lose the monsters you brought, your items and "
             "the gold you carried. When things look bad, head home."),
    "guardian": ("A floor guardian",
                 "A guardian (the {red}highlighted red letter{/}) holds the stairs on this floor. It's much "
                 "stronger than anything so far, and it doesn't fight alone.\n\n"
                 "Beat it (or bind it!) to open the stairs. The {cyan}waystone (0){/} nearby takes you home "
                 "once it's beaten. Heal up before you walk into it."),
    "home": ("Home again",
             "Welcome back! Gold you carried home is now banked.\n\n"
             "{yellow}Sister Maren{/} at the Shrine heals your whole team for free: visit her before every "
             "trip. {yellow}Ollo{/} at the Menagerie looks after monsters you aren't taking down; they can "
             "never be lost.\n\n"
             "Then stock up on draughts and vessels, and head back down the well."),
    # ---- in battle
    "battle": ("Your first battle",
               "Choose {yellow}Fight{/}, then a technique, with the arrow keys and {yellow}Enter{/} (or the "
               "number keys, or a click). The box at the bottom of the menu says what each one does.\n\n"
               "You and the wild monster take turns. Watch the {green}HP{/} bars: when a monster's HP reaches "
               "0, it faints.\n\n"
               "Battles show plain results. Press {yellow}c{/} at a pause to see every dice roll instead."),
    "bind": ("Time to bind it?",
             "The wild monster is weakened: a good moment to {yellow}bind{/} it and make it yours.\n\n"
             "Choose {yellow}Bind{/} and pick a vessel. The weaker it is, the better your chances. If it breaks "
             "free, hit it a little more and try again."),
    "battle_hurt": ("In trouble",
                    "Your monster's HP is low. Choose {yellow}Items{/} to give it a Healing Draught, or "
                    "{yellow}Party{/} to swap in another monster. Either one takes your turn."),
    "double": ("Two against two",
               "Two monsters on each side this time. Each of yours picks its own technique and which foe to "
               "aim at. You still get one summoner action (Bind, Items, Party...) per round."),
    "bound": ("Bound!",
              "Your new monster has joined your team. Up to six travel with you: press {yellow}p{/} to see them "
              "and choose who leads.\n\n"
              "Binding a kind of monster you haven't bound before raises your {yellow}Binder Rank{/}, and each "
              "new rank lets you pick a talent."),
}


def on(p):
    return bool(p.flags.get("tips"))


def seen(p):
    return p.flags.setdefault("tips_seen", [])


def due(p, tid):
    return on(p) and tid not in seen(p)


COVERS = {"battle": ["monster"]}         # (once you've fought, "walk into a monster" is old news)


def take(p, tid, **fmt):
    """Mark a tip seen and return (title, text) to show."""
    first = not seen(p)
    seen(p).append(tid)
    seen(p).extend(t for t in COVERS.get(tid, []) if t not in seen(p))
    title, text = TIPS[tid]
    text = text.replace("{name}", fmt.get("name", "Your monster"))
    return title, text + (FOOTER if first else "")


def field_tip(game):
    """The tip for the map as it is now, or None (checked whenever the game waits for a key)."""
    p = game.player
    if not on(p):
        return None
    if game.mode == "town":
        return next((t for t in (("town",) if p.runs == 0 else ("home",)) if due(p, t)), None)
    if game.mode != "dungeon" or game.floor is None:
        return None
    f = game.floor
    wanted = ["dungeon"]
    if any(e.kind == "boss" and (e.x, e.y) in f.visible for e in f.entities):
        wanted.append("guardian")
    if TR.threats(game):
        wanted.append("monster")
    if any(0 < m.hp < m.max_hp * 0.35 for m in p.party):
        wanted.append("hurt")
    if p.run_gold > 0:
        wanted.append("loot")
    if tuple(f.stairs) in f.visible:
        wanted.append("stairs")
    return next((t for t in wanted if due(p, t)), None)


def hurt_name(game):
    return next((m.name for m in game.player.party if 0 < m.hp < m.max_hp * 0.35), "Your monster")


def battle_tip(b):
    """The tip for this moment of a battle (when a command is asked for), or None."""
    p = b.player
    if not on(p):
        return None
    wanted = ["battle"]
    if b.double:
        wanted.append("double")
    if 0 < b.ally.mon.hp < b.ally.mon.max_hp * 0.35:
        wanted.append("battle_hurt")
    foe = b.foe.mon
    if (b.kind == "wild" and 0 < foe.hp <= foe.max_hp * 0.5 and not b.no_bind_reason()
            and any(p.count(i) for i in vessels())):
        wanted.append("bind")
    return next((t for t in wanted if due(p, t)), None)


def vessels():
    from . import items as IT
    return [iid for iid, it in IT.ITEMS.items() if it["kind"] == "vessel"]
