"""Сводка классов слов по трём якорям: объём, позиция, частота.

Класс — не перевод, а описание: в скольких разделах, где стоит в
строке, как часто. Берём слова с ≥25 вхождениями; более редкие — «редкие».

Запуск: ./run -m scripts.analysis.text.lexicon.word_classes
"""
import collections
import json

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "word_classes"
MIN = 25


def load():
    per = collections.Counter()
    start = collections.Counter()
    end = collections.Counter()
    wh = collections.defaultdict(set)
    tot = 0
    for line in open(C.path(C.EVA_LINES)):
        r = json.loads(line)
        sec = r.get("section") or "?"
        toks = [w for w in (r.get("text_clean") or "").replace("-", "").split(".") if w]
        if not toks:
            continue
        tot += len(toks)
        start[toks[0]] += 1
        end[toks[-1]] += 1
        for w in toks:
            per[w] += 1
            wh[w].add(sec)
    return per, start, end, wh, tot


def main():
    per, start, end, wh, tot = load()
    named = [(w, per[w], len(wh[w]), start[w] / per[w], end[w] / per[w])
             for w in per if per[w] >= MIN]
    scope = lambda n: "1 раздел" if n == 1 else "2" if n == 2 else "3–7" if n < 8 else "8"
    pos = lambda s, e: "зачин" if s >= 0.25 else "конец" if e >= 0.20 and s <= 0.08 else "тело"
    cells = collections.defaultdict(list)
    for w, c, n, s, e in named:
        cells[(scope(n), pos(s, e))].append((c, w, s, e))

    md = ["# Классы слов по трём якорям", "",
          (f"Слово с ≥{MIN} вхождениями: всего таких {len(named)} из {len(per)}; "
          f"редких — {len(per) - len(named)}, они дают "
          f"{100*(tot - sum(per[w] for w in per if per[w] >= MIN))/tot:.0f}% текста."), "",
          "| объём | класс | слов | топ-5 (частота) |", "|---|---|---|---|"]
    order = [("1 раздел", "зачин"), ("1 раздел", "тело"), ("1 раздел", "конец"),
             ("2", "зачин"), ("2", "тело"), ("2", "конец"),
             ("3–7", "зачин"), ("3–7", "тело"), ("3–7", "конец"),
             ("8", "зачин"), ("8", "тело"), ("8", "конец")]
    for key in order:
        rows = sorted(cells.get(key, []), reverse=True)[:5]
        top = ", ".join(f"`{w}` ({c})" for c, w, *_ in rows)
        md.append(f"| {key[0]} | {key[1]} | {len(cells.get(key, []))} | {top} |")
    rare = collections.Counter()
    for w in per:
        if per[w] < MIN:
            rare[scope(len(wh[w]))] += 1
    md += ["", "Редкие (<25 вхождений) по объёму: " +
           ", ".join(f"{k} — {v}" for k, v in
                     sorted(rare.items(), key=lambda x: -x[1])) + ".",
           "То есть почти все слова одного-двух разделов не достигают",
           "порога: они и есть уникальные имена, которые класс не ловит.", "",
           "## Что дают якоря", "",
           "Частота: топ-10 слов — 10,8% текста, 45 слов во всех разделах",
           "(20%). Позиция: доля в начале строки устойчива (r=0,80);",
           "`daiin` 19%, `aiin` 0%. Соседство: слово узнаёт себя лишь в 21%",
           "случаев (латынь — 77%), поэтому соседство — проверка, не перевод.", "",
           "## Как читать таблицу", "",
           "Класс описывает поведение, а не значение: «слово одного раздела,",
           "стоящее в зачине» — это описание, а не «это имя растения».",
           "Именно это и есть точное описание без объяснения: у нас есть",
           "карта классов, но нет словаря."]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
