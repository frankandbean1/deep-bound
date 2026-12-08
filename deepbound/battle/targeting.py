"""Which techniques aim at a foe, at your partner, or at both foes."""


SELF_SPECIAL = {"hibernate", "purify", "second_wind", "lay_hands", "timeshift", "mitosis"}
AREA_SPREAD = 0.75          # an area technique that catches two foes deals 75% to each


PARTNER_ONLY = {"help", "guard"}       # flags of the double-battle actions aimed at your partner
SUPPORT = ("help", "guard")            # every monster can use these while its partner stands


def targets_foe(t):
    if t.kind in ("heal", "temphp", "buff"):
        return False
    return not (t.kind == "special" and (SELF_SPECIAL | PARTNER_ONLY) & set(t.flags))


def targets_ally(t):
    """Techniques you can aim at your partner in a double battle (heals, Help, Guard...)."""
    return t.kind in ("heal", "temphp") or bool(({"lay_hands", "purify"} | PARTNER_ONLY) & set(t.flags))


def partner_only(t):
    return bool(PARTNER_ONLY & set(t.flags))


def is_area(t):
    return t.kind == "save" and "area" in t.flags
