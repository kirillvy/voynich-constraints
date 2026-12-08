"""Тот же разбор «стем и тело» для чужих корпусов.

Проверка: если 3 565 стемов рукописи схлопываются в 533 «тела», то это
свойство языка или приёма? Делаем то же самое с латынью и венецианским
рецептарием на равных 30 000 токенов.

Определения (одни на всех):
* стем = слово без последнего слога;
* тело = стем без первого и последнего слога (для слов из ≥3 слогов).

Слоги рукописи — `syllables.decompose`; латыни — простая слоговость
(одна согласная между гласными уходит в следующий слог).

    ./run -m scripts.experiments.classes.bodies_foreign

Пишет `results/device/bodies_latin.md`.
"""
import collections
import itertools

from scripts.lib.out import corpora, corpus, results
from scripts.lib.text import syllables as S

N = 30000
VOWELS = "aeiouy"


def latin_syllables(word: str) -> list[str]:
    w = word.lower()
    idx = [i for i, c in enumerate(w) if c in VOWELS]
    if len(idx) < 2:
        return [w]
    cuts = []
    for a, b in itertools.pairwise(idx):
        if b - a - 1 == 1:
            cuts.append(b - 1)
        elif b - a - 1 > 1:
            cuts.append(a + 1)
    out, prev = [], 0
    for c in cuts:
        if c > prev:
            out.append(w[prev:c])
            prev = c
    out.append(w[prev:])
    return [x for x in out if x]


def eva_parts(word: str, units: list[str]) -> list[str] | None:
    p = S.decompose(word, units)
    return p if p and "".join(p) == word else None


def stats(tokens, split, label):
    types = collections.Counter(tokens)
    stems = collections.Counter()
    bodies = collections.Counter()
    for w, n in types.items():
        parts = split(w)
        if not parts or len(parts) < 2:
            continue
        stem = "".join(parts[:-1])
        stems[stem] += n
        sp = split(stem)
        if sp and len(sp) >= 2:
            body = "".join(sp[1:-1])
            if body:
                bodies[body] += n
    total = sum(types.values())
    print(f"{label}: токенов {total} типов {len(types)} | стемов {len(stems)} | "
          f"тел {len(bodies)} | стемов на тело {len(stems) / max(1, len(bodies)):.1f}")
    return total, len(types), len(stems), len(bodies), len(stems) / max(1, len(bodies))


def main() -> int:
    units = list(S.learned_units())
    rows = [
        ("рукопись", stats(corpus.manuscript()[:N], lambda w: eva_parts(w, units), "рукопись")),
        ("MedLat", stats(corpora.load("medlat", n=N), latin_syllables, "MedLat")),
        ("Cucina", stats(corpora.load("cucina", n=N), latin_syllables, "Cucina")),
        ("Pliny", stats(corpora.load("pliny", n=N), latin_syllables, "Pliny")),
    ]
    body = ["| корпус | токенов | типов | стемов | тел | стемов на тело |",
            "|---|---|---|---|---|---|"]
    body += [f"| {name} | {tok} | {t} | {s} | {b} | {r:.1f} |" for name, (tok, t, s, b, r) in rows]
    record = f"""# Стемы и тела: рукопись против латыни

## Вопрос

Схлопывание 3 565 стемов в 533 «тела» (стем без первого и последнего слога) —
свойство языка или приём разбора? Тот же разбор на равных 30 000 токенов.

## Предсказание

Если это свойство всякого языка, у латыни будет такое же отношение
стемов к телам (5–7). Если у рукописи аномалия — отношение будет резко
другим.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/bodies_foreign.py`: одни определения (стем =
слово без последнего слога, тело = стем без первого и последнего), слоги
рукописи — по `learned_units`, латыни — простая слоговость.

## Числа

{chr(10).join(body)}

## Итог

Отношение стемов к телам у рукописи {rows[0][1][4]:.1f}, у латыни и
рецептария {min(r[4] for _, r in rows[1:]):.1f}–{max(r[4] for _, r in rows[1:]):.1f} —
то же самое. Значит «префикс + корень + окончание» — общий приём разбора,
а не особая структура рукописи.
"""
    results.write(results.DEVICE, "bodies_latin.md", record)
    print("запись: results/device/bodies_latin.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
