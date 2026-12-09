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
               "Sefton", "Tilda", "Ansel", "Berit", "Cael", "Dunstan", "Elsbet", "Faro", "Gisla", "Heward",
               "Abbott", "Bertram", "Cressida", "Dagna", "Edric", "Falk", "Gwyneth", "Hamund", "Ines",
               "Jarvis", "Kestrel", "Linnet", "Merrick", "Nesta", "Odo", "Perrin", "Quenby", "Ralph", "Sela",
               "Tristram", "Una", "Vesna", "Wilmot", "Yarrow", "Ada", "Bastian", "Clement", "Delphine",
               "Erland", "Frida", "Godric", "Hilde", "Ivo", "Jessamy", "Kit", "Lorcan", "Mabel", "Nicolo",
               "Orla", "Piers", "Rosalind", "Simeon", "Thea", "Ulric", "Verity", "Warin", "Alys", "Benedict",
               "Cora", "Elowen", "Fulke", "Greer", "Hugo", "Idony", "Jory", "Kenric", "Lettice", "Matthias",
               "Noll", "Osbert", "Philippa", "Rafe", "Sybil", "Tobias", "Wystan"]
HUMAN_LAST = ["Marlowe", "Holloway", "Varrow", "Thorne", "Ashgrove", "Blackwood", "Fairweather", "Greaves",
              "Hartley", "Kettering", "Lockridge", "Morrow", "Penhallow", "Quill", "Redfern", "Stroud", "Tallow",
              "Underhill", "Vance", "Whitlock", "Ambry", "Brindle", "Coldwell", "Dunmore", "Elwood", "Fenwick",
              "Ashby", "Barrow", "Cadwell", "Draycott", "Everleigh", "Foxley", "Gale", "Harrow", "Ivers",
              "Jessop", "Kemble", "Lark", "Mayhew", "Nettleton", "Orme", "Pryce", "Radley", "Sallow",
              "Thatcher", "Upton", "Verney", "Wakefield", "Yardley", "Brackwater", "Cinderby", "Dimmock",
              "Eastwick", "Farrow", "Gorse", "Hythe", "Ingle", "Kersey", "Loxley", "Mallory", "Northcott",
              "Oakes", "Pellew", "Rook", "Shale", "Tarrant"]
HUMAN_EPITHET = ["the Grey", "the Bold", "the Ashen", "the Quiet", "the Younger", "the Elder", "One-Eye",
                 "the Lame", "the Red", "the Pale", "Longshanks", "the Hound",
                 "the Wanderer", "Half-Hand", "the Unlucky", "the Patient", "Ironside", "the Fox",
                 "Grimward", "the Sly", "Two-Swords", "the Scarred", "Lanternless", "the Deep-Born",
                 "Coinbiter", "the Silent", "Stormcaller", "the Unbroken"]

DWARF_FIRST = ["Brannoc", "Hilde", "Thrask", "Durgan", "Ragna", "Borvik", "Bekka", "Kordrin", "Thyra", "Gundar",
               "Morna", "Dagny", "Hrothen", "Ilse", "Varn", "Torvald", "Esk", "Grimna", "Daggur", "Sigrun",
               "Baldrek", "Ketta", "Ostrun", "Odda", "Helmar",
               "Adrik", "Bruenna", "Dolgrin", "Eberk", "Finellen", "Gardain", "Harbek", "Kathra", "Lunn",
               "Mardred", "Orsik", "Riswynn", "Tordek", "Vistra", "Bardryn", "Dagnal", "Eldeth", "Gunnloda",
               "Helja", "Kristryd", "Liftrasa", "Morgran", "Rangrim", "Sannl", "Torbera", "Veit", "Whurbin",
               "Barendd", "Falkrunn"]
DWARF_CLAN = ["Ironvein", "Stoneharrow", "Cindergrip", "Deepdelve", "Coalbeard", "Anvilson", "Hammerfall",
              "Granitehand", "Copperkettle", "Blackforge", "Flintmantle", "Goldfist", "Ashbrow", "Rockseeker",
              "Battlehammer", "Brawnanvil", "Dankil", "Fireforge", "Frostbeard", "Gorunn", "Holderhek",
              "Loderr", "Lutgehr", "Rumnaheim", "Strakeln", "Torunn", "Ungart", "Axebiter", "Brightvein",
              "Deepmantle", "Emberhold", "Ironmantle", "Orecutter", "Stonewhistle"]
DUERGAR_FIRST = ["Thrask", "Vorga", "Grell", "Mordak", "Sathra", "Duskar", "Kelgar", "Ulda", "Zorn", "Brask",
                 "Hrima", "Vekk", "Graznik", "Olgra", "Durn",
                 "Ashka", "Brokk", "Drazzt", "Gethra", "Harsk", "Ivrek", "Jorrun", "Kruga", "Lorzen",
                 "Mazga", "Nurd", "Orska", "Pulrek", "Rakka", "Skorn", "Thurga", "Vorrik", "Yazra", "Zhelk",
                 "Gorvek"]
DUERGAR_CLAN = ["Cindergrip", "Gloomhammer", "Ashvein", "Grimslag", "Darkanvil", "Soothammer", "Ironmaw",
                "Cinderhelm", "Slagborn", "Duskdelve",
                "Gravelgut", "Ironsoot", "Blackslag", "Coalgrudge", "Hollowhammer", "Grudgeborn",
                "Shadowforge", "Ashmantle", "Slagbrow", "Cinderthrall", "Deepgrudge", "Murkvein"]

ELF_START = ["Ae", "Cal", "Ela", "Fae", "Gal", "Il", "Lae", "Mae", "Ny", "Quel", "Sae", "Tha", "Vae", "Ys",
             "Ad", "Bel", "Cor", "Dae", "Ere", "Fen", "Hal", "Ith", "Jae", "Kel", "Lor", "Nai", "Ol", "Rae",
             "Shan", "Tal", "Ula", "Val", "Yel", "Ari"]
ELF_MID = ["la", "ri", "na", "the", "va", "li", "ro",
           "an", "el", "is", "ae", "ow", "ir", "ea"]
ELF_END = ["ndra", "rion", "wyn", "lis", "thas", "riel", "nor", "lian", "vyre", "dril", "sha", "ra",
           "dor", "ith", "wen", "sar", "ael", "mir", "drel", "lan", "neth", "vian", "rae", "thil"]
ELF_LAST = ["Moonwhisper", "Silverfrond", "Dawnbrook", "Starbloom", "Nightbreeze", "Willowmere", "Ambermist",
            "Amakiir", "Galanodel", "Holimion", "Liadon", "Meliamne", "Nailo", "Siannodel", "Xiloscient",
            "Brightleaf", "Duskwalker", "Evenwood", "Gladefire", "Leafsong", "Moonshadow", "Sunfall"]

DROW_START = ["Zi", "Vel", "Ilz", "Nhal", "Quav", "Sz", "Vhae", "Ky", "Xun", "Ryl", "Ilph", "Jhae", "Mal", "Zes",
              "Ar", "Bae", "Dri", "Eli", "Gul", "Hal", "Ilv", "Lil", "Mer", "Nym", "Pha", "Rhy", "Sab",
              "Tri", "Uly", "Vir"]
DROW_MID = ["re", "ky", "la", "ri", "zay", "lith", "ra"]
DROW_END = ["elle", "kyth", "rra", "zzt", "ndra", "lyn", "thra", "ryn", "vae", "ziira", "dril", "nath",
            "istra", "zzar", "yrra", "aun", "olth", "viir", "dyl", "ssra", "eth", "lara", "zael", "ndyl"]
DROW_HOUSE = ["Vhaelor", "Ilzarr", "Xarvenn", "Szelruth", "Duskryn", "Olvaeth", "Rilsath", "Zauvren", "Nhaeloth",
              "Qelvyre", "Myrrseth", "Kh'zaldra",
              "Baenvyre", "Do'Valsyn", "Faen'tlab", "Hunzrin", "Melarn", "Mizzrym", "Oblodra", "Tlabbar",
              "Xorlarrin", "Auvryndar", "Despana", "Kenafin"]

HALFLING_FIRST = ["Pip", "Tansy", "Bilbert", "Rosa", "Hob", "Daisy", "Tuck", "Posy", "Finch", "Marigold", "Ned",
                  "Clover", "Wim", "Hazel", "Bramwell", "Poppy", "Larkin", "Junie",
                  "Alton", "Bree", "Callie", "Dimble", "Eldon", "Fern", "Garret", "Hilly", "Kithri", "Lidda",
                  "Merric", "Nedda", "Osborn", "Perrin", "Quickly", "Roscoe", "Seraphina", "Taffy", "Verna",
                  "Wellby", "Arlo", "Bluebell", "Cade", "Dora"]
HALFLING_LAST = ["Applecart", "Puddlefoot", "Barleycorn", "Hearthwhistle", "Copperkettle", "Mossbottom", "Tumbledown",
                 "Brambleberry", "Fernsby", "Honeywell",
                 "Brushgather", "Goodbarrel", "Greenbottle", "Highhill", "Hilltopple", "Leagallow",
                 "Tealeaf", "Thorngage", "Tosscobble", "Underbough", "Bigheart", "Fatrabbit", "Swiftwhistle",
                 "Warmwater"]

GNOME_FIRST = ["Fizwick", "Nim", "Orla", "Bimble", "Zanna", "Tink", "Wrenna", "Gimble", "Pell", "Quinna", "Sprocket",
               "Nixie", "Bodkin", "Tamble", "Widget",
               "Alston", "Boddynock", "Carlin", "Ellywick", "Frug", "Gerbo", "Jebeddo", "Kellen",
               "Loopmottin", "Mardnab", "Namfoodle", "Orryn", "Roondar", "Seebo", "Sindri", "Warryn", "Zook",
               "Breena", "Caramip"]
GNOME_LAST = ["Cogsworth", "Gearwhistle", "Tinkertop", "Fiddlespark", "Glimmerstone", "Spindlewick", "Brasswhirl",
              "Pocketfuse", "Wobblecrank", "Sparkdrum",
              "Beren", "Daergel", "Folkor", "Garrick", "Nackle", "Murnig", "Ningel", "Raulnor", "Scheppen",
              "Timbers", "Turen", "Clockcrank", "Fizzlebang", "Nittlenob", "Wizzlebolt"]

ORC_START = ["Gor", "Ush", "Bra", "Gro", "Kra", "Mog", "Thok", "Zug", "Ruk", "Har", "Gaz", "Dur", "Sha", "Yar",
             "Bol", "Dench", "Feng", "Gell", "Hen", "Imsh", "Keth", "Krusk", "Mhur", "Ront", "Shump",
             "Thokk", "Vola", "Ugg", "Emen", "Ovak"]
ORC_END = ["olf", "ka", "kk", "za", "ash", "uk", "rog", "ga", "dush", "mak", "nag", "rim", "gul", "th",
           "ag", "ug", "oth", "ruk", "gar", "osh", "uz", "rek", "agh", "ok", "ush", "rath"]
ORC_DEED = ["Bonebreaker", "Redtusk", "Skullsplitter", "Ironhide", "Bloodfist", "Grimjaw", "Stonegut",
            "Wolfbane", "Ashborn", "Gutripper", "One-Tusk", "Blackhand",
            "Tuskbiter", "Eye-Gouger", "the Hungry", "Bleeding-Hand", "Many-Arrows", "Gristle-Chewer",
            "Shield-Breaker", "the Unburied", "Fire-Eye", "Long-Stride", "Skin-Taker", "Dark-Howl"]

GOLIATH_FIRST = ["Kaveth", "Thanu", "Gorrak", "Mauni", "Oroth", "Vasha", "Eklan", "Ilumak", "Pethra", "Kova",
                 "Nalu", "Tarrok",
                 "Aukan", "Eglath", "Gae-Al", "Keothi", "Lo-Kag", "Manneo", "Maveith", "Nalla", "Orilo",
                 "Paavu", "Pethani", "Thalai", "Uthal", "Vaunea", "Vimak", "Gauthak"]
GOLIATH_LAST = ["Stonebearer", "Skywatcher", "Peakrunner", "Hornclimber", "Thunderstride", "Rootsmasher",
                "Bearkiller", "Dawncaller", "Fearless", "Flintfinder", "Horncarver", "Keeneye", "Lonehunter",
                "Longleaper", "Threadtwister", "Twice-Orphaned", "Wordpainter"]

TIEFLING_FIRST = ["Azrael", "Damora", "Kelvessa", "Morthai", "Orexa", "Skarn", "Zethra", "Lucan", "Nyxa", "Ekhar",
                  "Rivka", "Barzai",
                  "Akmenos", "Amnon", "Bryseis", "Criella", "Ea", "Iados", "Kallista", "Leucis", "Mordai",
                  "Nemeia", "Orianna", "Pelaios", "Rieta", "Therai", "Valeryn", "Zarek"]
TIEFLING_VIRTUE = ["Sorrow", "Ash", "Ember", "Vigil", "Torment", "Hope", "Mercy", "Dirge", "Quiet", "Ruin",
                   "Art", "Carrion", "Chant", "Creed", "Despair", "Excellence", "Fear", "Glory", "Ideal",
                   "Music", "Nowhere", "Open", "Poetry", "Random", "Reverence", "Weary"]

DRAGONBORN_START = ["Ar", "Bal", "Dor", "Kri", "Med", "Nad", "Pand", "Rho", "Sor", "Tor", "Har", "Kav",
                    "Ghe", "Mis", "Qar", "Shed", "Tarh", "Vy", "Ali", "Bir", "Daar", "Fhar", "Kal", "Raia"]
DRAGONBORN_END = ["jhan", "asar", "inn", "ash", "rash", "arr", "jed", "gar", "ghar", "uun", "esh", "ira",
                  "sh", "ann", "aash", "ora", "thas", "lor", "dar", "ias", "nax", "jir"]
DRAGONBORN_CLAN = ["Kethvarr", "Ostrimaar", "Valkashir", "Turmeneth", "Yzarrak", "Ophelkhaan", "Drevassim", "Khorrath",
                   "Clethtinth", "Daardendrian", "Delmirev", "Drachedandion", "Fenkenkabra", "Kepeshkmolik",
                   "Kerrhylon", "Kimbatuul", "Linxakasen", "Myastan", "Nemmonis", "Norixius"]

AASIMAR_FIRST = ["Aurelia", "Caelum", "Seraphel", "Lumen", "Ithriel", "Solenne", "Arden", "Celestine", "Orrin",
                 "Elandra", "Tavion", "Mirabel",
                 "Adriel", "Bellatrix", "Castiel", "Dawnra", "Evander", "Halia", "Imrael", "Jophiel",
                 "Lucien", "Nyriel", "Raziel", "Sariel", "Uriela", "Zadkiel"]

GOBLIN_A = ["Muck", "Snib", "Grot", "Skrag", "Nib", "Gub", "Snot", "Rik", "Fleg", "Mug", "Zit", "Wort", "Blig",
            "Krik", "Nog", "Spit", "Grub", "Squee",
            "Bog", "Drib", "Gnaw", "Kib", "Lug", "Mog", "Plib", "Rot", "Scab", "Tik", "Wib", "Yik", "Zog",
            "Fizz", "Glub", "Snik", "Rok", "Blat"]
GOBLIN_B = ["worm", "ble", "ch", "nose", "tooth", "gut", "lick", "rat", "toe", "ears", "wick", "ik", "snout",
            "nik", "grub",
            "face", "snot", "bit", "foot", "gob", "rag", "stub", "wort", "knuckle", "tail", "mouth", "scab",
            "tick", "bottle"]
GOBLIN_DEED = ["Two-Knives", "Ratbiter", "the Sneak", "Pot-Licker", "No-Ears", "the Quick", "Bootstealer",
               "Stinkfoot", "the Clever", "Big-Ears", "Cave-King", "Sneakythief", "Bitesalot",
               "the Unwashed", "Fireplay", "Rocksucker", "Lamp-Eater"]

KOBOLD_START = ["Ki", "Ya", "Ske", "Dra", "Me", "Pa", "Ti", "Ro", "Sni", "Va", "Za", "Kru",
                "Arr", "Bik", "Deek", "Eep", "Gix", "Hiss", "Irk", "Jik", "Lix", "Mek", "Nyx", "Ozz", "Rix",
                "Sik", "Tok", "Vex"]
KOBOLD_END = ["p", "rnik", "ev", "kak", "zik", "lip", "sk", "kit", "rrik", "x", "nik", "ss",
              "ak", "eep", "ix", "ok", "rik", "sa", "tek", "yip", "zz", "ra", "dak", "ree"]
KOBOLD_DEED = ["Scaleshine", "Trapmaker", "Dragonsworn", "Egg-Guard", "Tunnelnose", "Shinybright",
               "Trapwise", "Shinyfinder", "Bigtail", "Dragonblessed", "Rockthrower", "Mine-Boss",
               "Wyrmtongue", "Firebelly", "Ceiling-Runner", "Egg-Keeper"]

HOBGOBLIN_START = ["Dra", "Ke", "Va", "Gra", "Zhu", "Ma", "Tor", "Ruu", "Kha", "Bel",
                   "Akh", "Drez", "Ghul", "Hrul", "Krav", "Mar", "Nek", "Sav", "Thrak", "Vor", "Zek", "Yaz"]
HOBGOBLIN_END = ["avik", "sh", "rek", "zhar", "kul", "dok", "vash", "ruk", "gan", "thir",
                 "avor", "esh", "ok", "ruun", "tash", "ukk", "vir", "zek", "ghan", "dar"]
HOBGOBLIN_UNIT = ["of the Ninth Banner", "of the Iron Fang", "of the Red Shield", "of the Black Spear",
                  "of the Seventh Legion", "of the Ash Company",
                  "of the Third Spear", "of the Broken Hill", "of the Burning Banner", "of the Iron Tide",
                  "of the Hollow Crown", "of the Tenth Company", "of the Bloodied Standard",
                  "of the Silent Drum"]

BUGBEAR_START = ["Hru", "Gru", "Bro", "Ka", "Mu", "Thu", "Va", "Ur",
                 "Bru", "Dro", "Gul", "Hoo", "Kor", "Lum", "Mok", "Shu", "Tro", "Wu"]
BUGBEAR_END = ["k", "mph", "dd", "ga", "ll", "rk", "sk", "ff",
               "bb", "gg", "nk", "rr", "sh", "th", "ul", "zz"]
BUGBEAR_DEED = ["the Quiet", "Sackmaker", "Longarm", "the Unseen", "Nightgrab", "Snapneck",
                "Bagfoot", "the Patient", "Skullcap", "Quietstep", "the Lurker", "Doorbreaker",
                "Neckwringer", "Gladhand"]

GNOLL_START = ["Ghra", "Yee", "Kra", "Gnar", "Hyr", "Rakk", "Shee", "Yip", "Ghol",
               "Ark", "Bhaa", "Drek", "Gnaa", "Hukk", "Kree", "Laak", "Muuk", "Rhee", "Tuuk", "Vrak", "Yuuk"]
GNOLL_END = ["ak", "kul", "rr", "yap", "nash", "gak", "rik", "ul",
             "ah", "ek", "ka", "rak", "ukk", "yip", "oo", "ash", "ik", "ghul"]
GNOLL_DEED = ["Bloodmaw", "Bonegnaw", "Carrion-Laugh", "Hidetaker", "Gorebelly",
              "Marrow-Licker", "the Cackler", "Grave-Digger", "Ribcracker", "Fang-Mother", "Scraps",
              "the Starved", "Flesh-Gnawer", "Dust-Runner"]

GIANT_START = ["Gu", "Bor", "Thra", "Ma", "Ugg", "Dro", "Hul", "Kra", "Og", "Bru",
               "Ag", "Bel", "Dur", "Fel", "Gor", "Hroth", "Jor", "Kal", "Mur", "Nar", "Ror", "Tor", "Ulg",
               "Vas"]
GIANT_END = ["mbo", "gash", "ndor", "ruk", "lub", "gar", "thok", "mok", "gorm", "da",
             "ak", "ath", "drum", "fang", "gun", "helm", "mar", "nek", "rak", "stone", "tusk", "ulf"]

DRAGON_START = ["Vex", "Ka", "Thal", "Zor", "Ira", "Mor", "Sy", "Ul", "Dra", "Ny", "Qua", "Ser", "Ash", "Vor",
                "Ad", "Bryn", "Cyr", "Dol", "Ere", "Fyr", "Glau", "Hal", "Ith", "Kal", "Lith", "Ophi", "Rha",
                "Thur", "Valk", "Xan"]
DRAGON_MID = ["xa", "ri", "the", "lo", "va", "ra", "zu", "ka",
              "ae", "ix", "or", "um", "ys", "al"]
DRAGON_END = ["rith", "nax", "thys", "vorn", "lyx", "drax", "mire", "zhar", "kesh", "tharion", "sith", "gorax",
              "arax", "ilith", "ozar", "sorr", "thrax", "undar", "vexis", "yrn", "zyx", "ulon", "ayrth",
              "ondrix"]

FIEND_START = ["Bal", "Zar", "Mol", "Xer", "Gha", "Ur", "Az", "Bel", "Kor", "Ny", "Sab", "Vor", "Mal", "Ixx",
               "Agh", "Bae", "Dra", "Eph", "Gor", "Hax", "Ith", "Jub", "Lil", "Mam", "Nax", "Ory", "Paz",
               "Ruz", "Shu", "Thal"]
FIEND_MID = ["ga", "ro", "zu", "the", "ma", "rek",
             "ba", "li", "xa", "no", "du", "ri"]
FIEND_END = ["goth", "zul", "ek", "ash", "orath", "ix", "zebub", "uun", "ral", "moth", "gon", "thul",
             "aroth", "biel", "dex", "eus", "grax", "ileth", "oz", "phon", "rax", "sath", "teth", "vyr"]

HAG_FIRST = ["Auntie", "Granny", "Mother", "Old", "Widow", "Sister",
             "Mama", "Dame", "Grandmother", "Cousin", "Nana", "Mistress"]
HAG_NAME = ["Nettle", "Gristle", "Bramble", "Moldmaw", "Crowfoot", "Toadsbreath", "Hollowbelly", "Rotwhisker",
            "Mildew", "Cinderskin", "Wormwood", "Bogsedge",
            "Thistlewick", "Ditchwater", "Blackbriar", "Pinchpenny", "Ravenmaw", "Sourmilk", "Mosscloak",
            "Bleakbone", "Nightshade", "Ratfang", "Saltwhisper", "Grubtongue", "Pickleskin", "Wartwillow"]

GITH_START = ["Kith", "Zaer", "Vlaa", "Gish", "Ra", "Sirr", "Tyl", "Zer", "Mur", "Qel", "Dak", "Hrr",
              "Ai", "Bel", "Dur", "Esh", "Gaa", "Jhe", "Lae", "Ny", "Ozz", "Sha", "Tav", "Vir"]
GITH_MID = ["'", "a", "ith", "'ra"]
GITH_END = ["rak", "ith", "zai", "vek", "on", "ath", "issa", "ul", "kai", "yth",
            "zir", "ak", "eth", "ra", "ahn", "lith", "ruuk", "za", "ghon", "iss"]
GITH_DEED = ["of the Silver Sword", "Red-Blade", "of Tu'narath", "the Unbowed", "of Shra'kt'lor", "Dragon-Rider",
             "Star-Blade", "the Psion", "of the Astral Sea", "Lich-Hunter", "Mind-Sworn", "the Relentless",
             "of the Black Ship", "the Queen's Hand"]
ILLITHID_START = ["Ilv", "Thoon", "Xa", "Zhu", "Qua", "Vhl", "Ssu", "Nyl", "Ghul", "Ixi",
                  "Ssa", "Thu", "Qhu", "Zyl", "Oor", "Mhl", "Khth", "Vyx", "Hlu", "Ruu"]
ILLITHID_MID = ["aa", "ul", "ith", "oo"]
ILLITHID_END = ["ash", "thid", "lhar", "kuul", "ssar", "vool", "zith", "rhul",
                "ool", "ithar", "zuul", "lhyr", "vaash", "qoth", "nuun", "shil"]
DARK_START = ["Vaer", "Mor", "Sel", "Kas", "Ves", "Ul", "Ar", "Nec", "Ze", "Lu",
              "Ash", "Bel", "Cor", "Dra", "Eld", "Fal", "Gri", "Hel", "Iz", "Kra", "Mal", "Nyx", "Ost",
              "Rav", "Sar", "Thor"]
DARK_MID = ["ra", "vi", "the", "mo", "si",
            "ga", "no", "xi", "ur", "ae"]
DARK_END = ["ane", "dros", "thas", "mire", "vane", "lix", "cind", "orath", "zara", "veth",
            "ack", "bane", "crow", "dred", "ghast", "ith", "lor", "murk", "on", "rath", "skull", "vex"]


# ---- peoples from the newer bestiaries
XVART_START = ["Ix", "Snee", "Pud", "Vik", "Blix", "Nub", "Zee", "Grib", "Tuk", "Wex", "Skee", "Lub"]
XVART_END = ["it", "zle", "nik", "op", "rik", "sy", "ub", "eek", "it", "wix"]
XVART_DEED = ["of Raxivort", "Bat-Friend", "the Blue", "Shiny-Grabber", "Rat-Rider"]
GRUNG_START = ["Gub", "Ploo", "Ribb", "Tadd", "Kwo", "Muu", "Brr", "Glo", "Skwee", "Fen"]
GRUNG_END = ["it", "lup", "bok", "ik", "ga", "loop", "ub", "eep"]
GRUNG_CASTE = ["the Green", "the Blue", "the Purple", "the Red", "the Orange", "the Gold"]
YUANTI_START = ["Sss", "Asth", "Hiss", "Zehr", "Ssil", "Kaa", "Nyth", "Shal", "Vesh", "Ess", "Tlah", "Zhal"]
YUANTI_MID = ["a", "ith", "ess", "u"]
YUANTI_END = ["ra", "tha", "zir", "sath", "lith", "ssa", "nar", "khet", "zeth", "ash"]
YUANTI_TEMPLE = ["of the Coiled Throne", "of Sseth's Shadow", "of the Sunken Temple", "the Scaled", "Venomtongue",
                 "of the Seven Fangs"]
DERRO_START = ["Gib", "Nib", "Zak", "Mur", "Skiv", "Dob", "Kel", "Fip", "Tov", "Gruz"]
DERRO_END = ["bet", "nob", "izzle", "uck", "rim", "ix", "ock", "lin"]
DERRO_DEED = ["the Mad", "Who-Hears-Stars", "Gibbermouth", "Ever-Laughing", "Needlefingers", "the Sane (so he says)"]
FIRENEWT_START = ["Ssor", "Kael", "Pyr", "Zuth", "Ign", "Mag", "Sul", "Vul", "Esh", "Tha"]
FIRENEWT_END = ["ax", "iss", "ox", "rek", "uth", "an", "ish", "or"]
TORTLE_FIRST = ["Baka", "Damu", "Gar", "Jappa", "Kinlek", "Krull", "Lim", "Lop", "Nortle", "Nulka", "Olo", "Ploqwat",
                "Quee", "Queg", "Quott", "Sunny", "Tibor", "Ubo", "Uhok", "Wabu", "Xelbi", "Yog"]
GIFF_FIRST = ["Colonel", "Major", "Captain", "Sergeant", "Corporal", "Lieutenant"]
GIFF_NAME = ["Bumbershoot", "Thunderbore", "Blusterby", "Powderhorn", "Harrumph", "Bellows", "Brassbuckle",
             "Whiskerwick", "Gunnersby", "Ramrod", "Hipworth", "Flintlock"]
FEY_START = ["Bram", "Thistle", "Moss", "Bri", "Ash", "Hollo", "Nettle", "Wil", "Rue", "Sorrel", "Briar", "Dew"]
FEY_MID = ["ble", "wick", "y"]
FEY_END = ["kin", "cap", "wing", "foot", "thorn", "bell", "shade", "whistle", "mote", "root"]
FEY_TITLE = ["of the Gloaming", "of the Thorn Court", "Who-Dances", "the Unseelie", "of the Bright Ring",
             "Mischief-Maker"]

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
    "xvart": lambda: (_syllables(XVART_START, [], XVART_END, 0), _pick(XVART_DEED) if RNG.random() < 0.3 else ""),
    "grung": lambda: (_syllables(GRUNG_START, [], GRUNG_END, 0), _pick(GRUNG_CASTE) if RNG.random() < 0.5 else ""),
    "yuanti": lambda: (_syllables(YUANTI_START, YUANTI_MID, YUANTI_END, 0.4),
                       _pick(YUANTI_TEMPLE) if RNG.random() < 0.5 else ""),
    "derro": lambda: (_syllables(DERRO_START, [], DERRO_END, 0), _pick(DERRO_DEED) if RNG.random() < 0.4 else ""),
    "firenewt": lambda: (_syllables(FIRENEWT_START, [], FIRENEWT_END, 0), ""),
    "tortle": lambda: (_pick(TORTLE_FIRST), ""),
    "giff": lambda: ("%s %s" % (_pick(GIFF_FIRST), _pick(GIFF_NAME)), ""),
    "fey": lambda: (_syllables(FEY_START, FEY_MID, FEY_END, 0.3), _pick(FEY_TITLE) if RNG.random() < 0.3 else ""),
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
