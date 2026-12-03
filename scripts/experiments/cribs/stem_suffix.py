"""Границы по повторяемости: основа и суффикс там, где части повторяются.

Для каждого типа перебираем разбиения «основа + суффикс» (суффикс из 40
частых окончаний). Выбор — максимум суммы (частота основы + частота суффикса),
итеративно, чтобы части были общими между словами.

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
    choice = {t: cs[0] for t, cs in cand.items() if cs}
    for _ in range(4):
        st, su = collections.Counter(), collections.Counter()
        for t, (a, b) in choice.items():
            st[a] += 1
            su[b] += 1
        for t, cs in cand.items():
            if cs:
                choice[t] = max(cs, key=lambda x: st[x[0]] + su[x[1]])
    st, su = collections.Counter(), collections.Counter()
    for t, (a, b) in choice.items():
        st[a] += 1
        su[b] += 1
    md = ["# Границы по повторяемости", "",
          f"Покрытие: типов {len(choice)} из {len(types)} ({100*len(choice)/len(types):.0f}%),",
          f"токенов {sum(1 for t in toks if t in choice)} из {len(toks)} "
          f"({100*sum(1 for t in toks if t in choice)/len(toks):.0f}%).", "",
          f"Основ **{len(st)}**, суффиксов **{len(su)}**.", "",
          "| суффикс | типов |", "|---|---|"]
    for s, n in su.most_common(10):
        md.append(f"| -{s} | {n} |")
    md += ["", "| основа | типов |", "|---|---|"]
    for s, n in st.most_common(10):
        md.append(f"| {s} | {n} |")
    md += ["", "Примеры:",
           "`daiin` → d + aiin; `olchedy` → olche + dy; `qokeedy` → qoke + edy;",
           "`cheedy` → che + edy; `chol` → ch + ol.", "",
           "Граница — не «один глиф-ядро», а повторяемость частей в разных словах;",
           "поэтому короткие слова вроде `daiin` разбираются как d + aiin."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
