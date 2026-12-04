"""Правило «подпись = база + мусор по краям, слово = база + нулевое ядро»
на всех страницах с банками.

Считаем: сколько подписей находят базу в абзацах своей страницы, какие
краевые знаки срезаются и какие фрагменты (ch/ke/ky) вставлены в слово.

Запуск: ./run -m scripts.analysis.text.jar_base_all
"""
import collections
import json
import re

from scripts.lib.out import corpus as C, results as R

NAME = "jar_base_all"
FRAGS = ("ch", "ke", "ky")


def skel(w):
    out = w
    for g in FRAGS:
        out = out.replace(g, "")
    return out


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
    hits = 0
    tot = 0
    edge = collections.Counter()
    frag = collections.Counter()
    combos = collections.Counter()
    for pg, words in lab.items():
        P = collections.defaultdict(list)
        for w in par.get(pg, []):
            P[skel(w)].append(w)
        for w in words:
            tot += 1
            for base in sorted({x for v in variants(w) for x in variants(v)},
                               key=len, reverse=True):
                if len(base) < 3 or base not in P:
                    continue
                hits += 1
                pre = len(w) - len(w.lstrip(w[:1]))
                lead = w[:w.find(base)] if base in w else ""
                trail = w[w.find(base) + len(base):] if base in w else ""
                edge[(len(lead), len(trail))] += 1
                word = min(P[base], key=lambda x: len(x))
                if base in word:
                    i = word.find(base)
                    add = word[:i] + word[i + len(base):]
                    pos = ("после базы" if i + len(base) == len(word) and i > 0
                           else ("перед базой" if i > 0 else "после базы"))
                    frag[f"{add or '—'} ({pos})"] += 1
                else:
                    frag["?"] += 1
                break
    md = ["# База подписей на всех страницах с банками", "",
          f"Подписей {tot}; нашли базу в абзацах своей страницы {hits} "
          f"({100*hits/max(1,tot):.0f}%).", "",
          "## Сколько знаков срезано с подписи (слева, справа)", "",
          "| (слева, справа) | случаев |", "|---|---|"]
    for k, n in edge.most_common(10):
        md.append(f"| {k} | {n} |")
    md += ["", "## Что вставлено в слово абзаца", "",
           "| фрагмент | случаев |", "|---|---|"]
    for k, n in frag.most_common(10):
        md.append(f"| `{k}` | {n} |")
    md += ["", "Внимание: правило допускает срез до 2 знаков с каждой стороны "
           "и удаление ch/ke/ky в слове, поэтому пара «подпись — слово» может "
           "находиться и без реальной связи. Это генератор гипотез, не доказательство."]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
