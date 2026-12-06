"""Свой слоговой инвентарь на каждый корпус (ADR-0024, открытая задача переноса).

Одна процедура на все тексты (ADR-0022): кандидаты-подстроки → EM по разборам →
размер инвентаря по MDL. К набору добавляются все буквы корпуса, чтобы покрытие
было 100% (иначе слова с отсутствующей буквой выпадают и Δ считается на подвыборке).

Считаются две вещи:
- within на собственных единицах (MI пар единиц минус перемешанный null);
- стык на слоговой таблице: последний слог → первый слог следующего слова,
  генерация с перевешиванием первых слогов (как в syllable_table.py).

Запуск:
    ./run -m scripts.experiments.syllables.corpus_units --write
"""
from __future__ import annotations

import collections
import itertools
import random
import sys

from scripts.experiments.syllables import learn_units as L
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora, corpus
from scripts.lib.out import results as R
from scripts.lib.text.syllables import decompose

COUNT = 30_000
SEED = 1
KEYS = ("manuscript", "cucina", "martino", "pliny", "dante", "medit", "medlat")
LABELS = {"manuscript": "рукопись", "cucina": "Cucina", "martino": "Martino",
          "pliny": "Pliny", "dante": "Dante", "medit": "Medit",
          "medlat": "MedLat"}
PREDICTION = """На своём инвентаре (100% покрытие) слоговая таблица воспроизводит
стык каждого корпуса в пределах 0,02. Если у прозы Δ выходит за 0,02 — слоговой
уровень несёт межсловную связь, которой нет в инвентаре рукописи."""


def tokens_for(key: str) -> list[str]:
    toks = corpus.manuscript() if key == "manuscript" else corpora.load(key)
    return [str(t) for t in toks]


def learn(key: str) -> tuple[dict[str, float], int]:
    toks = tokens_for(key)
    k, probs = L.fit(toks)
    probs = {u: p for u, p in probs.items() if p > 0}
    letters = {c for t in toks for c in t}
    for c in letters:
        probs[c] = 0.05 * min(probs.values())
    return probs, k


def seg_all(toks: list[str], probs: dict[str, float]) -> dict[str, list[str]]:
    seg = {}
    for t in set(toks):
        parts = decompose(t, set(probs))
        if parts and "".join(parts) == t:
            seg[t] = parts
    return seg


def within(seg: dict[str, list[str]], toks: list[str]) -> float:
    pairs = []
    for t in toks:
        parts = seg.get(t)
        if parts:
            pairs.extend(itertools.pairwise(parts))
    return M.boundary_pairs(pairs)


def boundary(seg: dict[str, list[str]], toks: list[str]) -> tuple[float, float]:
    """Реальный стык корпуса и стык генератора на слоговой таблице."""
    real = M.metrics([T.to_glyphs(t) for t in toks])["boundary"]
    freq = collections.Counter(toks)
    types = [t for t in freq if t in seg]
    cross: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    uni = collections.Counter()
    first = {t: seg[t][0] for t in types}
    last = {t: seg[t][-1] for t in types}
    for t in types:
        c = freq[t]
        for u in seg[t]:
            uni[u] += c
    prev = None
    for t in toks:
        if t not in seg:
            continue
        if prev is not None:
            cross[prev][first[t]] += 1
        prev = last[t]
    rng = random.Random(SEED)
    base = [freq[t] for t in types]
    out = []
    prev = None
    for _ in range(COUNT):
        if prev is not None and cross.get(prev):
            w = [base[i] * cross[prev].get(first[t], 0) / max(1, uni[first[t]])
                 for i, t in enumerate(types)]
            if sum(w) > 0:
                t = rng.choices(types, w)[0]
            else:
                t = rng.choices(types, base)[0]
        else:
            t = rng.choices(types, base)[0]
        out.append(t)
        prev = last[t]
    gen = M.metrics([T.to_glyphs(w) for w in out])["boundary"]
    return real, gen


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    write = "--write" in argv
    rows = []
    for key in KEYS:
        toks = tokens_for(key)
        probs, k = learn(key)
        seg = seg_all(toks, probs)
        cov = sum(1 for t in toks if t in seg) / len(toks)
        real, gen = boundary(seg, toks)
        w = within(seg, toks)
        avg = sum(len(p) for t, p in seg.items() for _ in (0,)) / max(1, len(seg))
        rows.append({"key": key, "k": k, "cov": cov, "units": len(probs),
                     "avg": avg, "within": w, "real": real, "gen": gen,
                     "d": gen - real})
        print(f"{LABELS[key]:10s} K={k:3d} единиц={len(probs):3d} покрытие={cov:.1%} "
              f"within={w:.3f} стык {real:.3f} → {gen:.3f} ({gen - real:+.3f})")
    if write:

        body = "\n".join(
            "| {} | {} | {} | {:.0%} | {:.3f} | {:.3f} | {:.3f} | {:+.3f} |".format(
                LABELS[r["key"]], r["k"], r["units"], r["cov"], r["within"],
                r["real"], r["gen"], r["d"])
            for r in rows)
        R.write("mechanisms", "boundary/corpus_units.md", f"""# Свой слоговой инвентарь на каждый корпус

**Статус:** наблюдение. **ADR:** 0024. **Скрипт:** `scripts/experiments/syllables/corpus_units.py`.

## Вопрос

Переносится ли слоговая таблица стыка на прозу, если проза получает свой
инвентарь той же процедурой (ADR-0022) и полное покрытие буквами?

## Предсказание (до прогона)

{PREDICTION}

## Числа

| корпус | K | единиц | покрытие | within | стык | генератор | Δ |
|---|---:|---:|---:|---:|---:|---:|---:|
{body}

## Вывод

(заполняется после прогона)

## Что это опровергнет

Любое расхождение, которое нельзя объяснить покрытием: при 100% покрытии
остаётся только разница в единицах и таблице.
""")
        print("запись: results/mechanisms/boundary/corpus_units.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
