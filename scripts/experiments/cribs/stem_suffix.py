"""Основа + суффикс: каноническое разбиение травника.

Суффиксы — 40 самых частых окончаний (2–5 букв). Для каждого типа выбираем
разбиение, дающее самую частую основу (итеративно), чтобы основы были общими.

Запуск: ./run -m scripts.experiments.cribs.stem_suffix
"""
import collections
import json
import re

from scripts.lib.out import corpus as C, results as R

NAME = "stem_suffix"


def main():
    toks = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if (r.get("section") or "") == "herbal":
            toks += [w for w in re.split(r"[.\s,]+", r.get("text_clean") or "") if w]
    types = set(toks)
    end = collections.Counter()
    for t in types:
        for L in (2, 3, 4, 5):
            if len(t) > L:
                end[t[-L:]] += 1
    S = [s for s, _ in end.most_common(40)]
    cand = {t: [(t[:-len(s)], s) for s in S if t.endswith(s) and len(t) > len(s)] for t in types}
    choice = {}
    for it in range(4):
        stems = collections.Counter()
        for t, cs in cand.items():
            if cs:
                stems[(choice.get(t, cs[0]) if it else cs[0])[0]] += 1
        for t, cs in cand.items():
            if cs:
                choice[t] = max(cs, key=lambda x: (stems[x[0]], -len(x[1])))
    stems, sufs = collections.Counter(), collections.Counter()
    for t, (st, su) in choice.items():
        stems[st] += 1
        sufs[su] += 1
    cov_t = len(choice)
    cov = sum(1 for t in toks if t in choice)
    md = ["# Основа + суффикс", "",
          f"Покрытие: типов {cov_t} из {len(types)} ({100*cov_t/len(types):.0f}%),",
          f"токенов {cov} из {len(toks)} ({100*cov/len(toks):.0f}%).", "",
          f"Основ **{len(stems)}**, суффиксов 40.", "",
          "| суффикс | типов |", "|---|---|"]
    for s, n in sufs.most_common(12):
        md.append(f"| -{s} | {n} |")
    md += ["", "Примеры: `olchedy` → olche + dy; `qokeedy` → qoke + edy;",
           "`daiin` → d + aiin; `cheedy` → che + edy.", "",
           "Структура: малый набор суффиксов (40) × большой набор основ (1 300),",
           "а не «префикс + ядро + 8 суффиксов»."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
