"""Параметры conf.properties и таблицы глифов — данные порта."""

# --- параметры conf.properties (значения по умолчанию джара) -----------------
MAX_LINE_LENGTH = 55
MIN_LINE_LENGTH = 15
LINES_TO_CREATE = 4300
LINES_PER_PAGE = 29
MAX_REPEAT_COUNT = 3
RANDOM_SEED = 19
INITIAL_LINES = (("pchal shal shorchdy okeor okain shedy pchedy qotchedy "
                 "qotar ol lkar"),)

ADD_REMOVE_PROBABILITY = 20
COMBINE_SPLIT_PROBABILITY = 30
REUSE_LAST_PROBABILITY = 10
COMBINED_DISMISS_PROBABILITY = 30
SAME_POSITION_PROBABILITY = 28
PARAGRAPH_INITIAL_PROBABILITY = 70
PARAGRAPH_STARTS_WITH_GALLOW = 94
SUGGESTIONS_PROBABILITY = 40
I_MIN_PERCENTAGE = 0.20
DY_MIN_PERCENTAGE = 0.25
OL_MIN_PERCENTAGE = 0.25
USE_WORD_FINAL_SUBSTITUTIONS = True
CURRIER = "B"  # в начальной строке есть «ed» — Config выставляет B

# --- глифы -------------------------------------------------------------------
GALLOWS = ("k", "t", "p", "f")
LINE_INITIAL_GLYPHS = ("o", "y", "d", "s")
LINE_FINAL_GLYPHS = ("m", "g")
OL_GLYPHS = ("ol", "al", "or", "ar")
DY_GLYPH = "dy"

# Java обходит HashMap ключей в порядке корзин. Для разбора слова важен только
# порядок лигатур: «ckh» стоит раньше «ckhh», поэтому ckhh = {ckh}{h}.
LIGATURES = ("ckh", "eee", "ckhh", "ikh", "iim", "iil", "iin", "iis", "iir",
             "dy", "sh", "cth", "ete", "og", "cph", "ith", "ol", "qo", "om",
             "cthh", "ee", "iph", "or", "il", "cfh", "im", "ch", "in", "ag",
             "ir", "ifh", "is", "al", "am", "cs", "ar", "iiil", "iiin", "iiim",
             "iiir", "iiis", "eke")

# Порядок ключей combinableLigature в Java: {ar, al, or, ol}.
COMBINABLE_ORDER = ("ar", "al", "or", "ol")
COMBINABLE = frozenset(COMBINABLE_ORDER)
# allCombinableLigature в Java: {ar, al, or, am, ol, om}.
ALL_COMBINABLE_ORDER = ("ar", "al", "or", "am", "ol", "om")
ALL_COMBINABLE = frozenset(ALL_COMBINABLE_ORDER)

# --- таблицы замен (Glyph.java) ---------------------------------------------
# ключ -> [(токены, вероятность), ...]; вероятность — верхняя граница rand(100).
SUBSTITUTIONS = {
    "k": ((("t",), 77), (("p",), 94), (("f",), 100)),
    "t": ((("k",), 84), (("p",), 96), (("f",), 100)),
    "p": ((("k",), 59), (("t",), 97), (("f",), 100)),
    "f": ((("k",), 56), (("t",), 92), (("p",), 100)),

    "in": ((("n",), 8), (("iin",), 84), (("iiin",), 87), (("ir",), 97),
           (("iir",), 98), (("iis",), 99), (("il",), 100)),
    "iin": ((("n",), 13), (("in",), 70), (("iiin",), 74), (("ir",), 92),
            (("iir",), 97), (("is",), 99), (("il",), 100)),
    "iiin": ((("n",), 6), (("in",), 31), (("iin",), 90), (("ir",), 98),
             (("iir",), 100)),

    "ir": ((("r",), 6), (("in",), 33), (("iin",), 95), (("iiin",), 97),
           (("iir",), 99), (("iiir",), 100)),
    "iir": ((("r",), 6), (("in",), 30), (("iin",), 89), (("iiin",), 91),
            (("ir",), 99), (("iiir",), 100)),
    "iiir": ((("ir",), 90), (("iir",), 100)),

    "is": ((("in",), 50), (("iis",), 100)),
    "iis": ((("iin",), 50), (("is",), 100)),

    "il": ((("in",), 50), (("iil",), 100)),
    "iil": ((("iin",), 50), (("il",), 99), (("iiil",), 100)),
    "iiil": ((("il",), 66), (("iil",), 100)),

    "im": ((("in",), 30), (("iin",), 100)),
    "iim": ((("in",), 30), (("iin",), 100)),
    "iiim": ((("in",), 30), (("iin",), 100)),

    "om": ((("ol",), 45), (("or",), 94), (("og",), 98), (("omg",), 100)),
    "am": ((("al",), 45), (("ar",), 94), (("ag",), 98), (("amg",), 100)),
    "og": ((("or",), 30), (("al",), 63), (("ar",), 100)),
    "ag": ((("ol",), 48), (("or",), 72), (("ar",), 100)),

    "ol": ((("or",), 30), (("al",), 63), (("ar",), 100)),
    "or": ((("ol",), 47), (("al",), 73), (("ar",), 100)),
    "al": ((("ol",), 48), (("or",), 72), (("ar",), 100)),
    "ar": ((("ol",), 49), (("or",), 73), (("al",), 100)),

    "e": ((("e",), 50), (("ee",), 99), (("eee",), 100)),
    "ee": ((("ch",), 40), (("ch", "e"), 50), (("e",), 98), (("eee",), 100)),
    "eee": ((("ch",), 10), (("ch", "e"), 20), (("ee",), 65), (("e",), 100)),

    "ch": ((("ee",), 10), (("ch", "e"), 20), (("sh",), 90), (("ckh",), 97),
           (("cth",), 100)),
    "sh": ((("ee",), 10), (("ch",), 90), (("ckh",), 97), (("cth",), 100)),

    "ckh": ((("cth",), 30), (("k", "ch"), 50), (("t", "ch"), 70),
            (("eke",), 72), (("ete",), 74), (("cph",), 78), (("ch",), 100)),
    "cth": ((("ckh",), 30), (("k", "ch"), 50), (("t", "ch"), 70),
            (("eke",), 72), (("ete",), 74), (("cph",), 78), (("cfh",), 80),
            (("ch",), 100)),

    "cs": ((("sh",), 100),),

    "ckhh": ((("ckh",), 100),),
    "cthh": ((("cth",), 100),),

    "ikh": ((("ckh",), 100),),
    "ith": ((("cth",), 100),),
    "iph": ((("cph",), 100),),
    "ifh": ((("cfh",), 100),),

    "eke": ((("ckh",), 30), (("cth",), 50), (("k", "ee"), 56),
            (("t", "ee"), 60), (("ete",), 65), (("ee",), 100)),
    "ete": ((("ckh",), 30), (("cth",), 50), (("k", "ee"), 56),
            (("t", "ee"), 60), (("eke",), 65), (("ee",), 100)),

    "cph": ((("ckh",), 40), (("cth",), 75), (("cfh",), 80), (("ch",), 100)),
    "cfh": ((("ckh",), 40), (("cth",), 75), (("cph",), 80), (("ch",), 100)),

    "y": ((("o",), 100),),
    "o": ((("y",), 100),),

    "n": ((("r",), 50), (("in",), 63), (("iin",), 100)),
    "l": ((("r",), 100),),
    "r": ((("r",), 50), (("s",), 100)),
    "g": ((("m",), 100),),
    "s": ((("r",), 75), (("d",), 100)),
    "d": ((("d",), 90), (("s",), 100)),
    "a": ((("a",), 98), (("o",), 100)),
    "qo": ((("o",), 80), (("y",), 100)),
}

# замена последнего токена слова (в конце строки)
COMBINABLE_FINAL_SUBSTITUTIONS = {
    "om": ((("o",), 8), (("y",), 30), (("ol",), 75), (("or",), 100)),
    "am": ((("o",), 4), (("y",), 30), (("al",), 70), (("ar",), 100)),
    "og": ((("o",), 8), (("y",), 30), (("or",), 55), (("al",), 80),
           (("ar",), 100)),
    "ag": ((("o",), 4), (("y",), 30), (("ol",), 65), (("or",), 80),
           (("ar",), 100)),

    "ol": ((("o",), 8), (("y",), 30), (("or",), 54), (("al",), 81),
           (("ar",), 100)),
    "or": ((("o",), 8), (("y",), 30), (("ol",), 63), (("al",), 81),
           (("ar",), 100)),
    "al": ((("o",), 4), (("y",), 30), (("ol",), 64), (("or",), 81),
           (("ar",), 100)),
    "ar": ((("o",), 4), (("y",), 30), (("ol",), 64), (("or",), 82),
           (("al",), 100)),

    "y": ((("o",), 20), (("ol",), 44), (("or",), 60), (("al",), 75),
          (("ar",), 100)),
    "o": ((("y",), 20), (("ol",), 44), (("or",), 60), (("al",), 75),
          (("ar",), 100)),

    "d": ((("dy",), 70), (("d",), 100)),
    "dy": ((("d",), 10), (("dy",), 100)),
}

FINAL_LINE_REPLACEMENTS = {
    "ol": "om", "or": "om", "al": "am", "ar": "am",
    "om": "og", "am": "ag", "im": "mg", "in": "n", "iin": "im", "iiin": "im",
}

INGROUP_GLYPH_REPLACEMENTS = {
    "y": "o", "m": "r", "g": "r", "n": "r",
    "in": "ir", "iin": "iir", "dy": "da",
}

GROUP_FINAL_GLYPH_REPLACEMENTS = {
    "o": "y", "a": "y", "k": "t", "t": "k", "p": "f", "f": "p",
}

# какие токены можно поставить перед началом слова
PREFIX_GLYPHS = {
    "l": ("k", "t", "p", "f", "d", "ch", "sh", "o", "a", "e", "i", "o"),
    "o": ("k", "t", "p", "f", "d", "ch", "sh"),
    "y": ("k", "t", "p", "f", "d", "ch", "sh"),
    "ch": ("k", "t", "p", "f", "d", "ol", "or", "al", "ar"),
    "sh": ("k", "t", "p", "f", "d", "ol", "or", "al", "ar"),
    "q": (),
    "d": ("a",),
    "x": ("ol", "or", "al", "ar"),
}

# что удалить из начала второго слова при склейке после лигатуры
COMBINABLE_REMOVE = {
    "ol": ("l", "r", "s"), "al": ("l", "r", "s"),
    "or": ("l", "r", "s"), "ar": ("l", "r", "s"),
    "om": ("l", "r", "s"), "am": ("l", "r", "s"),
}

# --- CurveLineCanFollow: наборы токенов -------------------------------------
START_GLYPHS = ("qo", "a", "o", "y", "c", "s", "d", "k", "t", "p", "f", "x")
FINAL_GLYPHS = ("y", "n", "l", "r", "s", "d", "m", "g", "x")

CC_TOKENS = ("e", "h", "d", "s", "y", "o", "ch", "sh", "ckh", "cth", "cph",
             "cfh", "al", "ol", "x", "l")
C_FINAL_TOKENS = ("d", "g", "o", "y", "dy", "s", "om", "am", "og", "ag",
                  "al", "ar", "ol", "or", "x")
CL_TOKENS = ("a",)
LC_TOKENS = ("ikh", "ith", "iph", "ifh")
LL_TOKENS = ("i",)
L_FINAL_TOKENS = ("n", "in", "iin", "iiin", "r", "ir", "iir", "iiir", "m",
                  "im", "iiil", "iil", "il", "iis", "is")
AFTER_GALLOW = ("a", "e", "o", "y", "h", "ch", "sh")
BEFORE_GALLOW = ("", "a", "e", "o", "l", "y", "h")
AOY = ("a", "o", "y")
RMNG = ("r", "m", "n", "g")
