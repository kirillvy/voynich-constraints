"""Слоги: инвентарь из решений человека и жадный разбор.

Инвентарь — это все непустые части уже сохранённых статей
(`prefix`, `core`, `ending`). Он растёт по мере работы: разобрали `daiin`
как `da·iin` — появились слоги `da` и `iin`. Подсказка нового слова ищет
разбор, где таких слогов больше и они длиннее; поэтому `iin` выигрывает
у `in`, если оба уже размечены.

Колесо (`inventory.py`) остаётся стартовым запасом, пока своих слогов мало.
"""
from __future__ import annotations

import collections

from notebooks.helpers.storage import vocabulary
from scripts.lib.core import target
from scripts.lib.text import inventory


def learned_parts(voc=None):
    """Счётчик непустых частей из сохранённых статей."""
    voc = voc if voc is not None else vocabulary()
    cnt = collections.Counter()
    for e in voc.values():
        for key in ("prefix", "core", "ending"):
            part = (e.get(key) or "").strip().lower()
            if part:
                cnt[part] += 1
    return cnt


# Слоги, утверждённые вручную и не выводимые из частей словаря.
# Слоги, утверждённые вручную:
# `ee` — `okeeo = o·ee·o`; `eey` — суффикс `qokeeey`; `ky` — окончание `sheeky = she·e·ky`;
# `eky` — `cheeky = che·eky`, `cheky = ch·eky`, `sheeky = she·eky`, `sheky = sh·eky`.
EXTRA_UNITS = frozenset({"ee", "eey", "ky", "eky"})


def learned_units(voc=None):
    """Множество размеченных слогов плюс вручную утверждённые (`EXTRA_UNITS`).

    Пока словарь пуст, ручные слоги не включаются: иначе `progress({})`
    находил бы полные разборы в пустом словаре.
    """
    parts = set(learned_parts(voc))
    return parts | (set(EXTRA_UNITS) if parts else set())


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


_MULTI = tuple(sorted(inventory.MULTI, key=len, reverse=True))


def glyph_units(word):
    """Слово как последовательность глифов: ``chol`` → ``["ch", "o", "l"]``.

    ``ch/sh/cth/ckh/cfh/cph`` — один глиф, а не два знака: резать слово между
    ``c`` и ``h`` нельзя, иначе разбор уезжает в другую единицу.
    """
    word = (word or "").lower()
    units, i = [], 0
    while i < len(word):
        for g in _MULTI:
            if word.startswith(g, i):
                units.append(g)
                i += len(g)
                break
        else:
            units.append(word[i])
            i += 1
    return units


def decompose(word, units):
    """Жадно разложить слово на известные слоги; None — не выходит.

    На каждом шаге берётся самый длинный слог; если он заводит в тупик,
    пробуется следующий по длине. Это и есть «жадность с возвратом»:
    длинный `iin` предпочитается короткому `in`, но разбор не сдаётся.
    """
    word = (word or "").lower()
    units = sorted((u for u in units if u), key=len, reverse=True)
    if not word:
        return []
    if not units:
        return None

    memo = {}

    def rec(pos):
        if pos == len(word):
            return []
        if pos in memo:
            return memo[pos]
        for u in units:
            if word.startswith(u, pos):
                rest = rec(pos + len(u))
                if rest is not None:
                    memo[pos] = [u] + rest
                    return memo[pos]
        memo[pos] = None
        return None

    return rec(0)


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
