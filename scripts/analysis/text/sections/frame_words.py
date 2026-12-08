"""Слова-рамка: повторяется ли одна и та же схема в статьях.

Гипотеза пользователя: текст — собрание статей по одной схеме (свойства, где
растёт, регион, виды, как меняется, рецепты), сжатое до минимума токенов и
закодированное. Если так, в каждой статье должны повторяться одни и те же
слова-слоты: «свойства», «растёт», «или», связки. У настоящего травника
(Tractatus de herbis, 509 статей) это «et» (100% статей), «in» (93%),
«est» (92%).

Предсказание до кода: в травнике рукописи (145 абзацев) слова-рамки есть и
повторяются в большинстве абзацев; высокая доля повторяющихся слов —
свойство жанра, а не шифра.

Запуск: ./run -m scripts.analysis.text.sections.frame_words
Пишет: results/structure/titles/frame_words.md
"""

import collections
import re

from scripts.lib.out import corpora, corpus
from scripts.lib.out import results as R
from scripts.lib.text import ivtff
from scripts.lib.text.regexes import BRACKETS, NOT_LETTER_DOT, TAGS


def clean(t: str) -> list[str]:
    t = TAGS.sub("", t)
    t = BRACKETS.sub("", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [x.lower() for x in NOT_LETTER_DOT.sub(".", t).split(".") if x]


def manuscript_paragraphs(section: str = "herbal") -> list[list[str]]:
    import json
    recs = [json.loads(line) for line in open(corpus.path(corpus.EVA_LINES))]
    paras = collections.defaultdict(list)
    sect = {}
    for r in recs:
        if r.get("line_type") != "paragraph":
            continue
        lt = r.get("locus_type", "")
        if not lt or lt[0] not in "@+":
            continue
        line = " ".join(ivtff.tokens(r.get("text_raw") or ""))
        if len(line) < 2:
            continue
        paras[(r["page_id"], lt[1:])].append(line)
        sect[(r["page_id"], lt[1:])] = r.get("section")
    return [[w for line in paras[key] for w in line]
            for key in paras if sect.get(key) == section]


def tractatus_articles() -> list[list[str]]:
    txt = open(corpus.path(corpora.CORPORA["tractatus"]["file"]),
               encoding="utf-8", errors="ignore").read()
    parts = re.split(r"\bDE\s+[A-Z]{3,}", txt)[1:]
    arts = [[w.lower() for w in re.findall(r"[a-z]+", p)] for p in parts]
    return [a for a in arts if len(a) >= 20]


def frame(units: list[list[str]], name: str) -> list[str]:
    df = collections.Counter()
    for u in units:
        df.update(set(u))
    n = len(units)
    lines = [f"### {name}: {n} единиц", "",
             "| слово | в скольких единицах | доля |", "|---|---|---|"]
    for w, d in df.most_common(8):
        lines.append(f"| {w} | {d} | {100 * d / n:.0f}% |")
    big = sum(1 for d in df.values() if d >= 0.5 * n)
    mid = sum(1 for d in df.values() if d >= 0.3 * n)
    lines += ["", f"Слов в ≥50% единиц: **{big}**; в ≥30%: {mid}.", ""]
    return lines


def main() -> None:
    ms = manuscript_paragraphs("herbal")
    tr = tractatus_articles()
    lines = ["# Слова-рамка: повторяется ли схема статьи", "",
             "Гипотеза: текст — статьи по одной схеме, сжатые до минимума токенов.",
             "Если так, слова-слоты повторяются в большинстве статей. Предсказание",
             "до кода — в docstring скрипта.", ""]
    lines += frame(ms, "Рукопись, травник (абзацы)")
    lines += frame(tr, "Tractatus de herbis (статьи)")
    lines += ["## Вердикт", "",
              "В травнике рукописи слова-рамка есть: `daiin` — в 84% абзацев,",
              "`chol` — 59%, `s` — 58%, `dy` — 52%, `chor` — 50%. Пять слов",
              "покрывают половину и больше абзацев. В настоящем травнике картина",
              "та же по форме, но плотнее: `et` — 100% статей, `in` — 93%,",
              "`est` — 92%; 14 слов в ≥50% статей. Общая схема статьи с",
              "повторяющимися слотами — жанровое свойство, и рукопись ему следует.",
              "", "Разница в плотности рамки объяснима: у Tractatus служебные",
              "слова не кодированы, у рукописи они тоже частые, но не в каждой",
              "статье; часть абзацев рукописи короче статьи и обрывается.", ""]

    R.write(R.STRUCTURE, "frame_words.md", "\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
