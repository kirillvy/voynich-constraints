"""Подпись = база + мусор по краям; слово абзаца = база + нулевое ядро внутри.

Для каждой подписи срезаются до двух знаков с краёв; у слова абзаца убираются
ch/ke/ky. Если базы (длина ≥3) совпали — пара найдена.

Запуск: ./run -m scripts.analysis.text.labels.label_skeleton
"""
import collections
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "label_skeleton"


def skel(w):
    for g in ("ch", "ke", "ky"):
        w = w.replace(g, "")
    return w


def variants(w):
    out = {w}
    if len(w) > 2:
        out |= {w[1:], w[:-1], w[1:-1]}
    if len(w) > 3:
        out |= {w[2:], w[:-2]}
    return out


def main():
    rows = [json.loads(l) for l in open(C.path(C.EVA_LINES))]
    par, lab = collections.defaultdict(list), collections.defaultdict(list)
    for r in rows:
        ws = [w for w in re.split(r"[^a-z]+", (r.get("text_clean") or "").lower()) if w]
        if r.get("line_type") == "paragraph":
            par[r.get("page_id")] += ws
        if r.get("section") == "pharmaceutical" and r.get("line_type") == "label":
            lab[r.get("page_id")] += ws
    md = ["# Подпись → база → слово абзаца (f88r)", "",
          ("Правило: у подписи срезаем до двух знаков с краёв, у слова абзаца "
          "убираем `ch/ke/ky`; база длиной ≥3 должна совпасть точно."), "",
          "| подпись | база | слово абзаца |", "|---|---|---|"]
    found = 0
    P = collections.defaultdict(set)
    for w in par["f88r"]:
        P[skel(w)].add(w)
    for w in lab["f88r"]:
        vs = {x for v in variants(w) for x in variants(v)}
        for base in sorted(vs, key=len, reverse=True):
            if len(base) >= 3 and base in P:
                found += 1
                md.append(f"| `{w}` | `{base}` | " +
                          ", ".join(f"`{x}`" for x in sorted(P[base])[:2]) + " |")
                break
    md += ["", f"Совпало {found} из {len(lab['f88r'])}.", "",
           ("Пример правила: `sorory` → `oror` (срезаны `s` и `y`), `orchor` → `oror` "
           "(убрано `ch`). Но правило даёт и слабые пары (`orald` → `ral`), поэтому "
           "оно годится как генератор гипотез, а не как доказательство.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
