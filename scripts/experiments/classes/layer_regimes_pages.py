"""Слои A/B по страницам: разрез страниц, а не перемешивание слов.

Повтор теста ADR-0038 с честным стыком: B делится на страницы (чёт/нечет),
слова берутся страницами, поэтому соседство слов сохраняется.

Запуск: ./run -m scripts.experiments.classes.layer_regimes_pages --write
"""

import argparse
import json

from scripts.experiments.classes import holdout_sections as H
from scripts.experiments.classes import layer_regimes as L
from scripts.lib.out import corpus, results
from scripts.lib.text import syllables as S


def pages() -> dict[str, dict[str, list[str]]]:
    lang = {}
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            lang[r["page_id"]] = r.get("currier_language") or "?"
    out: dict[str, dict[str, list[str]]] = {"A": {}, "B": {}}
    for r in corpus.manuscript_records():
        if r["line_type"] != "paragraph":
            continue
        key = lang.get(r["page_id"])
        if key in out:
            out[key].setdefault(r["page_id"], []).extend(r["tokens"])
    return out


def flat(pages_: dict[str, list[str]], take_even: bool | None = None) -> list[str]:
    ids = sorted(pages_)
    if take_even is not None:
        ids = [p for i, p in enumerate(ids) if (i % 2 == 0) == take_even]
    return [w for p in ids for w in pages_[p]]


def main(argv: list[str]) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--write",
        action="store_true",
        help="записать results/device/layer_regimes_pages.md",
    )
    args = ap.parse_args(argv)

    units = list(S.learned_units())
    p = pages()
    a = flat(p["A"])
    b_train, b_test = flat(p["B"], take_even=True), flat(p["B"], take_even=False)

    same = L.predict(H.fit(a, units), b_train, b_test, units)
    other = L.predict(H.fit(b_train, units), b_train, b_test, units)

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
    doc = f"""# Слои A/B по страницам: честный стык

Повтор решающего теста ADR-0038: B делится по страницам (чёт/нечет), слова
берутся страницами, соседство слов сохраняется. Тест — на отложенных
страницах B.

| модель | q | мер | гапакс | длина | стык | JSD |
|---|---|---|---|---|---|---|
{rows}

## Как читать

Если «один лексикон» не хуже «своего» — A и B различаются режимом θ. Если
«свой» заметно лучше — разный лексикон. Стык здесь считается по настоящему
соседству слов.

## Как воспроизвести

```bash
./run -m scripts.experiments.classes.layer_regimes_pages --write
```
"""
    results.write("device", "layer_regimes_pages.md", doc)


if __name__ == "__main__":
    main(__import__("sys").argv[1:])
