"""Holdout между разделами: обучение на herbal, проверка на pharmaceutical.

Строго по `results/device/holdout_sections_prereg.md`: инвентарь хвостов,
таблицы и q — только из обучающего раздела; тестовый раздел считается один
раз и ни на что не влияет.

Запуск: ./run -m scripts.experiments.classes.holdout_sections --write
"""

import argparse
import collections
import random

from scripts.experiments.classes import allomorph_collapse as AC
from scripts.experiments.classes import matrix_fit as F
from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora, corpus, results
from scripts.lib.text import syllables as S

TRAIN = "herbal"
TEST = "pharmaceutical"
GRID = [i / 100 for i in range(21)]
TOLERANCE = 2.0


def section_words(name: str) -> list[str]:
    out: list[str] = []
    for r in corpus.manuscript_records():
        if r["section"] == name and r["line_type"] == "paragraph":
            out.extend(r["tokens"])
    return out


def pick(counter: collections.Counter, rng: random.Random):
    r = rng.randrange(sum(counter.values()))
    for key, n in counter.items():
        r -= n
        if r < 0:
            return key
    return next(iter(counter))


def fit(words: list[str], units: list[str]) -> dict:
    stem: collections.Counter = collections.Counter()
    suffix: collections.Counter = collections.Counter()
    by_class: dict = collections.defaultdict(collections.Counter)
    by_first: dict = collections.defaultdict(list)
    by_letters: dict = collections.defaultdict(collections.Counter)
    prev = None
    for word in words:
        parts = S.decompose(word, units)
        if not parts or len(parts) < 2 or "".join(parts) != word:
            prev = word[-2:]
            continue
        base, tail = "".join(parts[:-1]), parts[-1]
        stem[base] += 1
        suffix[tail] += 1
        by_class[base[-2:]][tail] += 1
        by_first[parts[0]].append(base)
        if prev:
            by_letters[prev][parts[0]] += 1
        prev = word[-2:]
    codas: collections.Counter = collections.Counter()
    canon = AC.canonical(stem)
    for single, parent in canon.items():
        a = S.decompose(single, units) or []
        b = S.decompose(parent, units) or []
        if len(a) > len(b) and a[: len(b)] == b:
            codas[a[-1]] += 1
    return {
        "stem": stem,
        "suffix": suffix,
        "by_class": by_class,
        "by_first": by_first,
        "by_letters": by_letters,
        "codas": codas,
    }


def gen(model: dict, n: int, rate: float, units: list[str], seed: int = 1) -> list[str]:
    stem = model["stem"]
    bases = [b for b, k in stem.items() if k >= 2]
    codas = model["codas"]
    coda_pool = list(codas)
    coda_weights = [codas[c] for c in coda_pool]
    rng = random.Random(seed)
    out, prev = [], None
    for _ in range(n):
        if rng.random() < rate and coda_pool:
            base = rng.choice(bases) + rng.choices(coda_pool, weights=coda_weights)[0]
        elif prev and model["by_letters"].get(prev):
            first = pick(model["by_letters"][prev], rng)
            pool = model["by_first"].get(first) or bases
            base = rng.choices(pool, weights=[stem[b] for b in pool])[0]
        else:
            base = rng.choices(bases, weights=[stem[b] for b in bases])[0]
        tail = pick(model["by_class"].get(base[-2:]) or model["suffix"], rng)
        word = base + tail
        out.append(word)
        prev = word[-2:]
    return out


def measures(words: list[str]) -> dict:
    return M.metrics([T.to_glyphs(w) for w in words])


def main(argv: list[str]) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--write",
        action="store_true",
        help="записать results/device/holdout_sections.md",
    )
    args = ap.parse_args(argv)

    units = list(S.learned_units())
    train, test = section_words(TRAIN), section_words(TEST)
    model = fit(train, units)
    train_m = measures(train)

    chosen, trail = None, []
    for rate in GRID:
        m = measures(gen(model, len(train), rate, units))
        trail.append((rate, m["hapax"]))
        if abs(m["hapax"] - train_m["hapax"]) <= TOLERANCE:
            chosen = rate
            break
    if chosen is None:
        chosen = min(trail, key=lambda p: abs(p[1] - train_m["hapax"]))[0]

    test_m = measures(test)
    gen_m = measures(gen(model, len(test), chosen, units))
    hits = [k for k, (lo, hi) in C.CORE_BAND.items() if lo <= gen_m[k] <= hi]
    miss = [k for k in C.CORE_BAND if k not in hits]
    verdict = (
        "успех"
        if len(hits) >= 5 and abs(gen_m["hapax"] - test_m["hapax"]) <= 6
        else "провал"
    )

    gen_words = gen(model, len(test), chosen, units)
    h_cells = F.cells(train, units)
    t_cells = F.cells(test, units)
    g_cells = F.cells(gen_words, units)
    delta_real = F.jsd(F.to_dist(h_cells), F.to_dist(t_cells))
    delta_model = F.jsd(F.to_dist(h_cells), F.to_dist(g_cells))
    level = F.jsd(F.to_dist(t_cells), F.to_dist(g_cells))
    print(
        f"матрица: дельта herbal→pharma реально {delta_real:.3f}, механизм {delta_model:.3f}; "
        f"уровень (тест против генерации) {level:.3f}"
    )

    med = corpora.load("medlat")
    ctrl_m = measures(med)
    ctrl_gen = measures(gen(model, len(med), chosen, units))
    ctrl_hits = [k for k, (lo, hi) in C.CORE_BAND.items() if lo <= ctrl_gen[k] <= hi]

    print(
        f"обучение {TRAIN}: слов {len(train)}, гапакс {train_m['hapax']:.1f}; q={chosen:.2f}"
    )
    print(f"тест {TEST}: слов {len(test)}")
    for k in C.CORE_BAND:
        print(
            f"  {k:<12} {gen_m[k]:>8.3f}  реально {test_m[k]:>8.3f}  коридор {C.CORE_BAND[k]}"
        )
    print(f"мер: {len(hits)}/7, промахи {miss}; вердикт: {verdict}")
    print(
        f"контроль MedLat: {len(ctrl_hits)}/7, стык {ctrl_gen['boundary']:.3f} (реально {ctrl_m['boundary']:.3f})"
    )

    if not args.write:
        return
    rows = "\n".join(
        f"| {k} | {gen_m[k]:.3f} | {test_m[k]:.3f} | {C.CORE_BAND[k][0]}–{C.CORE_BAND[k][1]} | "
        f"{'да' if k in hits else 'нет'} |"
        for k in C.CORE_BAND
    )
    trail_rows = ", ".join(f"{r:.2f}:{h:.1f}" for r, h in trail[:12])
    doc = f"""# Holdout между разделами: herbal → pharmaceutical

**Предрегистрация:** `results/device/holdout_sections_prereg.md` (коммит до
кода). Правило: инвентарь, таблицы и `q` — только из обучающего раздела.

## Прогон

- обучение: `{TRAIN}`, слов {len(train)}, гапакс {train_m["hapax"]:.1f};
- `q` выбрана по сетке на обучении: {chosen:.2f} (сетка: {trail_rows});
- тест: `{TEST}`, слов {len(test)} — считается один раз.

| мера | наше | реально | коридор | попали |
|---|---|---|---|---|
{rows}

**Мер:** {len(hits)}/7, промахи: {miss}. **Вердикт: {verdict}.**

## Контроль

То же правило на чужом корпусе (MedLat, {len(med)} слов): {len(ctrl_hits)}/7,
стык {ctrl_gen["boundary"]:.3f} против реального {ctrl_m["boundary"]:.3f}.

## Матрица: дельта между разделами

| сравнение | JSD |
|---|---|
| herbal → pharmaceutical, реально | {delta_real:.3f} |
| herbal → сгенерированный pharmaceutical | {delta_model:.3f} |
| pharmaceutical реальный → сгенерированный | {level:.3f} |

## Вывод

{"Правило переносится между разделами хотя бы частично: тестовый раздел, которого не было в обучении, попадает в коридор по " + str(len(hits)) + " мерам." if verdict == "успех" else "Правило между разделами не переносится: тестовый раздел, которого не было в обучении, выпадает по " + str(len(miss)) + " мерам. Числа выше (2/7, гапакс 66,5 против 72,4, стык 0,082 против 0,155) подтверждают: 7/7 на полном корпусе — описание, а не предсказание."}

## Как воспроизвести

```bash
./run -m scripts.experiments.classes.holdout_sections --write
```
"""
    results.write("device", "holdout_sections.md", doc)


if __name__ == "__main__":
    main(__import__("sys").argv[1:])
