"""The compact battle log: the same battle text with the dice arithmetic taken out.

The battle engine always writes the full text (rolls, modifiers, DCs). `compact` rewrites one line
for display, or returns None to hide it. It only changes how a line looks, so the full log is
still there to switch back to, and the engine and the seeded battle logs never see it.
"""
import re

ROLL = re.compile(r"\{gray\}\[[^\]]*\]\{/\} ?")        # [d20 15 +7 = 22 vs AC 16], [DEX save: ...]
SEAL_ROLL = re.compile(r" \(\d+ [+-]\d+ = \d+ vs DC \d+\)")
SEAL_LEGRES = re.compile(r"^(\s*Seal: )\(\d+ [+-]\d+ = \d+\) \.\.\.but ")
DC_PARTS = re.compile(r"^\{gray\}\([^()]*[+-]\d+\)\{/\}$")   # (base +8, binder rank +1, wounds +6)
SAVE_RESULT = re.compile(r"^(\s*)(.+?) \{green\}Success!\{/\}$|^(\s*)(.+?) \{red\}Failed!\{/\}$")


def compact(line):
    """The line as the compact log shows it, or None to leave it out."""
    if DC_PARTS.match(line):
        return None
    if "{gray}[" not in line:
        line = SEAL_LEGRES.sub(r"\1", line)
        return SEAL_ROLL.sub("", line)
    out = ROLL.sub("", line)
    if out.strip() == "Hit!":
        return None                     # the damage line that follows says it
    m = SAVE_RESULT.match(out)
    if m:
        if m.group(2):
            return "%s%s {green}saves.{/}" % (m.group(1), m.group(2))
        return "%s%s {red}fails its save.{/}" % (m.group(3), m.group(4))
    return out


def render(lines, compact_on):
    """Lines to show in the battle log."""
    if not compact_on:
        return list(lines)
    out = []
    for l in lines:
        c = compact(l)
        if c is not None:
            out.append(c)
    return out
