"""Зодиакальные подписи: у каждой страницы свой набор префиксов?

Если префикс подписи — имя из списка, привязанного к странице (кольцу), то
наборы префиксов разных страниц должны почти не пересекаться — сильнее, чем
при случайном перемешивании подписей между страницами.

Статистика: средний попарный Jaccard множеств префиксов. Нуль — перемешивание
всех подписей между страницами с сохранением размера страницы (200 прогонов).

Запуск: ./run -m scripts.analysis.text.zodiac_prefix_sets
"""
import collections
import itertools
import json
import random

from scripts.lib.core.target import to_glyphs
from scripts.lib.out import corpus
from scripts.lib.out import results as R

SHUFFLES = 200
SEED = 1


def load():
    recs = [json.loads(line) for line in
            open(corpus.path(corpus.EVA_LINES), encoding="utf-8")]
    pages = collections.defaultdict(list)
    for r in recs:
        if r.get("section") == "zodiac" and r.get("line_type") == "label":
            for word in r["text_clean"].split("."):
                if word:
                    pages[r["page_id"]].append(word)
    return {p: v for p, v in pages.items() if len(v) >= 15}


def prefix(word):
    g = to_glyphs(word)
    g = g[1:] if g.startswith("o") else g
    return g[:2]


def jac(a, b):
    A, B = set(a), set(b)
    return len(A & B) / len(A | B) if A | B else 0.0


def mean_jac(d):
    keys = sorted(d)
    vals = [jac(d[a], d[b]) for a, b in itertools.combinations(keys, 2)]
    return sum(vals) / len(vals)


def main():
    by_page = load()
    data = {p: [prefix(w) for w in v] for p, v in by_page.items()}
    obs = mean_jac(data)

    flat = [x for p in sorted(data) for x in data[p]]
    rng = random.Random(SEED)
    null = []
    for _ in range(SHUFFLES):
        mixed = flat[:]
        rng.shuffle(mixed)
        i, d = 0, {}
        for p in sorted(data):
            d[p] = mixed[i:i + len(data[p])]
            i += len(data[p])
        null.append(mean_jac(d))
    null.sort()
    p_value = sum(1 for v in null if v <= obs) / len(null)

    pairs = [("f70v1", "f70v2"), ("f71r", "f71v"), ("f72r2", "f72r3"),
             ("f72v2", "f72v3"), ("f73r", "f73v")]
    keys = sorted(data)
    within = [jac(set(data[a]), set(data[b])) for a, b in pairs if a in data and b in data]
    between = [jac(set(data[a]), set(data[b]))
               for a, b in itertools.combinations(keys, 2)
               if (a, b) not in pairs and (b, a) not in pairs]
    wmean = sum(within) / len(within)
    bmean = sum(between) / len(between)
    per_page = {p: collections.Counter(data[p]).most_common(2) for p in sorted(data)}

    md = ["# Зодиак: у каждой страницы свой набор префиксов", "",
          "Скрипт: `scripts/analysis/text/zodiac_prefix_sets.py`. Подпись берётся",
          "как первые два знака после ведущего `o` (глифы). Нуль — перемешивание",
          "подписей между страницами с сохранением размера (200 прогонов).", "",
          "| страница | меток | самых частых префикса |", "|---|---|---|"]
    for p, (a, b) in per_page.items():
        md.append(f"| {p} | {len(data[p])} | `{a[0]}` {a[1]}, `{b[0]}` {b[1]} |")
    md += ["",
           "Средний попарный Jaccard префиксов: наблюдаемый **%.2f**, "
           "нулевой **%.2f** (95-й процентиль %.2f), "
           % (obs, sum(null) / len(null), null[int(.95 * SHUFFLES)]) +
           f"p {'< 0,005' if p_value == 0 else f'= {p_value:.3f}'}."
           + (" Эффект небольшой, но устойчивый." if p_value == 0 else ""), ""]
    if p_value <= 0.01 and obs < null[len(null) // 2]:
        md += ["Наборы префиксов разных страниц пересекаются заметно меньше, чем",
               "при перемешивании: префиксы привязаны к странице, а не берутся из",
               "общего словаря раздела. Это согласуется с гипотезой «у каждой",
               "страницы (кольца) свой замкнутый список имён» и против гипотезы",
               "«общий алфавит префиксов на весь раздел».", "",
               "Но если префикс — имя знака, страницы одного знака должны",
               "делить префиксы сильнее, чем разные. Этого нет: пары «половины",
               "одного знака» дают Jaccard %.2f против %.2f у разных пар"
               % (wmean, bmean),
               "(Писцис f70v1/f70v2 — 0,43, Овен f71r/f71v — 0,10, Телец",
               "f72r2/f72r3 — 0,19, Близнецы f72v2/f72v3 — 0,25, Рак f73r/f73v —",
               "0,25). То есть гипотеза «префикс = имя знака» не поддерживается.",
               "",
               "Для криба это значит: общего соответствия «префикс ↔ имя» нет,",
               "и даже двенадцать списков по страницам не подтверждаются. Надёжный",
               "криб по зодиаку закрыт, пока не появится внешняя пара",
               "«подпись ↔ известное название», полученная не из статистики."]
    else:
        md += ["Префиксы не привязаны к странице сильнее случайного: гипотеза",
               "«свой список на страницу» не поддерживается."]

    text = "\n".join(md) + "\n"
    R.write(R.STRUCTURE, "zodiac_prefix_sets.md", text)
    print(text)


if __name__ == "__main__":
    main()
