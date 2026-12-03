#!/usr/bin/env python3
"""Инвентари слогов: единственное место, где перечислены знаки.

Здесь лежат наборы, из которых строятся колёса, слоговой разбор и шифры.
Свои копии в скриптах запрещены: расхождение на один знак меняет все числа
(и уже меняло).

    from inventory import ONS_FULL, VOW, COD

* `MULTI`, `VOWELS` — слоговой разбор (двух-трёхзнаковые знаки и гласные);
* `ONS_FULL`, `VOW`, `COD` — инвентарь колеса (24 начала, 4 гласные, 7 концов);
* `ONS_BASE`, `COD_BASE` — инвентарь шифровальных схем;
* `ONS_MORPH`, `ONS_DECODE` — наборы для морфемного кода и для декодера.
"""
from canon import MAP  # единственный источник списка глифов

# --- слоговой разбор -------------------------------------------------------
MULTI = [g for g, _code in MAP]   # ["cth", "ckh", "cfh", "cph", "ch", "sh"]
VOWELS = set("aeioy")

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


if __name__ == "__main__":
    print("MULTI     ", " ".join(MULTI))
    print("VOWELS    ", "".join(sorted(VOWELS)))
    print("ONS_FULL  ", len(ONS_FULL), " ".join(ONS_FULL))
    print("VOW/COD   ", " ".join(VOW), "/", " ".join(c or "∅" for c in COD))
    print("ONS_BASE  ", " ".join(ONS_BASE))
    print("COD_BASE  ", " ".join(COD_BASE))
