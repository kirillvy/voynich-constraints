"""Слоги: инвентарь из решений человека и жадный разбор.

Инвентарь — это все непустые части уже сохранённых статей
(`prefix`, `core`, `ending`). Он растёт по мере работы: разобрали `daiin`
как `da·iin` — появились слоги `da` и `iin`. Подсказка нового слова ищет
разбор, где таких слогов больше и они длиннее; поэтому `iin` выигрывает
у `in`, если оба уже размечены.

Колесо (`inventory.py`) остаётся стартовым запасом, пока своих слогов мало.
"""
from __future__ import annotations

from scripts.lib.core import target
from scripts.lib.text import inventory
from scripts.lib.text.syllables import (  # noqa: F401  (реэкспорт для ноутбуков)
    EXTRA_UNITS,
    decompose,
    glyph_units,
    learned_parts,
    learned_units,
)


def wheel_units():
    """Стартовый инвентарь колеса: префиксы, ядра, окончания."""
    out = set()
    for seq in (inventory.PRE_WHEEL, inventory.CORE_WHEEL, inventory.SUF_WHEEL):
        out.update(x for x in seq if x)
    return out


def _score(prefix, core, ending, learned, wheel_pre, wheel_suf, word=""):
    """Насколько разбор опирается на уже размеченные слоги.

    Сначала — целое слово как ядро (`ol`), затем длина префикса: `da` важнее,
    чем `d`+`a`, даже если `a` тоже размечен. Потом длина окончания: `iin`
    важнее, чем `in`. Колесо — только подсказка, когда своих слогов нет.
    """
    whole = 1 if (not prefix and not ending and core and core in learned) else 0
    return (whole,
            prefix in learned, len(prefix) if prefix else 0,
            ending in learned, len(ending) if ending else 0,
            prefix in wheel_pre, ending in wheel_suf,
            core in learned, len(core))


def split_suggestion(word, voc=None, include_wheel=True):
    """(префикс, ядро, окончание) — заготовка из размеченных слогов.

    Сначала предпочитается разбор, целиком собранный из уже размеченных
    слогов; при равенстве — более длинное окончание (жадность: `iin`, а не
    `in`), затем более длинный префикс.
    """
    word = (word or "").strip().lower()
    if not word:
        return "", "", ""
    learned = learned_units(voc)
    pre = set(learned)
    suf = set(learned)
    if include_wheel:
        pre |= {p for p in inventory.PRE_WHEEL if p}
        suf |= {s for s in inventory.SUF_WHEEL if s}
        wheel_pre = {p for p in inventory.PRE_WHEEL if p}
        wheel_suf = {s for s in inventory.SUF_WHEEL if s}
    else:
        wheel_pre, wheel_suf = set(), set()

    best, best_score = None, None

    # 1) разбор целиком как ядро: важно для `ol` (иначе жадно режется `o·l`)
    cand = ("", word, "")
    sc = _score(*cand, learned, wheel_pre, wheel_suf, word)
    if word in learned:
        best, best_score = cand, sc

    # 2) префикс + окончание (+ остаток в ядро)
    for p in pre:
        if not word.startswith(p) or len(word) <= len(p):
            continue
        rest = word[len(p):]
        for s in suf | {""}:
            if s and (not rest.endswith(s) or len(rest) < len(s)):
                continue
            core = rest[:-len(s)] if s else rest
            cand = (p, core, s)
            sc = _score(p, core, s, learned, wheel_pre, wheel_suf, word)
            if best_score is None or sc > best_score:
                best, best_score = cand, sc

    # 3) только окончание, без префикса
    for s in suf:
        if not word.endswith(s) or len(word) < len(s):
            continue
        core = word[:-len(s)]
        cand = ("", core, s)
        sc = _score("", core, s, learned, wheel_pre, wheel_suf, word)
        if best_score is None or sc > best_score:
            best, best_score = cand, sc

    if best is None:
        return "", word, ""
    return best


def glyphs(word):
    """EVA → глифы (через target.to_glyphs, единственную проекцию)."""
    return target.to_glyphs(word)


def split_check(word, prefix="", core="", ending="", voc=None):
    """Проверить разбор: части складываются в слово и резы идут по глифам.

    Дополнительно возвращает `suggested` — жадный разбор по размеченным
    слогам и `segments` — полное разложение, если оно есть.
    """
    word = (word or "").lower()
    prefix = (prefix or "").strip().lower()
    core = (core or "").strip().lower()
    ending = (ending or "").strip().lower()
    units = glyph_units(word)
    bounds, pos = {0}, 0
    for g in units:
        pos += len(g)
        bounds.add(pos)
    cut1, cut2 = len(prefix), len(word) - len(ending)
    issues = []
    if prefix and not word.startswith(prefix):
        issues.append("префикс не с начала слова")
    if ending and not word.endswith(ending):
        issues.append("окончание не с конца слова")
    if prefix + core + ending != word:
        issues.append("части не складываются в слово")
    if cut1 > cut2:
        issues.append("префикс и окончание перекрываются")
    for cut in {cut1, cut2}:
        if 0 < cut < len(word) and cut not in bounds:
            start = 0
            for g in units:
                if start < cut < start + len(g):
                    issues.append(f"разрез внутри глифа «{g}»")
                    break
                start += len(g)
    marked = word
    for cut in sorted({c for c in (cut1, cut2) if 0 < c < len(word)}, reverse=True):
        marked = marked[:cut] + "|" + marked[cut:]

    learned = learned_units(voc)
    suggested = split_suggestion(word, voc)
    segments = decompose(word, learned) if learned else None
    hint = ""
    if word and suggested != (prefix, core, ending):
        hint = split_text(suggested)
    return {"ok": not issues, "issues": issues, "units": units,
            "cut1": cut1, "cut2": cut2, "marked": marked,
            "suggested": suggested, "hint": hint, "segments": segments}


def split_text(parts):
    """Кортеж частей → `da·i·iin` (пустые части пропускаются)."""
    return "·".join(p for p in parts if p)
