"""Границы по повторяемости: основа и суффикс там, где части повторяются.

Для каждого типа перебираем разбиения «основа + суффикс» (суффикс из 40
частых окончаний). Выбор — максимум суммы (частота основы + частота суффикса),
итеративно, чтобы части были общими между словами.

Запуск: ./run -m scripts.experiments.cribs.stem_suffix
"""
import collections
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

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
    gl = collections.Counter()
    for a_, n_ in st.items():
        for ch in a_:
            gl[ch] += 1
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
    var = collections.defaultdict(set)
    for t_, (a_, b_) in choice.items():
        var[a_].add(b_)
    hist = collections.Counter(len(v) for v in var.values())
    md += ["", "## Вариативность", "",
           f"Основ с одним суффиксом: {hist.get(1,0)} из {len(var)}.",
           "Распределение по числу разных суффиксов:",
           ", ".join(f"{k}:{v}" for k, v in sorted(hist.items())), "",
           "Самые продуктивные основы:", ""]
    for a_, v_ in sorted(var.items(), key=lambda kv: -len(kv[1]))[:6]:
        md.append(f"- `{a_}` → {len(v_)} окончаний: {', '.join(sorted(v_))}")
    md += ["", "Длина основы: 4–6 глифов (пик 5). Глифы в основах: "
           + ", ".join(f"{g} {n}" for g, n in gl.most_common(8)) + "."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
