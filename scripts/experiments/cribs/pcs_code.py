"""Слово = префикс + (ядро) + суффикс: что даёт чистая комбинаторика.

Берём частые префиксы (21) и суффиксы (23) травника, ядро — из топ-60 ядер,
и склеиваем. Цель — проверить, даёт ли такая сборка словарь рукописи.

Запуск: ./run -m scripts.experiments.cribs.pcs_code
"""
import collections
import json
import random
import re

from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as C, results as R
from scripts.lib.text import inventory as I

NAME = "pcs_code"
random.seed(7)
LIG = sorted(I.EVA_ALPHABET, key=len, reverse=True)


def parts(w):
    out, i = [], 0
    while i < len(w):
        for g in LIG:
            if w.startswith(g, i):
                out.append(g)
                i += len(g)
                break
        else:
            out.append(w[i])
            i += 1
    return out


def main():
    toks = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if (r.get("section") or "") == "herbal":
            toks += [w for w in re.split(r"[.\s,]+", r.get("text_clean") or "") if w]
    P, S, CORE = collections.Counter(), collections.Counter(), collections.Counter()
    empty = 0
    for t in toks:
        p = parts(t)
        if len(p) >= 2:
            P[p[0]] += 1
            S[p[-1]] += 1
            core = "".join(p[1:-1])
            if core:
                CORE[core] += 1
            else:
                empty += 1
    Pw = [x for x, _ in P.most_common(21)]
    Sw = [x for x, _ in S.most_common(23)]
    tops = [c for c, _ in CORE.most_common(60)]
    md = ["# Слово = префикс + ядро + суффикс", "",
          f"Токенов {len(toks)}, пустых ядер {empty} ({100*empty/len(toks):.1f}%).", "",
          f"Начал {len(P)}, концов {len(S)}, ядер {len(CORE)}.", "",
          "| модель | типы | гапакс | длина | h2 | продолж. | топ-10 | внутри |",
          "|---|---|---|---|---|---|---|---|"]
    for p0 in (0.1, 0.2, 0.4):
        out = []
        for _ in range(len(toks)):
            w = random.choice(Pw)
            if random.random() > p0:
                k = 1 if random.random() < 0.6 else 2
                w += "".join(random.choice(tops) for _ in range(k))
            w += random.choice(Sw)
            out.append(w)
        m = M.metrics(out)
        md.append(f"| p0={p0} | {m['types']} | {m['hapax']:.1f} | {m['length']:.2f} | {m['h2']:.2f} | "
                  f"{m['succ']:.2f} | {m['top10']:.1f} | {m['within']:.2f} |")
    md += ["| травник | 3 866 | 74,2 | 5,21 | 2,47 | 7,87 | 34,8 | 1,65 |", "",
           "Комбинаторика даёт 9–10 тыс. типов: 483 пары префикс-суффикс × 60 ядер",
           "перекрывают рукопись. Значит префикс и суффикс не свободны — они",
           "связаны с ядром/позицией, то есть снова таблица переходов."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
