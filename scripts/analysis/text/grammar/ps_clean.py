"""Как часто префикс и суффикс — «неизуродованные» (канонические) формы.

Канон берётся из небанковской части: P и S, встретившиеся ≥20 раз.
Разбивка по маркерам: нет / e-y по краям / ke-ky.

Запуск: ./run -m scripts.analysis.text.grammar.ps_clean
"""
import collections
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

CORES = ["aii", "ai", "ii", "ee", "eo", "ea", "o", "a", "e", "i"]
NAME = "ps_clean"


def split(w):
    for c in CORES:
        i = w.find(c)
        if i > 0:
            return w[:i], c, w[i + len(c):]
    return w, "", ""


def kind(w):
    if "ke" in w or "ky" in w:
        return "ke/ky"
    if re.search(r"^e|e$|^y|y$", w):
        return "e/y"
    return "нет"


def main():
    rows = [json.loads(l) for l in open(C.path(C.EVA_LINES))]
    allw = [(r.get("section"), w) for r in rows
            for w in re.split(r"[^a-z]+", (r.get("text_clean") or "").lower()) if w]
    ot = [(s, w) for s, w in allw if s != "pharmaceutical"]
    ph = [(s, w) for s, w in allw if s == "pharmaceutical"]
    P = collections.Counter(split(w)[0] for _, w in ot)
    S = collections.Counter(split(w)[2] for _, w in ot)
    cp = {p for p, n in P.items() if n >= 20}
    cs = {s for s, n in S.items() if n >= 20}

    def table(items):
        c = collections.Counter()
        for _, w in items:
            p, _, s = split(w)
            c[("P+S+" if p in cp and s in cs else "побитые", kind(w))] += 1
        tot = sum(c.values())
        return tot, c

    md = ["# Неизуродованные P/S: как часто встречаются", "",
          ("Канон: префикс/суффикс, встретившиеся вне банок ≥20 раз "
          f"(префиксов {len(cp)}, суффиксов {len(cs)})."), "",
          "| корпус | чистые P+S | из них без маркера | e/y | ke/ky | побитые |",
          "|---|---|---|---|---|---|"]
    for name, items in (("вся рукопись", allw), ("вне фармацевтики", ot),
                        ("фармацевтика", ph)):
        tot, c = table(items)
        clean = sum(n for (k, _), n in c.items() if k == "P+S+")
        md.append(f"| {name} | {100*clean/tot:.1f}% | {100*c[('P+S+','нет')]/tot:.1f}% "
                  f"| {100*c[('P+S+','e/y')]/tot:.1f}% | {100*c[('P+S+','ke/ky')]/tot:.1f}% "
                  f"| {100*(tot-clean)/tot:.1f}% |")
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
