"""Names for creatures that would have one: people of every kind, goblins and their cousins, and the
cleverer monsters (dragons, fiends, hags, the great undead). Every name is built from sounds that fit
its culture, so the same goblin is never met twice.

name_for(culture, title_choices) -> (given, surname): given is at most MAX_GIVEN characters (it is what
battles call the creature); surname may be "" and is shown on its sheet.
"""
from .core import RNG

MAX_GIVEN = 16


def _pick(xs):
    return xs[RNG.randrange(len(xs))]


def _join(a, b):
    """Glue two syllables, dropping a doubled letter at the seam."""
    if a and b and a[-1] == b[0]:
        b = b[1:]
    return a + b


def _syllables(starts, middles, ends, mid_chance=0.35):
    s = _pick(starts)
    if RNG.random() < mid_chance:
        s = _join(s, _pick(middles))
    return _join(s, _pick(ends)).capitalize()


# ---------------------------------------------------------------- cultures
HUMAN_FIRST = ["Aldric", "Bram", "Corwen", "Edda", "Hesta", "Marlow", "Gorolf", "Tamsin", "Wendel", "Isolde",
               "Roderick", "Brenna", "Osric", "Mirela", "Halvard", "Ysolde", "Cedric", "Agna", "Doran", "Lise",
               "Monred", "Aldous", "Garrick", "Petra", "Rowan", "Sabine", "Tobin", "Ulla", "Varis", "Wynn",
               "Eamon", "Fenna", "Hollis", "Jorah", "Katrin", "Leofric", "Maud", "Nell", "Oswin", "Rhoswen",
               "Sefton", "Tilda", "Ansel", "Berit", "Cael", "Dunstan", "Elsbet", "Faro", "Gisla", "Heward"]
HUMAN_LAST = ["Marlowe", "Holloway", "Varrow", "Thorne", "Ashgrove", "Blackwood", "Fairweather", "Greaves",
              "Hartley", "Kettering", "Lockridge", "Morrow", "Penhallow", "Quill", "Redfern", "Stroud", "Tallow",
              "Underhill", "Vance", "Whitlock", "Ambry", "Brindle", "Coldwell", "Dunmore", "Elwood", "Fenwick"]
HUMAN_EPITHET = ["the Grey", "the Bold", "the Ashen", "the Quiet", "the Younger", "the Elder", "One-Eye",
                 "the Lame", "the Red", "the Pale", "Longshanks", "the Hound"]

DWARF_FIRST = ["Brannoc", "Hilde", "Thrask", "Durgan", "Ragna", "Borvik", "Bekka", "Kordrin", "Thyra", "Gundar",
               "Morna", "Dagny", "Hrothen", "Ilse", "Varn", "Torvald", "Esk", "Grimna", "Daggur", "Sigrun",
               "Baldrek", "Ketta", "Ostrun", "Odda", "Helmar"]
DWARF_CLAN = ["Ironvein", "Stoneharrow", "Cindergrip", "Deepdelve", "Coalbeard", "Anvilson", "Hammerfall",
              "Granitehand", "Copperkettle", "Blackforge", "Flintmantle", "Goldfist", "Ashbrow", "Rockseeker"]
DUERGAR_FIRST = ["Thrask", "Vorga", "Grell", "Mordak", "Sathra", "Duskar", "Kelgar", "Ulda", "Zorn", "Brask",
                 "Hrima", "Vekk", "Graznik", "Olgra", "Durn"]
DUERGAR_CLAN = ["Cindergrip", "Gloomhammer", "Ashvein", "Grimslag", "Darkanvil", "Soothammer", "Ironmaw",
                "Cinderhelm", "Slagborn", "Duskdelve"]

ELF_START = ["Ae", "Cal", "Ela", "Fae", "Gal", "Il", "Lae", "Mae", "Ny", "Quel", "Sae", "Tha", "Vae", "Ys"]
ELF_MID = ["la", "ri", "na", "the", "va", "li", "ro"]
ELF_END = ["ndra", "rion", "wyn", "lis", "thas", "riel", "nor", "lian", "vyre", "dril", "sha", "ra"]
ELF_LAST = ["Moonwhisper", "Silverfrond", "Dawnbrook", "Starbloom", "Nightbreeze", "Willowmere", "Ambermist"]

DROW_START = ["Zi", "Vel", "Ilz", "Nhal", "Quav", "Sz", "Vhae", "Ky", "Xun", "Ryl", "Ilph", "Jhae", "Mal", "Zes"]
DROW_MID = ["re", "ky", "la", "ri", "zay", "lith", "ra"]
DROW_END = ["elle", "kyth", "rra", "zzt", "ndra", "lyn", "thra", "ryn", "vae", "ziira", "dril", "nath"]
DROW_HOUSE = ["Vhaelor", "Ilzarr", "Xarvenn", "Szelruth", "Duskryn", "Olvaeth", "Rilsath", "Zauvren", "Nhaeloth",
              "Qelvyre", "Myrrseth", "Kh'zaldra"]

HALFLING_FIRST = ["Pip", "Tansy", "Bilbert", "Rosa", "Hob", "Daisy", "Tuck", "Posy", "Finch", "Marigold", "Ned",
                  "Clover", "Wim", "Hazel", "Bramwell", "Poppy", "Larkin", "Junie"]
HALFLING_LAST = ["Applecart", "Puddlefoot", "Barleycorn", "Hearthwhistle", "Copperkettle", "Mossbottom", "Tumbledown",
                 "Brambleberry", "Fernsby", "Honeywell"]

GNOME_FIRST = ["Fizwick", "Nim", "Orla", "Bimble", "Zanna", "Tink", "Wrenna", "Gimble", "Pell", "Quinna", "Sprocket",
               "Nixie", "Bodkin", "Tamble", "Widget"]
GNOME_LAST = ["Cogsworth", "Gearwhistle", "Tinkertop", "Fiddlespark", "Glimmerstone", "Spindlewick", "Brasswhirl",
              "Pocketfuse", "Wobblecrank", "Sparkdrum"]

ORC_START = ["Gor", "Ush", "Bra", "Gro", "Kra", "Mog", "Thok", "Zug", "Ruk", "Har", "Gaz", "Dur", "Sha", "Yar"]
ORC_END = ["olf", "ka", "kk", "za", "ash", "uk", "rog", "ga", "dush", "mak", "nag", "rim", "gul", "th"]
ORC_DEED = ["Bonebreaker", "Redtusk", "Skullsplitter", "Ironhide", "Bloodfist", "Grimjaw", "Stonegut",
            "Wolfbane", "Ashborn", "Gutripper", "One-Tusk", "Blackhand"]

GOLIATH_FIRST = ["Kaveth", "Thanu", "Gorrak", "Mauni", "Oroth", "Vasha", "Eklan", "Ilumak", "Pethra", "Kova",
                 "Nalu", "Tarrok"]
GOLIATH_LAST = ["Stonebearer", "Skywatcher", "Peakrunner", "Hornclimber", "Thunderstride", "Rootsmasher"]

TIEFLING_FIRST = ["Azrael", "Damora", "Kelvessa", "Morthai", "Orexa", "Skarn", "Zethra", "Lucan", "Nyxa", "Ekhar",
                  "Rivka", "Barzai"]
TIEFLING_VIRTUE = ["Sorrow", "Ash", "Ember", "Vigil", "Torment", "Hope", "Mercy", "Dirge", "Quiet", "Ruin"]

DRAGONBORN_START = ["Ar", "Bal", "Dor", "Kri", "Med", "Nad", "Pand", "Rho", "Sor", "Tor", "Har", "Kav"]
DRAGONBORN_END = ["jhan", "asar", "inn", "ash", "rash", "arr", "jed", "gar", "ghar", "uun", "esh", "ira"]
DRAGONBORN_CLAN = ["Kethvarr", "Ostrimaar", "Valkashir", "Turmeneth", "Yzarrak", "Ophelkhaan", "Drevassim", "Khorrath"]

AASIMAR_FIRST = ["Aurelia", "Caelum", "Seraphel", "Lumen", "Ithriel", "Solenne", "Arden", "Celestine", "Orrin",
                 "Elandra", "Tavion", "Mirabel"]

GOBLIN_A = ["Muck", "Snib", "Grot", "Skrag", "Nib", "Gub", "Snot", "Rik", "Fleg", "Mug", "Zit", "Wort", "Blig",
            "Krik", "Nog", "Spit", "Grub", "Squee"]
GOBLIN_B = ["worm", "ble", "ch", "nose", "tooth", "gut", "lick", "rat", "toe", "ears", "wick", "ik", "snout",
            "nik", "grub"]
GOBLIN_DEED = ["Two-Knives", "Ratbiter", "the Sneak", "Pot-Licker", "No-Ears", "the Quick", "Bootstealer"]

KOBOLD_START = ["Ki", "Ya", "Ske", "Dra", "Me", "Pa", "Ti", "Ro", "Sni", "Va", "Za", "Kru"]
KOBOLD_END = ["p", "rnik", "ev", "kak", "zik", "lip", "sk", "kit", "rrik", "x", "nik", "ss"]
KOBOLD_DEED = ["Scaleshine", "Trapmaker", "Dragonsworn", "Egg-Guard", "Tunnelnose", "Shinybright"]

HOBGOBLIN_START = ["Dra", "Ke", "Va", "Gra", "Zhu", "Ma", "Tor", "Ruu", "Kha", "Bel"]
HOBGOBLIN_END = ["avik", "sh", "rek", "zhar", "kul", "dok", "vash", "ruk", "gan", "thir"]
HOBGOBLIN_UNIT = ["of the Ninth Banner", "of the Iron Fang", "of the Red Shield", "of the Black Spear",
                  "of the Seventh Legion", "of the Ash Company"]

BUGBEAR_START = ["Hru", "Gru", "Bro", "Ka", "Mu", "Thu", "Va", "Ur"]
BUGBEAR_END = ["k", "mph", "dd", "ga", "ll", "rk", "sk", "ff"]
BUGBEAR_DEED = ["the Quiet", "Sackmaker", "Longarm", "the Unseen", "Nightgrab", "Snapneck"]

GNOLL_START = ["Ghra", "Yee", "Kra", "Gnar", "Hyr", "Rakk", "Shee", "Yip", "Ghol"]
GNOLL_END = ["ak", "kul", "rr", "yap", "nash", "gak", "rik", "ul"]
GNOLL_DEED = ["Bloodmaw", "Bonegnaw", "Carrion-Laugh", "Hidetaker", "Gorebelly"]

GIANT_START = ["Gu", "Bor", "Thra", "Ma", "Ugg", "Dro", "Hul", "Kra", "Og", "Bru"]
GIANT_END = ["mbo", "gash", "ndor", "ruk", "lub", "gar", "thok", "mok", "gorm", "da"]

DRAGON_START = ["Vex", "Ka", "Thal", "Zor", "Ira", "Mor", "Sy", "Ul", "Dra", "Ny", "Qua", "Ser", "Ash", "Vor"]
DRAGON_MID = ["xa", "ri", "the", "lo", "va", "ra", "zu", "ka"]
DRAGON_END = ["rith", "nax", "thys", "vorn", "lyx", "drax", "mire", "zhar", "kesh", "tharion", "sith", "gorax"]

FIEND_START = ["Bal", "Zar", "Mol", "Xer", "Gha", "Ur", "Az", "Bel", "Kor", "Ny", "Sab", "Vor", "Mal", "Ixx"]
FIEND_MID = ["ga", "ro", "zu", "the", "ma", "rek"]
FIEND_END = ["goth", "zul", "ek", "ash", "orath", "ix", "zebub", "uun", "ral", "moth", "gon", "thul"]

HAG_FIRST = ["Auntie", "Granny", "Mother", "Old", "Widow", "Sister"]
HAG_NAME = ["Nettle", "Gristle", "Bramble", "Moldmaw", "Crowfoot", "Toadsbreath", "Hollowbelly", "Rotwhisker",
            "Mildew", "Cinderskin", "Wormwood", "Bogsedge"]

GITH_START = ["Kith", "Zaer", "Vlaa", "Gish", "Ra", "Sirr", "Tyl", "Zer", "Mur", "Qel", "Dak", "Hrr"]
GITH_MID = ["'", "a", "ith", "'ra"]
GITH_END = ["rak", "ith", "zai", "vek", "on", "ath", "issa", "ul", "kai", "yth"]
GITH_DEED = ["of the Silver Sword", "Red-Blade", "of Tu'narath", "the Unbowed", "of Shra'kt'lor", "Dragon-Rider"]
ILLITHID_START = ["Ilv", "Thoon", "Xa", "Zhu", "Qua", "Vhl", "Ssu", "Nyl", "Ghul", "Ixi"]
ILLITHID_MID = ["aa", "ul", "ith", "oo"]
ILLITHID_END = ["ash", "thid", "lhar", "kuul", "ssar", "vool", "zith", "rhul"]
DARK_START = ["Vaer", "Mor", "Sel", "Kas", "Ves", "Ul", "Ar", "Nec", "Ze", "Lu"]
DARK_MID = ["ra", "vi", "the", "mo", "si"]
DARK_END = ["ane", "dros", "thas", "mire", "vane", "lix", "cind", "orath", "zara", "veth"]


def _human():
    first = _pick(HUMAN_FIRST)
    if RNG.random() < 0.15:
        return first, _pick(HUMAN_EPITHET)
    return first, _pick(HUMAN_LAST) if RNG.random() < 0.6 else ""


CULTURES = {
    "human": _human,
    "dwarf": lambda: (_pick(DWARF_FIRST), _pick(DWARF_CLAN)),
    "duergar": lambda: (_pick(DUERGAR_FIRST), _pick(DUERGAR_CLAN)),
    "elf": lambda: (_syllables(ELF_START, ELF_MID, ELF_END), _pick(ELF_LAST) if RNG.random() < 0.5 else ""),
    "drow": lambda: (_syllables(DROW_START, DROW_MID, DROW_END),
                     "of House %s" % _pick(DROW_HOUSE) if RNG.random() < 0.6 else ""),
    "halfling": lambda: (_pick(HALFLING_FIRST), _pick(HALFLING_LAST)),
    "gnome": lambda: (_pick(GNOME_FIRST), _pick(GNOME_LAST)),
    "orc": lambda: (_syllables(ORC_START, [], ORC_END, 0), _pick(ORC_DEED) if RNG.random() < 0.5 else ""),
    "goliath": lambda: (_pick(GOLIATH_FIRST), _pick(GOLIATH_LAST)),
    "tiefling": lambda: ((_pick(TIEFLING_VIRTUE), "") if RNG.random() < 0.3 else (_pick(TIEFLING_FIRST), "")),
    "dragonborn": lambda: (_syllables(DRAGONBORN_START, [], DRAGONBORN_END, 0), _pick(DRAGONBORN_CLAN)),
    "aasimar": lambda: (_pick(AASIMAR_FIRST), _pick(HUMAN_LAST) if RNG.random() < 0.4 else ""),
    "goblin": lambda: (_join(_pick(GOBLIN_A), _pick(GOBLIN_B)).capitalize(),
                       _pick(GOBLIN_DEED) if RNG.random() < 0.25 else ""),
    "kobold": lambda: (_syllables(KOBOLD_START, [], KOBOLD_END, 0),
                       _pick(KOBOLD_DEED) if RNG.random() < 0.35 else ""),
    "hobgoblin": lambda: (_syllables(HOBGOBLIN_START, [], HOBGOBLIN_END, 0), _pick(HOBGOBLIN_UNIT)),
    "bugbear": lambda: (_syllables(BUGBEAR_START, [], BUGBEAR_END, 0), _pick(BUGBEAR_DEED)),
    "gnoll": lambda: (_syllables(GNOLL_START, [], GNOLL_END, 0), _pick(GNOLL_DEED) if RNG.random() < 0.5 else ""),
    "giant": lambda: (_syllables(GIANT_START, [], GIANT_END, 0), ""),
    "dragon": lambda: (_syllables(DRAGON_START, DRAGON_MID, DRAGON_END, 0.4), ""),
    "fiend": lambda: (_syllables(FIEND_START, FIEND_MID, FIEND_END, 0.4), ""),
    "hag": lambda: ("%s %s" % (_pick(HAG_FIRST), _pick(HAG_NAME)), ""),
    "dark": lambda: (_syllables(DARK_START, DARK_MID, DARK_END, 0.4), ""),
    "gith": lambda: (_syllables(GITH_START, GITH_MID, GITH_END, 0.4), _pick(GITH_DEED) if RNG.random() < 0.3 else ""),
    "illithid": lambda: (_syllables(ILLITHID_START, ILLITHID_MID, ILLITHID_END, 0.5), ""),
}


def name_for(culture, titles=()):
    """A fresh (given, surname) pair. titles: honorifics the role may carry (e.g. Sir, Dame)."""
    for _ in range(12):
        given, surname = CULTURES[culture]()
        if titles:
            given = "%s %s" % (_pick(list(titles)), given)
        if len(given) <= MAX_GIVEN:
            return given, surname
    return given[:MAX_GIVEN], surname
