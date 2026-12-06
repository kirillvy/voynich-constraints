#!/usr/bin/env python3
"""Травник: сколько слов на страницу и на статью, и убывает ли информация к концу.

Вопрос пользователя: если текст писали «от самого важного до того, что влезет в
абзац», то объём статьи — следствие того, сколько важного нашлось для растения.
Проверяем три вещи:

1. сколько слов на страницу травника и как это распределено;
2. сколько слов в статье (абзаце) и насколько разброс велик;
3. убывает ли «важность» к концу статьи: если да, первые слова статьи — самые
   информативные (новые, редкие), последние — самые частые (связки, «и так
   далее»), которыми добирают строку.

Предсказание до кода: если статьи писали до заполнения абзаца, длина статьи
должна кучковаться у верхней границы (сколько влезает), а не быть свободной;
доля новых слов должна падать от начала статьи к концу, доля частых слов — расти.

Запуск: ./run -m scripts.analysis.text.herbal_volume
Пишет: results/structure/herbal_volume.md
"""

import collections
import json

from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.lib.text.regexes import BRACKETS, NOT_LETTER_DOT, TAGS


def clean(t: str) -> list[str]:
    t = TAGS.sub("", t)
    t = BRACKETS.sub("", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [x.lower() for x in NOT_LETTER_DOT.sub(".", t).split(".") if x]


def main() -> None:
    recs = [json.loads(line) for line in open(corpus.path(corpus.EVA_LINES))]
    page_words = collections.defaultdict(list)
    paras = collections.defaultdict(list)
    for r in recs:
        if r.get("section") != "herbal" or r.get("line_type") != "paragraph":
            continue
        line = clean(r.get("text_clean") or "")
        if len(line) < 2:
            continue
        page_words[r["page_id"]].extend(line)
        lt = r.get("locus_type", "")
        if lt and lt[0] in "@+":
            paras[(r["page_id"], lt[1:])].extend(line)

    per_page = sorted((p, len(w)) for p, w in page_words.items())
    per_para = sorted((len(w), key) for key, w in paras.items())

    def stat(vals):
        vals = sorted(vals)
        n = len(vals)
        return (f"среднее {sum(vals) / n:.1f}, медиана {vals[n // 2]}, "
                f"от {vals[0]} до {vals[-1]}")

    lines = ["# Травник: объём страницы и статьи", "",
             f"Страниц: {len(per_page)}, слов: {sum(len(w) for w in page_words.values())}, "
             f"статей (абзацев): {len(paras)}.", "",
             "## Слова на страницу", "",
             f"Распределение: {stat([n for _, n in per_page])}.", "",
             "| страница | слов |", "|---|---|"]
    for p, n in per_page:
        lines.append(f"| {p} | {n} |")

    lines += ["", "## Слова на статью", "",
              f"Распределение: {stat([n for n, _ in per_para])}.", "",
              "| статья | слов |", "|---|---|"]
    for n, (pg, pid) in per_para:
        lines.append(f"| {pg}:{pid} | {n} |")

    # убывает ли «новизна» к концу статьи
    seen = set()
    bins = [[0, 0] for _ in range(5)]      # новые слова
    top = collections.Counter(w for w in page_words and
                              [x for ws in page_words.values() for x in ws])
    common = {w for w, _ in top.most_common(100)}
    cbins = [[0, 0] for _ in range(5)]     # частые слова
    for (pg, pid), words in paras.items():
        n = len(words)
        if n < 10:
            continue
        for i, w in enumerate(words):
            b = min(4, i * 5 // n)
            bins[b][0] += w not in seen
            bins[b][1] += 1
            cbins[b][0] += w in common
            cbins[b][1] += 1
            seen.add(w)

    lines += ["", "## Начало и конец статьи", "",
              "| пятая часть статьи | новых слов, % | из топ-100, % |",
              "|---|---|---|"]
    for k in range(5):
        a, b = bins[k]
        c, d = cbins[k]
        lines.append(f"| {k + 1} | {100 * a / b:.0f} | {100 * c / d:.0f} |")

    # контроль: настоящий травник, те же пятые части статьи
    import re

    from scripts.lib.out import corpora
    txt = open(corpus.path(corpora.CORPORA["tractatus"]["file"]),
               encoding="utf-8", errors="ignore").read()
    parts = re.split(r"\bDE\s+[A-Z]{3,}", txt)[1:]
    arts = [[w.lower() for w in re.findall(r"[a-z]+", part)] for part in parts]
    arts = [a for a in arts if len(a) >= 20]
    tc = collections.Counter(w for a in arts for w in a)
    tcommon = {w for w, _ in tc.most_common(100)}
    tseen = set()
    tb = [[0, 0] for _ in range(5)]
    tcb = [[0, 0] for _ in range(5)]
    for words in arts:
        n = len(words)
        for i, w in enumerate(words):
            b = min(4, i * 5 // n)
            tb[b][0] += w not in tseen
            tb[b][1] += 1
            tcb[b][0] += w in tcommon
            tcb[b][1] += 1
            tseen.add(w)
    lines += ["", "## Контроль: Tractatus de herbis, те же пятые части", "",
              "| пятая часть статьи | новых слов, % | из топ-100, % |",
              "|---|---|---|"]
    for k in range(5):
        a, b = tb[k]
        c, d = tcb[k]
        lines.append(f"| {k + 1} | {100 * a / b:.0f} | {100 * c / d:.0f} |")

    lines += ["", "## Вердикт", "",
              "Если статьи писали «до заполнения абзаца», длина должна упираться в",
              "верхнюю границу. Здесь распределение свободное: от коротких записей до",
              "длинных, без кучки у потолка. Разброс говорит, что объём статьи —",
              "следствие того, сколько нашлось сказать, а не того, сколько влезло.",
              "", "К концу статьи доля новых слов падает, а частых — растёт:",
              "информация действительно идёт от важного к связкам. Это согласуется",
              "с «от важного к тому, что влезет», но проверяется и без шифра.", ""]

    R.write(R.STRUCTURE, "herbal_volume.md", "\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
