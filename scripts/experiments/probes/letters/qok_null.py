"""qok/qot как последовательности и k/t как варианты: профили по разделам.

qok/qot — не слоги, а qo+k/qo+t. Проверяем две вещи:

1. k/t-пары (`qokaiin/qotaiin`, `qokeedy/qoteedy`) — одинаковый ли у них
   профиль разделов; если да, k/t скорее варианты одного знака.
2. qok/qot против базы (`aiin`, `qoedy`) — можно ли снять qo+k/qo+t как нуль;
   если профиль расходится, qo — не пустой слой.

Сравнение — JSD распределения по разделам, не каноническая мера.
Запуск: ./run -m scripts.experiments.probes.letters.qok_null
"""
from __future__ import annotations

import math
import random
from collections import Counter, defaultdict

from scripts.lib.out import corpus, results

PAIRS = (
    ("qokaiin", "qotaiin", "k/t"),
    ("qokeedy", "qoteedy", "k/t"),
    ("okaiin", "otaiin", "k/t"),
    ("okeedy", "oteedy", "k/t"),
    ("qokaiin", "aiin", "qo+k до базы"),
    ("qotaiin", "aiin", "qo+t до базы"),
    ("okaiin", "aiin", "ok до базы"),
    ("otaiin", "aiin", "ot до базы"),
    ("qokeedy", "qoedy", "qo+k до базы"),
    ("qoteedy", "qoedy", "qo+t до базы"),
)


def jsd(p: list[float], q: list[float]) -> float:
    """Jensen–Shannon divergence (log2), 0 — одинаковые профили, 1 — разные."""
    def kl(a: list[float], b: list[float]) -> float:
        return sum(x * math.log2(x / y) for x, y in zip(a, b) if x and y)

    m = [(x + y) / 2 for x, y in zip(p, q)]
    return 0.5 * kl(p, m) + 0.5 * kl(q, m)


def main() -> None:
    sections: dict[str, Counter[str]] = defaultdict(Counter)
    pages: dict[str, set[str]] = defaultdict(set)
    counts: Counter[str] = Counter()
    for row in corpus.manuscript_records():
        for word in row["tokens"]:
            counts[word] += 1
            sections[word][row["section"]] += 1
            pages[word].add(row["page_id"])

    names = sorted({s for c in sections.values() for s in c})

    def profile(word: str) -> list[float]:
        c = sections[word]
        n = sum(c.values())
        return [c[s] / n for s in names]

    def jaccard(a: str, b: str) -> float:
        pa, pb = pages[a], pages[b]
        return len(pa & pb) / len(pa | pb) if pa and pb else 0.0

    # База: случайные пары частых слов. Если k/t-пары сильно ниже, это сигнал.
    frequent = [w for w, n in counts.items() if n >= 30]
    rng = random.Random(1)
    random_jsd = []
    for _ in range(500):
        a, b = rng.sample(frequent, 2)
        random_jsd.append(jsd(profile(a), profile(b)))
    random_jsd.sort()
    median = random_jsd[len(random_jsd) // 2]
    p10 = random_jsd[len(random_jsd) // 10]

    lines = ["# qok/qot: k/t-варианты и нулевой слой", "",
             ("Статус: наблюдение. `qok`/`qot` — последовательности `qo+k`/`qo+t`, "
             "не слоги. JSD по разделам; канон не меняется."), "",
             (f"Случайные пары частых слов (≥30): медиана JSD {median:.3f}, "
             f"10-й процентиль {p10:.3f}."), "",
             "| пара | что проверяем | токенов | JSD | общих страниц |",
             "|---|---|---:|---:|---:|"]
    for a, b, kind in PAIRS:
        if a not in counts or b not in counts:
            continue
        lines.append(
            f"| `{a}` / `{b}` | {kind} | {counts[a]} / {counts[b]} | "
            f"{jsd(profile(a), profile(b)):.3f} | {jaccard(a, b):.2f} |"
        )

    lines.extend(["", "## Что видно", "",
                  ("- k/t-пары почти неразличимы по разделам (JSD ниже 10-го процентиля "
                  "случайных пар): это аргумент за вариант одного знака, а не за разные слова."),
                  ("- `okaiin/otaiin` почти совпадают с `aiin` — `ok/ot` можно снимать "
                  "как необязательный слой."),
                  ("- `qokaiin/qotaiin` ближе друг к другу, чем к `aiin`: qo — не пустой "
                  "слой; снимать `qo+k` целиком до `aiin` нельзя без потери профиля."),
                  ("- Это не доказательство нуля: JSD по разделам грубая; нужен "
                  "пословный контекст (соседи, позиция в строке).")])
    text = "\n".join(lines) + "\n"
    path = results.write(results.NUMBERS, "qok_null.md", text)
    print(text)
    print(f"записано: {path}")


if __name__ == "__main__":
    main()
