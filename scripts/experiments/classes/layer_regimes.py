"""Слои как режимы одного лексикона: решающий тест (ADR-0038).

Вопрос: различия A/B — это другой словарь или тот же словарь в другом режиме?

Сравниваем на отложенной половине B:

- «один лексикон»: стемы/окончания — из A, режим θ (q) — из train-половины B;
- «разные словари»: стемы/окончания — из train-половины B, θ — оттуда же.

Побеждает тот, кто предсказывает тест-половину B по мерам и матрице.

Запуск: ./run -m scripts.experiments.classes.layer_regimes --write
"""

import argparse
import json
import random

from scripts.experiments.classes import holdout_sections as H
from scripts.experiments.classes import matrix_fit as F
from scripts.lib.core import canon as C
from scripts.lib.out import corpus, results
from scripts.lib.text import syllables as S

SEED = 1
GRID = [i / 100 for i in range(21)]


def dialect_words() -> dict[str, list[str]]:
    lang = {}
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            lang[r["page_id"]] = r.get("currier_language") or "?"
    out: dict[str, list[str]] = {"A": [], "B": []}
    for r in corpus.manuscript_records():
        if r["line_type"] != "paragraph":
            continue
        key = lang.get(r["page_id"])
        if key in out:
            out[key].extend(r["tokens"])
    return out


def halves(words: list[str]) -> tuple[list[str], list[str]]:
    copy = list(words)
    random.Random(SEED).shuffle(copy)
    mid = len(copy) // 2
    return copy[:mid], copy[mid:]


def choose_q(model: dict, train: list[str], units: list[str]) -> float:
    real = H.measures(train)["hapax"]
    best, best_err = 0.0, 1e9
    for rate in GRID:
        err = abs(H.measures(H.gen(model, len(train), rate, units))["hapax"] - real)
        if err <= 2:
            return rate
        if err < best_err:
            best, best_err = rate, err
    return best


def predict(model: dict, train: list[str], test: list[str], units: list[str]) -> dict:
    rate = choose_q(model, train, units)
    gen = H.gen(model, len(test), rate, units)
    m, real = H.measures(gen), H.measures(test)
    hits = [k for k, (lo, hi) in C.CORE_BAND.items() if lo <= m[k] <= hi]
    d = F.jsd(F.to_dist(F.cells(test, units)), F.to_dist(F.cells(gen, units)))
    return {"rate": rate, "metrics": m, "real": real, "hits": hits, "jsd": d}


def main(argv: list[str]) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--write", action="store_true", help="записать results/device/layer_regimes.md"
    )
    args = ap.parse_args(argv)

    units = list(S.learned_units())
    words = dialect_words()
    b_train, b_test = halves(words["B"])

    same = predict(H.fit(words["A"], units), b_train, b_test, units)
    other = predict(H.fit(b_train, units), b_train, b_test, units)

    for name, r in (("один лексикон (A)", same), ("свой лексикон (B-train)", other)):
        print(
            f"{name}: q={r['rate']:.2f} {len(r['hits'])}/7 | гапакс {r['metrics']['hapax']:.1f} "
            f"против {r['real']['hapax']:.1f} | длина {r['metrics']['length']:.2f}/{r['real']['length']:.2f} "
            f"| стык {r['metrics']['boundary']:.3f}/{r['real']['boundary']:.3f} | JSD {r['jsd']:.3f}"
        )

    if not args.write:
        return
    rows = "\n".join(
        f"| {name} | {r['rate']:.2f} | {len(r['hits'])}/7 | {r['metrics']['hapax']:.1f} против "
        f"{r['real']['hapax']:.1f} | {r['metrics']['length']:.2f} против {r['real']['length']:.2f} | "
        f"{r['metrics']['boundary']:.3f} против {r['real']['boundary']:.3f} | {r['jsd']:.3f} |"
        for name, r in (("один лексикон (A)", same), ("свой лексикон (B-train)", other))
    )
    doc = f"""# Слои как режимы одного лексикона: A/B

Предрегистрация (ADR-0038): решающий тест — B делится на половины; тестовая
половина B не видна. Сравниваем «один лексикон» (стемы из A, режим θ из
train-половины B) и «свой лексикон» (стемы и θ из train-половины B).

| модель | q | мер | гапакс | длина | стык | JSD |
|---|---|---|---|---|---|---|
{rows}

## Как читать

Если «один лексикон» не хуже «своего» — различия A/B сводятся к режиму θ
(одно целое). Если «свой лексикон» заметно лучше по мерам и JSD — у слоёв
разные словари, и одна модель их не покроет.

## Как воспроизвести

```bash
./run -m scripts.experiments.classes.layer_regimes --write
```
"""
    results.write("device", "layer_regimes.md", doc)


if __name__ == "__main__":
    main(__import__("sys").argv[1:])
