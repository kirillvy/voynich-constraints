"""Как читаем текст: буквы, лигатуры, слоги. Возвращает список единиц слова."""
from scripts.lib.core.canon import MAP
from scripts.lib.text import syllables as SY

__all__ = ["BIGRAMS", "MAP", "PAIRS", "SY", "UNITS", "letters", "ligatures", "syllables"]

BIGRAMS = ["ch", "sh", "cth", "ckh", "cfh", "cph"]
PAIRS = ["ch", "sh", "qo", "da", "ai", "in", "ol", "or", "al", "ar",
         "ed", "ee", "eo", "ok", "ot", "dy", "cth", "ly"]


def letters(w):
    return [c for c in w if "a" <= c <= "z"]


def ligatures(w):
    out, i = [], 0
    while i < len(w):
        for b in BIGRAMS:
            if w.startswith(b, i):
                out.append(b)
                i += len(b)
                break
        else:
            out.append(w[i])
            i += 1
    return out


def syllables(w):
    return SY.syllabify(w)


UNITS = {"letters": letters, "ligatures": ligatures, "syllables": syllables}
