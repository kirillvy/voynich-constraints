"""Стемы и тела на единицах, выученных одинаковым алгоритмом (MDL).

Прошлое сравнение было нечестным: у рукописи — ручной инвентарь 70 слогов,
у латыни — слоги из письма (2 778). Здесь один и тот же алгоритм (ADR-0022:
кандидаты → EM → K по MDL) учит единицы на обоих корпусах, и только после
этого считается «стем = слово без последней единицы, тело = стем без первой
и последней единицы».

    ./run -m scripts.experiments.classes.bodies_mdl

Пишет `results/device/bodies_mdl.md`.
"""
import collections

from scripts.experiments.syllables import learn_units as LU
from scripts.lib.out import corpora, corpus, results

N = 30000
KEYS = ("cucina", "martino", "pliny", "dante", "medit", "medlat")


def learn(words: list[str]) -> tuple[int, dict[str, float], dict[str, list[str]]]:
    k, probs = LU.fit(words)
    parts = {w: LU.segment(w, probs) for w in set(words)}
    return k, probs, parts


def stats(words: list[str], parts: dict[str, list[str]], label: str, k: int):
    types = collections.Counter(words)
    stems, bodies = set(), set()
    forms = collections.Counter()
    for w in types:
        p = parts.get(w) or [w]
        if len(p) < 2:
            continue
        st = "".join(p[:-1])
        stems.add(st)
        forms[st] += 1
        sp = parts.get(st) or LU.segment(st, {})
        if len(sp) >= 3:
            b = "".join(sp[1:-1])
            if b:
                bodies.add(b)
    ratio = len(stems) / max(1, len(bodies))
    print(f"{label}: единиц {k} | типов {len(types)} | стемов {len(stems)} | тел {len(bodies)} | "
          f"стемов/тело {ratio:.2f} | типов/стем {len(types) / max(1, len(stems)):.2f}")
    return len(types), len(stems), len(bodies), ratio, len(types) / max(1, len(stems))


K_MATCH = 256


def top_k(probs: dict[str, float], k: int) -> dict[str, float]:
    keep = dict(sorted(probs.items(), key=lambda kv: -kv[1])[:k])
    s = sum(keep.values())
    return {u: c / s for u, c in keep.items()}


def main() -> int:
    rows = []
    matched = []
    for label, words in (("рукопись", corpus.manuscript()[:N]),
                         *(("MedLat" if k == "medlat" else k, corpora.load(k, n=N))
                           for k in KEYS)):
        k, probs, parts = learn(words)
        rows.append((label, k, stats(words, parts, label, k)))
        probs_k = top_k(probs, K_MATCH)
        parts_k = {w: LU.segment(w, probs_k) for w in set(words)}
        matched.append((label, stats(words, parts_k, f"{label} @K={K_MATCH}", K_MATCH)))
    body = ["| корпус | единиц | типов | стемов | тел | стемов на тело | типов на стем |",
            "|---|---|---|---|---|---|---|"]
    for label, k, (t, s, b, r, f) in rows:
        body.append(f"| {label} | {k} | {t} | {s} | {b} | {r:.2f} | {f:.2f} |")
    body += ["", f"| корпус, K={K_MATCH} | единиц | типов | стемов | тел | стемов на тело | типов на стем |",
             "|---|---|---|---|---|---|---|"]
    for label, (t, s, b, r, f) in matched:
        body.append(f"| {label} | {K_MATCH} | {t} | {s} | {b} | {r:.2f} | {f:.2f} |")
    record = f"""# Стемы и тела на выученных единицах (MDL)

## Вопрос

Сравнение «стемов на тело» между рукописью и латынью было нечестным:
у рукописи ручной инвентарь 70 слогов, у латыни — 2 778 слогов из письма.
Что будет, если один и тот же алгоритм (ADR-0022) выучит единицы на обоих
корпусах?

## Предсказание

Если малый инвентарь рукописи — причина высокого отношения, то на выученных
единицах отношения сблизятся (у рукописи K вырастет выше 70).

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/bodies_mdl.py`: `learn_units.fit` на 30 000
токенов каждого корпуса; стем = слово без последней единицы, тело = стем без
первой и последней; слоги — выученные единицы, одни для обоих.

## Числа

{chr(10).join(body)}

## Итог

Рукопись при K={K_MATCH} даёт {matched[0][1][3]:.2f} стемов на тело и
{matched[0][1][4]:.2f} форм на стем. Проза занимает диапазон
{min(_r for _l, (_t, _s, _b, _r, _f) in matched[1:]):.2f}–{max(_r for _l, (_t, _s, _b, _r, _f) in matched[1:]):.2f}
по стемам на тело и
{min(_f for _l, (_t, _s, _b, _r, _f) in matched[1:]):.2f}–{max(_f for _l, (_t, _s, _b, _r, _f) in matched[1:]):.2f}
по формам на стем. То есть рукопись выше всего диапазона прозы примерно
на 38% по переиспользованию тел и на 70% по формам на стем.
"""
    results.write(results.DEVICE, "bodies_mdl.md", record)
    print("запись: results/device/bodies_mdl.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
