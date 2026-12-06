"""Инвентари слогов: единственное место, где перечислены знаки.

Здесь лежат наборы, из которых строятся колёса, слоговой разбор и шифры.
Свои копии в скриптах запрещены: расхождение на один знак меняет все числа
(и уже меняло).

    from scripts.lib.text.inventory import ONS_FULL, VOW, COD

* `MULTI`, `VOWELS` — слоговой разбор (двух-трёхзнаковые знаки и гласные);
* `ONS_FULL`, `VOW`, `COD` — инвентарь колеса (24 начала, 4 гласные, 7 концов);
* `ONS_BASE`, `COD_BASE` — инвентарь шифровальных схем;
* `ONS_MORPH`, `ONS_DECODE` — наборы для морфемного кода и для декодера.
"""
from scripts.lib.core.canon import MAP  # единственный источник списка глифов

# --- слоговой разбор -------------------------------------------------------
MULTI = [g for g, _code in MAP]   # ["cth", "ckh", "cfh", "cph", "ch", "sh"]
VOWELS = set("aeioy")
LETTERS = "abcdefghijklmnopqrstuvwxyz"  # латиница: остаток инвентаря и нулевые вставки

# --- колесо (генератор) ----------------------------------------------------
ONS_FULL = ["ch", "sh", "qo", "d", "o", "s", "y", "ot", "ok", "ol", "ai", "q",
            "t", "p", "k", "l", "r", "m", "cth", "ckh", "dy", "in", "ar", "al"]
VOW = ["e", "o", "a", "i"]
COD = ["l", "n", "r", "y", "m", "s", ""]

# --- схемы шифрования ------------------------------------------------------
ONS_BASE = ["ch", "sh", "qo", "ok", "ot", "d", "s", "y", "p", "t"]
COD_BASE = ["l", "r", "n", "dy", "ol", "ar", "al", "ey"]

ONS_MORPH = ["", "ch", "sh", "qo", "d", "s", "t", "k", "l", "r"]

# путь по таблице (path1/path2): начала с пустым и концы с dy
ONS_PATH = ["", "qo", "o", "y", "ai", "ot", "ok", "ol", "ch", "sh", "d", "s", "t"]
COD_PATH = ["", "l", "n", "r", "y", "dy", "s", "m"]

# колесо шифровальщика (wheel_cipher)
ONS_CIPHER = ["", "k", "t", "d", "q", "ch", "sh", "l", "r", "s", "m", "n", "p", "ct"]
COD_CIPHER = ["", "y", "n", "l", "r", "m", "s", "d", "dy", "in", "ol", "ar", "or"]
ONS_DECODE = ["", "ch", "sh", "qo", "ok", "ot", "d", "k", "t", "l", "r", "p", "s", "y"]

# --- слово как «префикс + корень + хвост» (колесо, диски) -------------------
# Основной вариант; варианты ниже — уменьшенные наборы, выбранные вручную
# в конкретных экспериментах (см. results/mechanisms/), а не проверенные.
PRE_WHEEL = ["", "qo", "o", "y", "ai", "a", "ot", "ok", "ol", "ch", "sh", "d", "s"]
CORE_WHEEL = ["k", "t", "p", "l", "r", "m", "d", "s", "ch", "sh", "n", "q", "c"]
SUF_WHEEL = ["", "dy", "edy", "aiin", "iin", "ol", "or", "ar", "al", "y", "am",
             "ey", "l", "n", "s"]

PRE_CHAIN = ["", "qo", "o", "y", "ot", "ok", "ol", "ch", "sh", "d", "s", "a"]
CORE_CHAIN = ["k", "t", "l", "r", "m", "d", "s", "ch", "sh", "n", "p"]
SUF_CHAIN = ["", "y", "l", "n", "r", "dy"]
SUF_SEARCH = ["", "y", "l", "n", "r", "dy", "in"]

# --- прочее, что повторялось по файлам -------------------------------------
NUCLEI = ["o", "e", "a", "i"]                 # гласная-ядро слога
ARROWS = ["\u2192", "\u2193", "\u2197", "\u2198", "\u2191"]  # → ↓ ↗ ↘ ↑
RHYMES = ["a", "o", "iin", "edy", "ey", "ol"]  # концовки кодов декодера

# --- таблица путей: номер строки для знака --------------------------------
RC = {"k": 0, "t": 1, "p": 2, "l": 3, "r": 4, "m": 5, "d": 6, "s": 7, "h": 8,
      "n": 9, "y": 10, "e": 11, "a": 11, "o": 11, "i": 11}
SYL_PATH = ["qo", "ok", "ol", "ot", "ai", "ch", "sh", "dy", "ke", "ko", "ka",
            "ki", "te", "to", "ta", "ti", "pe", "po", "pa", "pi", "le", "lo",
            "la", "li", "re", "ro", "ra", "ri", "me", "mo", "ma", "mi", "de",
            "do", "da", "di", "se", "so", "sa", "si"]

# --- колесо: с чего начинать после данного конца --------------------------
TABLE_START = {"r": "a", "s": "a", "o": "l", "l": "k", "d": "y", "t": "o"}
AVOID_START = {"y": "a"}

# --- алфавит EVA и гласные --------------------------------------------------
EVA_ALPHABET = "abcdefghilmnopqrstuvx"   # 21 знак: нет j, k? (k есть), w, z
LATIN_ALPHABET = "abcdefghilmnopqrstuvz"  # латиница без j/w — для контрольных схем

VOWELS_AEIOU = set("aeiou")               # для латинских сравнений (есть u)


if __name__ == "__main__":
    print("MULTI     ", " ".join(MULTI))
    print("VOWELS    ", "".join(sorted(VOWELS)))
    print("ONS_FULL  ", len(ONS_FULL), " ".join(ONS_FULL))
    print("VOW/COD   ", " ".join(VOW), "/", " ".join(c or "∅" for c in COD))
    print("ONS_BASE  ", " ".join(ONS_BASE))
    print("COD_BASE  ", " ".join(COD_BASE))
