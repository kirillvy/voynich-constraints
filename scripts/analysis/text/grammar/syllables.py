"""Слоги и ядра травника: части Тимма и гласные кластеры с их позицией."""
import collections
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.mechanisms.generators.timm.constants import LIGATURES

NAME = "syllables"
CORES = ["aii", "ai", "ii", "ee", "eo", "ea", "a", "e", "i", "o"]
LIG = sorted(LIGATURES, key=len, reverse=True)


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
    rows = [json.loads(l) for l in open(C.path(C.EVA_LINES))]
    words = []
    for r in rows:
        if r.get("section") == "herbal" and r.get("line_type") == "paragraph":
            words += [w for w in re.split(r"[^a-z]+", (r.get("text_clean") or "").lower()) if w]
    units = collections.Counter(p for w in words for p in parts(w))
    core = collections.defaultdict(collections.Counter)
    for w in words:
        i = 0
        while i < len(w):
            for c in CORES:
                if w.startswith(c, i):
                    where = "начало" if i == 0 else ("конец" if i + len(c) == len(w) else "середина")
                    core[c][where] += 1
                    i += len(c)
                    break
            else:
                i += 1
    md = ["# Слоги и ядра травника", "",
          f"Слов {len(words)}; частей Тимма (слоговых единиц) {len(units)}.", "",
          "## Части Тимма (топ-25)", "", "| единица | вхождений |", "|---|---|"]
    md += [f"| `{k}` | {n} |" for k, n in units.most_common(25)]
    md += ["", "## Ядра по позиции в слове", "",
           "| ядро | начало | середина | конец |", "|---|---|---|---|"]
    for c in CORES:
        d = core[c]
        md.append(f"| `{c}` | {d['начало']} | {d['середина']} | {d['конец']} |")
    md += ["", ("Ядро — это гласный кластер; в слове их может быть несколько, "
           "поэтому прежняя таблица «первое ядро» была неверной.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
