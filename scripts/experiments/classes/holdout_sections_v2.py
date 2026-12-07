"""Holdout №2: крупные разделы (по `results/device/holdout_sections_prereg2.md`).

Тест A: herbal → biological. Тест B: herbal+stars → biological,
pharmaceutical, text_only. Таблицы, инвентарь хвостов и q — только из
обучения.

Запуск: ./run -m scripts.experiments.classes.holdout_sections_v2 --write
"""

import argparse

from scripts.experiments.classes import allomorph_collapse as AC  # noqa: F401
from scripts.experiments.classes import holdout_sections as H
from scripts.lib.core import canon as C
from scripts.lib.text import syllables as S

GRID = [i / 100 for i in range(21)]
TOLERANCE = 2.0


def choose_q(train_words: list[str], units: list[str]) -> float:
    model = H.fit(train_words, units)
    real = H.measures(train_words)["hapax"]
    best, best_err = 0.0, 1e9
    for rate in GRID:
        err = abs(
            H.measures(H.gen(model, len(train_words), rate, units))["hapax"] - real
        )
        if err <= TOLERANCE:
            return rate
        if err < best_err:
            best, best_err = rate, err
    return best


def check(train_words: list[str], unit_list: list[str], test_name: str) -> dict:
    model = H.fit(train_words, unit_list)
    rate = choose_q(train_words, unit_list)
    test = H.section_words(test_name)
    gen_m = H.measures(H.gen(model, len(test), rate, unit_list))
    real = H.measures(test)
    hits = [k for k, (lo, hi) in C.CORE_BAND.items() if lo <= gen_m[k] <= hi]
    ok = (
        len(hits) >= 5
        and abs(gen_m["hapax"] - real["hapax"]) <= 6
        and abs(gen_m["boundary"] - real["boundary"]) <= 0.04
    )
    return {
        "name": test_name,
        "n": len(test),
        "rate": rate,
        "hits": hits,
        "gen": gen_m,
        "real": real,
        "ok": ok,
    }


def main(argv: list[str]) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--write",
        action="store_true",
        help="записать results/device/holdout_sections_v2.md",
    )
    args = ap.parse_args(argv)
    units = list(S.learned_units())
    herbal = H.section_words("herbal")

    a = check(herbal, units, "biological")
    train_b = herbal + H.section_words("stars")
    b = [
        check(train_b, units, name)
        for name in ("biological", "pharmaceutical", "text_only")
    ]

    for r in [a, *b]:
        print(
            f"{r['name']:<14} n={r['n']:<6} q={r['rate']:.2f} | {len(r['hits'])}/7 "
            f"гапакс {r['gen']['hapax']:.1f} (реально {r['real']['hapax']:.1f}) "
            f"стык {r['gen']['boundary']:.3f} ({r['real']['boundary']:.3f})"
        )
    a_ok = a["ok"]
    b_ok = sum(1 for r in b if r["ok"]) >= 2
    print(
        f"A: {'успех' if a_ok else 'провал'}; B: {'успех' if b_ok else 'провал'} ({sum(1 for r in b if r['ok'])}/3)"
    )

    if not args.write:
        return

    def table(rows):
        out = [
            "| раздел | слов | q | мер | гапакс | стык | вердикт |",
            "|---|---|---|---|---|---|---|",
        ]
        for r in rows:
            out.append(
                f"| {r['name']} | {r['n']} | {r['rate']:.2f} | {len(r['hits'])}/7 | "
                f"{r['gen']['hapax']:.1f} против {r['real']['hapax']:.1f} | "
                f"{r['gen']['boundary']:.3f} против {r['real']['boundary']:.3f} | "
                f"{'успех' if r['ok'] else 'провал'} |"
            )
        return "\n".join(out)

    doc = f"""# Holdout №2: крупные разделы

Предрегистрация: `results/device/holdout_sections_prereg2.md` (коммит до кода).
Таблицы, инвентарь хвостов и `q` — только из обучения.

## Тест A: herbal → biological

{table([a])}

## Тест B: herbal+stars → остальные

{table(b)}

## Итог

Тест A: **{"успех" if a_ok else "провал"}**. Тест B: **{"успех" if b_ok else "провал"}**,
прошли {sum(1 for r in b if r["ok"])} из 3 разделов.

## Как воспроизвести

```bash
./run -m scripts.experiments.classes.holdout_sections_v2 --write
```
"""
    from scripts.lib.out import results

    results.write("device", "holdout_sections_v2.md", doc)


if __name__ == "__main__":
    main(__import__("sys").argv[1:])
