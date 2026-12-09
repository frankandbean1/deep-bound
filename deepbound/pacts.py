"""Fiends testing their pact.

A bound devil or demon serves because the binding holds it, not because it wants to. Until it Trusts
you (bond 40), each time you take it down to a new floor there is a 1 in 8 chance it tests the pact:
you make a Charisma check (Persuasion or Intimidation, whichever is better) against DC 10 + a point
for every three floors, +2 for a Very Rare or Legendary fiend.

  - Pass: the pact holds, and any strain eases.
  - Fail once: it strains at the pact, a warning.
  - Fail again while straining: the pact snaps. It breaks loose then and there and you fight it,
    with whatever it wears. Bind it again and it is yours once more (strain gone); beat it without
    binding it and it is banished to its own plane, gear and all.

A Geas scroll holds it for good. A fiend only tests the pact while it is in your party, with someone
else standing to face it.
"""
from .core import chance

TEST_CHANCE = 1 / 8
TRUSTING = 40           # bond at which a fiend stops testing (BOND_LEVELS "Trusting")


def fiendish(m):
    return m.ctype.startswith("Fiend")


def restless(m):
    """Might it test its pact?"""
    return fiendish(m) and not m.geas and not m.wage and m.bond < TRUSTING and not m.dead


def dc(game, m):
    from . import skills as SK
    return SK.dc_for(game, 10, 2 if m.rarity in ("Very Rare", "Legendary") else 0)


def best_skill(game):
    from . import skills as SK
    return max(("persuasion", "intimidation"), key=lambda s: SK.bonus(game, s))


def on_new_floor(game):
    """Each restless fiend in the party may test its pact as you reach a new floor."""
    p = game.player
    for m in [x for x in p.party if restless(x) and x.hp > 0]:
        if m not in p.party or not any(o is not m and o.hp > 0 for o in p.party):
            continue
        if not chance(TEST_CHANCE):
            continue
        test(game, m)
        if game.mode != "dungeon":          # (the fight went badly)
            return


def test(game, m):
    """The fiend tests its pact now. Returns "held", "strain" or the result of the fight."""
    from . import skills as SK
    skill = best_skill(game)
    ok, note = SK.check(game, skill, dc(game, m))
    if ok:
        eased = " It stops straining." if m.pact_strain else ""
        m.pact_strain = 0
        game.ui.log("{magenta}%s tests its pact, and your will holds it.%s{/} %s" % (m.label(), eased, note))
        return "held"
    if not m.pact_strain:
        m.pact_strain = 1
        game.ui.dialog("The Pact", "%s turns on you with burning eyes and tests the binding. It holds, "
                       "barely. %s\n\n{yellow}It is straining at its pact.{/} If it breaks free it will fight you. "
                       "Win its trust (bond Trusting), or hold it with a Geas." % (m.label(), note))
        return "strain"
    return break_free(game, m, note)


def break_free(game, m, note=""):
    from .battle import Battle
    p = game.player
    for lst in (p.party, p.vault):
        if m in lst:
            lst.remove(m)
    m.pact_strain = 0
    m.restore()
    game.ui.dialog("The Pact Snaps", "%s tears through its binding with a howl. %s\n\n{red}It is free, and it "
                   "turns on you.{/} Bind it again, or it is banished to its own plane." % (m.label(), note))
    res = game.fight(Battle(game, [m], kind="wild"), None)
    if m in p.party or m in p.vault:
        game.ui.log("{magenta}%s is bound to you once more.{/}" % m.label())
    elif res == "fled":
        game.ui.log("{gray}You run, and %s goes its own way into the dark, free.{/}" % m.label())
    elif res != "lose":
        game.ui.log("{gray}%s is banished, howling, to its own plane.{/}" % m.label())
    return res


def status_line(m):
    """A line for its sheet, or None."""
    if not restless(m):
        return None
    if m.pact_strain:
        return "{red}Straining at its pact:{/} it may break free on a new floor and fight you."
    return "{yellow}Pact-bound fiend:{/} it may test its pact on a new floor until it Trusts you (or a Geas holds it)."
