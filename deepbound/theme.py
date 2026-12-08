"""The colour theme: a dim, candle-lit dungeon. Aged parchment for text, old gold for what matters,
oxblood, moss, verdigris, worn steel and arcane plum for the rest, and grey stone for walls and lines.

Each colour has an xterm 256-colour number (for terminals that have 256 colours) and the exact shade
the browser version uses. Terminals with only the 8 basic colours, and players who pick "Classic
colours" in Options, get the terminal's own bright colours instead.
"""

# name: (xterm-256 colour, browser shade)
THEME = {
    "white":   (187, "#d6c9ad"),     # parchment
    "red":     (131, "#b25a45"),     # oxblood
    "green":   (107, "#86a062"),     # moss
    "yellow":  (179, "#c9a14f"),     # old gold
    "blue":    (67,  "#6b87a8"),     # worn steel
    "magenta": (139, "#a17fae"),     # arcane plum
    "cyan":    (73,  "#62a39c"),     # verdigris
    "gray":    (243, "#7b746a"),     # grey stone
    "stone":   (246, "#9a8f80"),     # lit walls
    "lit":     (250, "#b9ad97"),     # stone close to your light
    "dim":     (239, "#4d4740"),     # shadow (walls you remember)
    "deep":    (236, "#36312b"),     # deep shadow (floor you remember)
}

BACKGROUND = "#14110e"               # the browser's page: soot
HIGHLIGHT = "#e6dabf"                # bright parchment (bold text in the browser)


def palette():
    """xterm colour number -> browser shade, for the browser page."""
    return {n: shade for n, shade in THEME.values()}
