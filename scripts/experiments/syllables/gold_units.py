"""Единицы, выученные на латинском эталоне слогоделения (ADR-0024).

Эталон — `HANDBOOK_OF_LATIN_PHONETICS_LAS.txt` (T. Spinelli, 2023): 5 758 слов
с делением на слоги. Обучение — только по train-половине (hash слова), проверка —
на test-половине: precision и recall границ. Затем набор применяется к прозе:
покрытие и стык на слоговой таблице (как в corpus_units.py).

Запуск:
    ./run -m scripts.experiments.syllables.gold_units --write
"""
from __future__ import annotations

import collections
import hashlib
import math
import re
import sys
import unicodedata

from scripts.experiments.syllables import corpus_units as U
from scripts.experiments.syllables import latin_gold as G
from scripts.lib.out import results as R

PREDICTION = """Единицы, выученные на настоящем слогоделении, делят латинские слова
test-половины лучше MDL-единиц (precision/recall ≥ 0,8), а на прозе дают стык
хотя бы не хуже MDL; если этого нет — латинский эталон не переносится на прозу."""
MIN_COUNT = 2
LATIN = ("pliny", "medlat", "cato")


def split(word: str) -> int:
    return int(hashlib.md5(word.encode()).hexdigest(), 16) % 100


def learn(words: dict[str, list[str]]) -> dict[str, float]:
    cnt: collections.Counter[str] = collections.Counter()
    for w, syll in words.items():
        cnt.update(syll)
    keep = {u: c for u, c in cnt.items() if c >= MIN_COUNT}
    total = float(sum(keep.values()))
    return {u: (c + 0.1) / (total + 0.1 * len(keep)) for u, c in keep.items()}


def segment(word: str, probs: dict[str, float], maxlen: int = 8) -> list[str] | None:
    n = len(word)
    best = [math.inf] * (n + 1)
    back: list[tuple[int, str] | None] = [None] * (n + 1)
    best[0] = 0.0
    for i in range(1, n + 1):
        for j in range(max(0, i - maxlen), i):
            u = word[j:i]
            p = probs.get(u)
            if p is None or p <= 0 or best[j] == math.inf:
                continue
            c = best[j] - math.log2(p)
            if c < best[i]:
                best[i] = c
                back[i] = (j, u)
    if best[n] == math.inf:
        return None
    out: list[str] = []
    i = n
    while i > 0:
        j, u = back[i]
        out.append(u)
        i = j
    return out[::-1]


def eval_units(words: dict[str, list[str]], probs: dict[str, float]) -> tuple[float, float, int]:
    hit = ours_total = man_total = seen = 0
    for w, syll in words.items():
        parts = segment(w, probs)
        if not parts or "".join(parts) != w:
            continue
        seen += 1
        man: set[int] = set()
        pos = 0
        for s in syll[:-1]:
            pos += len(s)
            man.add(pos)
        our: set[int] = set()
        pos = 0
        for u in parts[:-1]:
            pos += len(u)
            our.add(pos)
        hit += len(our & man)
        ours_total += len(our)
        man_total += len(man)
    return hit / max(1, ours_total), hit / max(1, man_total), seen


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    gold = G.gold()
    train = {w: s for w, s in gold.items() if split(w) < 80}
    test = {w: s for w, s in gold.items() if split(w) >= 80}
    probs = learn(train)
    p, r, seen = eval_units(test, probs)
    print(f"эталон: слов {len(gold)}, train {len(train)}, test {len(test)}; "
          f"единиц {len(probs)}; test {seen} слов: precision {p:.3f} recall {r:.3f}")
    rows = []
    for key in LATIN:
        toks = U.tokens_for(key)
        units = set(probs) | {c for t in toks for c in t}
        seg = U.seg_all(toks, {u: 1.0 for u in units})
        cov = sum(1 for t in toks if t in seg) / len(toks)
        real, gen = U.boundary(seg, toks)
        w = U.within(seg, toks)
        rows.append((key, cov, w, real, gen, gen - real))
        print(f"{key:7s} покрытие {cov:.1%} within {w:.3f} стык {real:.3f} → {gen:.3f} ({gen - real:+.3f})")
    if "--write" in argv:
        tbl = "\n".join(
            "| {} | {:.0%} | {:.3f} | {:.3f} | {:.3f} | {:+.3f} |".format(k, c, w, rl, g, d)
            for k, c, w, rl, g, d in rows)
        R.write("mechanisms", "generators/syllable_gold_units.md", f"""# Единицы, выученные на латинском эталоне

**Статус:** наблюдение. **ADR:** 0024.
**Источник:** T. Spinelli, *Handbook of Latin Phonetics* (2023), DOI 10.17630/19ce37ba-2d35-4920-bd7f-6287977de369.
**Команда:** `./run -m scripts.experiments.syllables.gold_units --write`.
**Скрипт:** `scripts/experiments/syllables/gold_units.py`.

## Вопрос

Помогает ли обучение на настоящем латинском слогоделении: (1) делить латынь
лучше MDL-единиц, (2) воспроизводить стык прозы?

## Предсказание (до прогона)

{PREDICTION}

## Числа

- train: {len(train)} слов, test: {len(test)} слов, единиц: {len(probs)};
- test: precision {p:.3f}, recall {r:.3f} (слов разобрано {seen}).

| корпус | покрытие | within | стык | генератор | Δ |
|---|---:|---:|---:|---:|---:|
{tbl}

## Вывод

(заполняется после прогона)
""")
        print("запись: results/mechanisms/generators/syllable_gold_units.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
