"""Нуль-модель и метрика: любой текст против рукописи (ADR-0039).

Считает семь чисел и JSD по 70×70-матрице; вердикт — ближе ли текст к
рукописи, чем нуль-модель (генератор, JSD 0,332 на отложенных страницах B).

Запуск: ./run -m scripts.experiments.classes.compare --keys medlat cucina dante
"""

import argparse

from scripts.experiments.classes import matrix_fit as F
from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora, corpus, results
from scripts.lib.text import syllables as S

NULL = 0.332
KEYS = ("medlat", "cucina", "dante", "martino", "pliny")


def score(words: list[str], units: list[str]) -> dict:
    m = M.metrics([T.to_glyphs(w) for w in words])
    real = F.cells(corpus.manuscript(), units)
    jsd = F.jsd(F.to_dist(real), F.to_dist(F.cells(words, units)))
    hits = [k for k, (lo, hi) in C.CORE_BAND.items() if lo <= m[k] <= hi]
    return {"metrics": m, "hits": hits, "jsd": jsd, "words": len(words)}


def main(argv: list[str]) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--keys", nargs="+", default=list(KEYS), help="ключи корпусов")
    ap.add_argument(
        "--write", action="store_true", help="записать results/device/benchmark.md"
    )
    args = ap.parse_args(argv)
    units = list(S.learned_units())
    rows = []
    for key in args.keys:
        try:
            words = corpora.load(key)
        except Exception as exc:  # noqa: BLE001 — корпус может отсутствовать
            print(f"{key}: нет корпуса ({type(exc).__name__})")
            continue
        r = score(words, units)
        rows.append((key, r))
        print(
            f"{key:<8} N={r['words']:<6} {len(r['hits'])}/7 | JSD {r['jsd']:.3f} "
            f"{'ближе нуля' if r['jsd'] < NULL else 'дальше нуля'} | гапакс {r['metrics']['hapax']:.1f} "
            f"длина {r['metrics']['length']:.2f} стык {r['metrics']['boundary']:.3f}"
        )
    print(f"нуль: JSD {NULL:.3f} (сгенерированные отложенные страницы B)")
    if not args.write:
        return
    head = "| корпус | N | мер | JSD | против нуля | гапакс | длина | стык |\n|---|---|---|---|---|---|---|---|\n"
    body = "\n".join(
        f"| {key} | {r['words']} | {len(r['hits'])}/7 | {r['jsd']:.3f} | "
        f"{'ближе' if r['jsd'] < NULL else 'дальше'} | {r['metrics']['hapax']:.1f} | "
        f"{r['metrics']['length']:.2f} | {r['metrics']['boundary']:.3f} |"
        for key, r in rows
    )
    results.write(
        "device",
        "benchmark.md",
        f"""# Нуль-модель и метрика: тексты против рукописи

Нуль: сгенерированные отложенные страницы B, JSD {NULL:.3f} (`results/device/layer_regimes_pages.md`).
Метрика: JSD по 70×70-матрице слогов плюс семь чисел. Чем ближе JSD к 0, тем
ближе текст к рукописи по структуре.

{head}{body}

## Как читать

- «дальше нуля» — текст не ближе к рукописи, чем наш генератор; гипотеза
  «рукопись похожа на этот корпус» не подтверждается структурно.
- «ближе нуля» — повод смотреть внимательнее, но не доказательство.

## Как воспроизвести

```bash
./run -m scripts.experiments.classes.compare --keys medlat cucina dante --write
```
""",
    )


if __name__ == "__main__":
    main(__import__("sys").argv[1:])
