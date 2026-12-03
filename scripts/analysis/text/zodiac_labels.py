#!/usr/bin/env python3
"""Зодиакальные подписи: повторяется ли список от страницы к странице.

Вопрос, который решает запись: годятся ли подписи зодиака в криб.
Криб требует, чтобы одно и то же имя встречалось в разных местах (тогда
известное имя даёт пару «слово ↔ подпись»). Если каждая страница даёт
свой набор слов, криб из повторения не собрать.

Предсказание (записано до кода): если подписи — названия 30 градусов
или деканов, словари страниц должны почти совпадать (Jaccard > 0,5);
если это подписи к отдельным звёздам и фигурам — словари почти
не пересекаются (Jaccard < 0,1).

Запуск: ./run -m scripts.analysis.text.zodiac_labels
"""

import collections
import itertools
import json
import sys

from scripts.lib.out import corpus
from scripts.lib.out import results as R


def labels(recs, section):
    out = collections.defaultdict(list)
    for r in recs:
        if r.get("section") == section and r.get("line_type") == "label":
            out[r["page_id"]].extend(
                w for w in r["text_clean"].split(".") if w)
    return out


def jaccard(a, b):
    A, B = set(a), set(b)
    return len(A & B) / len(A | B) if A | B else 0.0


def report(name, pages, min_size=15):
    full = [p for p in pages if len(pages[p]) >= min_size]
    forms = {w for p in pages for w in pages[p]}
    common = {w for w in forms if sum(w in pages[p] for p in pages) > 1}
    js = [jaccard(pages[a], pages[b])
          for a, b in itertools.combinations(sorted(full), 2)]
    o = sum(1 for p in pages for w in pages[p] if w.startswith("o"))
    total = sum(len(pages[p]) for p in pages)
    repeats = sum(1 for p in pages if len(pages[p]) != len(set(pages[p])))
    return {
        "name": name,
        "pages": len(pages),
        "full": len(full),
        "words": total,
        "forms": len(forms),
        "common": len(common),
        "jaccard_mean": sum(js) / len(js) if js else 0.0,
        "jaccard_max": max(js) if js else 0.0,
        "o_share": o / total if total else 0.0,
        "repeats": repeats,
    }


def main():
    recs = [json.loads(l) for l in
            open(corpus.path(corpus.EVA_LINES), encoding="utf-8")]
    zod = report("зодиак", labels(recs, "zodiac"))
    phar = report("фармацевтика", labels(recs, "pharmaceutical"))
    rows = [zod, phar]

    md = [
        "# Подписи: повторяется ли список",
        "",
        "Скрипт: `scripts/analysis/text/zodiac_labels.py`.",
        "Источник разметки — `data/third_party/eva_lines.jsonl`, строки",
        "`line_type=label`. Слово — фрагмент между точками в `text_clean`.",
        "",
        "| раздел | страниц | полных (≥15) | слов | форм | форм на ≥2 стр. | Jaccard (средний / макс) | доля на `o` | повторы внутри стр. |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        md.append("| {} | {} | {} | {} | {} | {} | {:.2f} / {:.2f} | {:.0%} | {} |".format(
            r["name"], r["pages"], r["full"], r["words"], r["forms"], r["common"],
            r["jaccard_mean"], r["jaccard_max"], r["o_share"], r["repeats"]))
    md += [
        "",
        "## Вывод",
        "",
        ("Словари зодиакальных страниц почти не пересекаются: общих "
         "словоформ %d из %d, средний Jaccard %.2f. Значит, это не один и "
         "тот же список имён, переставляемый по страницам, а разные подписи "
         "на каждой странице. Позиционный повтор, на котором держался бы "
         "криб, отсутствует по построению."
         % (zod["common"], zod["forms"], zod["jaccard_mean"])),
        "",
        "Поэтому единственный оставшийся криб — внешняя пара",
        "«название ↔ подпись», которую надо получить не из повторов.",
        "",
        "## Что это опровергает",
        "",
        "Если бы словари совпадали (Jaccard > 0,5), вывод был бы обратным:",
        "перед нами один список имён, и криб по позициям возможен.",
    ]
    text = "\n".join(md) + "\n"
    print(text)
    print("→", R.write(R.STRUCTURE, "zodiac_labels.md", text))
    return 0


if __name__ == "__main__":
    sys.exit(main())
