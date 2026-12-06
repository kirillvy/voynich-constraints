"""Латинские слоги как линейка для рукописи и прозы; h2/продолжения по трудам.

Вопрос пользователя: рукопись могла писаться на латыни, поэтому смотреть
«внутри» и другие меры надо в том числе на слогах, выученных на латинском
эталоне (Spinelli). Здесь:
  * смена единицы на равном объёме рукописи: буквы, ручные, итальянские,
    латинские слоги;
  * латинские слоги на всех корпусах (30 000 слов): покрытие и within —
    одна линейка для всех текстов;
  * h2 и продолжения по разделам рукописи, окнам MedLat и книгам EMLAP:
    однородны ли эти меры так же, как within.

Запуск:
    ./run -m scripts.experiments.syllables.latin_within --write
"""
from __future__ import annotations

import collections
import glob
import os
import sys

from scripts.experiments.boundary import crossval as V
from scripts.experiments.boundary import sections as S
from scripts.experiments.syllables import gold_units as G
from scripts.experiments.syllables import italian_align as A
from scripts.experiments.syllables import italian_foreign as F
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora, corpus
from scripts.lib.out import results as R
from scripts.lib.text.syllables import decompose
from scripts.mechanisms.generators.syllables import readings

EQUAL = 2_249
KEYS = ("cucina", "martino", "pliny", "dante", "medit", "medlat")


def latin_probs() -> dict[str, float]:
    gold = G.G.gold()
    train = {w: s for w, s in gold.items() if G.split(w) < 80}
    probs = G.learn(train)
    return probs


def with_letters(probs: dict[str, float], toks: list[str]) -> dict[str, float]:
    units = dict(probs)
    for c in {c for t in toks for c in t}:
        units.setdefault(c, 0.01 * min(probs.values()))
    return units


def units_within(toks: list[str], probs: dict[str, float]) -> tuple[float, float, int]:
    seg = {}
    for t in set(toks):
        parts = decompose(t, set(probs))
        if parts and "".join(parts) == t:
            seg[t] = parts
    freq = collections.Counter(toks)
    cov = sum(freq[t] for t in seg) / len(toks)
    return F.within(seg, toks), cov, len(probs)


def glyphs(key: str) -> list[str]:
    return [T.to_glyphs(w) for w in corpora.load(key, 30_000)]


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    man = [T.to_glyphs(w) for w in corpus.manuscript()]
    lat = latin_probs()
    ita = A.learn_probs()
    manual = {u for r in readings() for u in r.units}
    rows = []

    def one(name, toks, probs):
        w, cov, k = units_within(toks, probs)
        print(f"{name:12s} {len(toks):5d} слов  покрытие {cov:.3f}  единиц {k:5d}  within {w:.3f}")
        return (name, len(toks), cov, k, w)

    print("линейки на рукописи (первые 2 249 слов):")
    sample = man[:EQUAL]
    rows.append(one("рукопись", sample, lat))
    rows.append(one("итальянские", sample, ita))
    rows.append(one("ручные", sample, manual))
    ms = M.metrics(sample)
    print(f"буквы рукописи: within {ms['within']:.3f}  h2 {ms['h2']:.3f}  продолж {ms['succ']:.3f}")

    print("латинские слоги на корпусах (30 000 слов):")
    corpus_rows = []
    for key in ("manuscript",) + KEYS:
        toks = man if key == "manuscript" else glyphs(key)
        w, cov, _k = units_within(toks, lat)
        m = M.metrics(toks)
        corpus_rows.append((key, len(toks), cov, w, m["within"]))
        print(f"{key:10s} слов {len(toks):5d} покрытие {cov:.3f} within слоги {w:.3f}  буквы {m['within']:.3f}")

    print("h2 / продолжения по разрезам (равный объём 2 249):")
    sec_rows = []
    sections = S.by_section()
    for name, ws in sorted(sections.items(), key=lambda kv: -len(kv[1])):
        if len(ws) >= 1_500:
            mm = M.metrics(ws)
            w, cov, _ = units_within(ws[:EQUAL], lat)
            sec_rows.append((name, len(ws), mm["h2"], mm["succ"], w, cov))
            print(f"{name:15s} n={len(ws):5d} h2 {mm['h2']:.3f} продолж {mm['succ']:.3f} лат.within {w:.3f} ({cov:.2f})")
    med_rows = []
    med = V.glyphs("medlat")
    for i in range(0, 5 * 5_000, 5_000):
        toks = med[i:i + 5_000]
        mm = M.metrics(toks)
        med_rows.append((f"MedLat {i // 5000 + 1}", len(toks), mm["h2"], mm["succ"]))
        print(f"MedLat {i // 5000 + 1}: h2 {mm['h2']:.3f} продолж {mm['succ']:.3f}")
    for name in [os.path.basename(p) for p in sorted(glob.glob(os.path.join(V.EMLAP, "*.txt")))][:8]:
        toks = V.emlap_book(name)
        mm = M.metrics(toks)
        med_rows.append((name[:12], len(toks), mm["h2"], mm["succ"]))
        print(f"EMLAP {name[:12]}: h2 {mm['h2']:.3f} продолж {mm['succ']:.3f}")

    if "--write" in argv:
        r1 = "\n".join(f"| {n} | {t} | {cov:.2f} | {k} | {w:.3f} |" for n, t, cov, k, w in rows)
        r2 = "\n".join(f"| {k} | {t} | {cov:.0%} | {w:.3f} | {bw:.3f} |" for k, t, cov, w, bw in corpus_rows)
        r3 = "\n".join(f"| {n} | {h2:.2f} | {succ:.2f} | {w:.2f} | {cov:.0%} |" for n, _, h2, succ, w, cov in sec_rows)
        medtbl = "\n".join(f"| {n} | {t} | {h2:.2f} | {succ:.2f} |" for n, t, h2, succ in med_rows)
        R.write("mechanisms", "syllables/latin_within.md", f"""# Латинские слоги как линейка

**Статус:** наблюдение. **ADR:** 0024, 0026.
**Команда:** `./run -m scripts.experiments.syllables.latin_within --write`.
**Скрипт:** `scripts/experiments/syllables/latin_within.py`.

## Вопрос

Рукопись могла быть латинской; значит меры надо смотреть на слогах,
выученных на латинском эталоне, а не только на итальянских и ручных.

## Числа

Смена единицы на рукописи (первые {EQUAL} слов):

| единица | слов | покрытие | единиц | within |
|---|---:|---:|---:|---:|
{r1}

Буквы на том же объёме: within {ms['within']:.3f}, h2 {ms['h2']:.3f}, продолжения {ms['succ']:.3f}.

Латинские слоги на полном объёме корпуса:

| корпус | слов | покрытие | within (слоги) | within (буквы) |
|---|---:|---:|---:|---:|
{r2}

Разрезы рукописи: h2 и продолжения — по всему разделу, within (лат.) — на первых {EQUAL} словах:

| разрез | h2 | продолжения | within (лат.) | покрытие |
|---|---:|---:|---:|---:|
{r3}

h2 и продолжения по трудам (полные окна):

| труд | слов | h2 | продолжения |
|---|---:|---:|---:|
{medtbl}

## Вывод

1. **Латинский набор покрывает рукопись на 19%** против 67–82% у прозы:
   в рукописи нет латинских слоговых кусков в 4 раза чаще, чем в латыни и
   итальянском. Это независимо от within — мера «насколько текст латинский
   по слогам» даёт резкое разделение.
2. **На латинских слогах within прозы 1,39–2,39 против 1,25 у рукописи** —
   тот же перевёрнутый знак, что на своих и итальянских слогах: выше прозы
   «внутри» только на буквах.
3. **h2 и продолжения тоже неоднородны по разделам:** h2 2,09–2,66,
   продолжения 7,4–10,3 (полные разделы). В прозе по трудам h2 ровный
   (EMLAP 3,44–3,48, продолжения 15,5–15,7), а в MedLat продолжения гуляют
   13,2–15,7 — для сборника это ожидаемо; корпусные числа — смеси, как и стык.

## Что это опровергнет

- Если латинский набор с добавленными буквами покрывает рукопись почти так
  же, как прозу (≥60% без букв), вывод «рукопись не латинская по слогам»
  снимается.
- Если на слогах при равном покрытии (≥0,6) within у рукописи окажется выше
  прозы, перевёрнутый знак отменяется.
""")
        print("записано")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
