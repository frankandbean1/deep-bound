"""Downtime: the days between trips.

Each time you come home you get DAYS_PER_TRIP days of downtime, banked up to MAX_DAYS. Spend them (and
some gold) at the Last Lantern, or from the menu (Esc) while in town:

  - Train a monster (1 day): it drills with your strongest and gains half a level's experience. Only a
    monster below the level of your strongest can train, so it helps newcomers catch up.
  - Research a creature (1 day): Thessaly's library teaches you the next part of a bestiary entry,
    as if you had fought more of them. Knowing its defences shows them in battle.
  - Scribe a scroll (1-3 days): a spellcaster in your party (a monster with a school of magic) scribes
    a scroll for about half what one costs, or one that can't be bought at all.
"""
from . import items as IT
from . import species as SP

DAYS_PER_TRIP = 2
MAX_DAYS = 6

# (item, days, gold, waystone needed)
SCROLLS = [("recall_scroll", 1, 60, 0), ("geas_scroll", 1, 60, 5), ("scroll_fireball", 2, 150, 5),
           ("scroll_hold_monster", 2, 200, 10), ("animate_dead", 3, 450, 10)]


def days(game):
    return game.player.flags.get("downtime", DAYS_PER_TRIP)


def spend_days(game, n):
    game.player.flags["downtime"] = days(game) - n


def on_return(game):
    """Home from a trip: more downtime."""
    p = game.player
    p.flags["downtime"] = min(MAX_DAYS, days(game) + DAYS_PER_TRIP)


# ---------------------------------------------------------------- training
def train_cost(m):
    return 15 * m.level


def top_level(game):
    p = game.player
    return max(m.level for m in p.party + p.vault)


def trainable(game, m):
    """None if m can train now, or why it can't."""
    from .core import MAX_LEVEL
    if m.dead:
        return "it is dead"
    if m.level >= MAX_LEVEL:
        return "it can't grow any more"
    if m.level >= top_level(game):
        return "no one is stronger to learn from"
    return None


def train(game, m):
    """One day of training: half a level's experience. Returns the log lines, or None if it can't."""
    if trainable(game, m) or days(game) < 1 or not game.spend(train_cost(m)):
        return None
    spend_days(game, 1)
    gain = max(1, m.xp_needed() // 2)
    game.ui.log("{cyan}%s trains hard for a day and gains %d experience.{/}" % (m.label(), gain))
    before = m.level
    for e in m.gain_xp(gain):
        if e[0] == "learned":
            from . import techniques as TQ
            game.ui.log("%s learned {cyan}%s{/}!" % (m.label(), TQ.get(e[1]).name))
    if m.level > before:
        game.ui.log("%s grew to level %d!" % (m.label(), m.level))
    game.growth(m)
    return True


# ---------------------------------------------------------------- research
def research_cost(sid):
    return 25 + int(10 * SP.get(sid)["cr"])


def researchable(game):
    """Species you've seen whose entry isn't complete yet."""
    p = game.player
    return sorted((sid for sid, d in p.bestiary.items() if d.get("seen") and lore(p, sid) < 3 and sid in SP.SPECIES),
                  key=lambda s: SP.get(s)["name"])


def lore(p, sid):
    """How much of a kind's entry you know (0-3): from fighting and binding them, or study."""
    d = p.dex(sid)
    n = d.get("defeated", 0)
    lv = 3 if d["bound"] or n >= 6 else (2 if n >= 3 else (1 if n >= 1 else 0))
    return max(lv, d.get("studied", 0))


def research(game, sid):
    p = game.player
    if days(game) < 1 or lore(p, sid) >= 3 or not game.spend(research_cost(sid)):
        return False
    spend_days(game, 1)
    d = p.dex(sid)
    d["studied"] = lore(p, sid) + 1
    game.ui.log("{cyan}A day in Thessaly's library: you learn more about the %s.{/}" % SP.get(sid)["name"])
    return True


# ---------------------------------------------------------------- scribing
def scribe(game):
    """The party member who scribes scrolls: its best spellcaster (a monster with a school of magic)."""
    casters = [m for m in game.player.party if m.school and m.hp > 0]
    return max(casters, key=lambda m: m.level) if casters else None


def scroll_options(game):
    deep = max(game.player.waystones + [0])
    return [s for s in SCROLLS if deep >= s[3]]


def scribe_scroll(game, iid):
    opt = next((s for s in SCROLLS if s[0] == iid), None)
    m = scribe(game)
    if opt is None or m is None or days(game) < opt[1] or not game.spend(opt[2]):
        return False
    spend_days(game, opt[1])
    game.player.add_item(iid)
    game.ui.log("{cyan}%s spends %s scribing: a %s.{/}" % (
        m.label(), "a day" if opt[1] == 1 else "%d days" % opt[1], IT.name(iid)))
    return True


# ---------------------------------------------------------------- the menu
def menu(game):
    ui = game.ui
    p = game.player
    while True:
        d = days(game)
        head = "Downtime: %d day%s" % (d, "" if d == 1 else "s")
        opts = ["Train a monster (1 day)", "Research a creature (1 day)", "Scribe a scroll (1-3 days)", "Done"]
        blurbs = ["Drills with your strongest: half a level's experience for a monster that is behind. "
                  "15 gold a level.",
                  "Study a creature you've seen in Thessaly's library: the next part of its bestiary entry, as if "
                  "you'd fought more of them.",
                  "A spellcaster in your party scribes a scroll: cheaper than buying one, and some can't be bought.",
                  ""]
        i = ui.choose(head, opts, desc=lambda k: blurbs[k] + "\n\n{gray}You get %d days each time you come home "
                      "(up to %d). You have {yellow}%d gold{/}.{/}" % (DAYS_PER_TRIP, MAX_DAYS, p.gold))
        if i is None or i == 3:
            return
        if d < 1:
            ui.dialog("Hob", "You've no time to spare. Head down again, and the days will come.")
            continue
        if i == 0:
            mons = [m for m in p.party + p.vault if not trainable(game, m)]
            if not mons:
                ui.dialog("Hob", "Nobody's behind your strongest. Nothing to drill.")
                continue
            k = ui.choose_monster("Train whom? (%d gold a level)" % 15, mons)
            if k is not None and not train(game, mons[k]):
                ui.dialog("Hob", "You can't afford that (%d gold)." % train_cost(mons[k]))
        elif i == 1:
            sids = researchable(game)
            if not sids:
                ui.dialog("Thessaly", "You know all there is about everything you've seen. Go and see more.")
                continue
            k = ui.choose("Research which creature?", ["%s  {gray}(%dg){/}" % (SP.get(s)["name"], research_cost(s))
                                                         for s in sids])
            if k is not None and not research(game, sids[k]):
                ui.dialog("Thessaly", "That's %d gold for the library." % research_cost(sids[k]))
        else:
            m = scribe(game)
            if m is None:
                ui.dialog("Hob", "You need a spellcaster in your party (a monster with a school of magic) to "
                                 "scribe scrolls.")
                continue
            opts2 = scroll_options(game)
            k = ui.choose("%s scribes..." % m.name, ["%s  {gray}(%d day%s, %dg){/}" % (
                IT.name(s), dd, "" if dd == 1 else "s", g) for s, dd, g, _ in opts2],
                desc=lambda j: IT.get(opts2[j][0])["desc"])
            if k is None:
                continue
            s, dd, g, _ = opts2[k]
            if dd > days(game):
                ui.dialog("Hob", "That takes %d days, and you have %d." % (dd, days(game)))
            elif not scribe_scroll(game, s):
                ui.dialog("Hob", "You can't afford the inks and vellum (%d gold)." % g)
