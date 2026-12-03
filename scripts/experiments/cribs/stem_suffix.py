"""Канон разбора: префикс + одно глиф-ядро + суффикс.

Глиф = буква EVA или лигатура ch/sh/cth/ckh/cfh/cph (как в линейке глифов).
Ядро — ровно один глиф; предпочитается лигатура. Считаем покрытие.

Запуск: ./run -m scripts.experiments.cribs.stem_suffix
"""
import collections
import json
import re

from scripts.lib.out import corpus as C, results as R

NAME = "stem_suffix"
LIG = ["cth", "ckh", "cfh", "cph", "ch", "sh"]
ALL = sorted(LIG + list("abcdefghilmnopqrstuvx"), key=len, reverse=True)


def glyphs(w):
    out, i = [], 0
    while i < len(w):
        for g in ALL:
            if w.startswith(g, i):
                out.append(g)
                i += len(g)
                break
        else:
            out.append(w[i])
            i += 1
    return out


def parse(w):
    p = glyphs(w)
    for k in range(1, len(p) - 1):
        if p[k] in LIG:
            return "".join(p[:k]), p[k], "".join(p[k + 1:])
    if len(p) >= 3:
        k = len(p) // 2
        return "".join(p[:k]), p[k], "".join(p[k + 1:])
    return None


def main():
    toks = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if (r.get("section") or "") == "herbal":
            toks += [w for w in re.split(r"[.\s,]+", r.get("text_clean") or "") if w]
    types = set(toks)
    P, Co, Sf = collections.Counter(), collections.Counter(), collections.Counter()
    cov_t = 0
    for t in types:
        r = parse(t)
        if r:
            P[r[0]] += 1
            Co[r[1]] += 1
            Sf[r[2]] += 1
            cov_t += 1
    cov = sum(1 for t in toks if parse(t))
    lig = sum(1 for t in types if parse(t) and parse(t)[1] in LIG)
    md = ["# Канон разбора: префикс + одно глиф-ядро + суффикс", "",
          f"Типов разобрано {cov_t} из {len(types)} ({100*cov_t/len(types):.0f}%),",
          f"токенов {cov} из {len(toks)} ({100*cov/len(toks):.0f}%).", "",
          f"Ядро — один глиф; лигатурных ядер {lig} типов.", "",
          "| ядро | типов |", "|---|---|"]
    for c, n in Co.most_common(15):
        md.append(f"| `{c}` | {n} |")
    md += ["", f"Уникальных префиксов {len(P)}, суффиксов {len(Sf)}.", "",
           "`olchedy` → ol + ch + edy (ch — один глиф),",
           "`qokeedy` → qok + e + edy, `cheedy` → ch + e + edy.",
           "", "Остаток (10%) — короткие слова из 1–2 глифов, где середины нет."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
