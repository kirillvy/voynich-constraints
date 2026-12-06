"""Разбор слов травника на части: префикс, ядро (или его отсутствие), суффикс.

Ядро — первый гласный кластер из канона; если его нет, ядро нулевое.
Маркерные ядра (`ke`,`ky`,`e`,`y`) считаются отдельно, но в таблице
показываются как нулевые/переходные.

Запуск: ./run -m scripts.analysis.text.lexicon.word_parts
"""
import collections
import json
import os
import re

from scripts import REPO
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "word_parts"
CORES = ["aii", "ai", "ii", "ee", "eo", "ea", "a", "e", "i", "o"]
NULLS = {"ke", "ky", "e", "y"}


def split(w):
    for c in CORES:
        i = w.find(c)
        if i > 0:
            return w[:i], c, w[i + len(c):]
    return w, "", ""


def main():
    rows = [json.loads(l) for l in open(C.path(C.EVA_LINES))]
    words = []
    for r in rows:
        if r.get("section") != "herbal" or r.get("line_type") != "paragraph":
            continue
        for w in re.split(r"[^a-z]+", (r.get("text_clean") or "").lower()):
            if w:
                words.append(w)
    pre, suf, core, null = (collections.Counter() for _ in range(4))
    for w in words:
        p, c, s = split(w)
        pre[p] += 1
        suf[s] += 1
        if c:
            core[c] += 1
        else:
            null[w[:2] if w[:2] in NULLS else "—"] += 1
    lines = ["# Части слов травника", "",
             f"Слов {len(words)}, типов {len(set(words))}.", "",
             ("Ядро — первый гласный кластер (`aii/ai/ii/ee/eo/ea/a/e/i/o`); "
             "если его нет, ядро нулевое."), "",
             "## Префиксы (топ-20)", "", "| префикс | вхождений |", "|---|---|"]
    lines += [f"| `{k}` | {n} |" for k, n in pre.most_common(20)]
    lines += ["", "## Ядра", "", "| ядро | вхождений |", "|---|---|"]
    lines += [f"| `{k}` | {n} |" for k, n in core.most_common()]
    lines += ["", "## Нулевые ядра (маркер в начале)", "", "| маркер | вхождений |", "|---|---|"]
    lines += [f"| `{k}` | {n} |" for k, n in null.most_common(10)]
    lines += ["", "## Суффиксы (топ-20)", "", "| суффикс | вхождений |", "|---|---|"]
    lines += [f"| `{k if k else '—'}` | {n} |" for k, n in suf.most_common(20)]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(lines))
    with open(os.path.join(REPO, "data", "words", "word_parts.tsv"), "w") as f:
        f.write("part\tform\tcount\n")
        for part, cnt in (("prefix", pre), ("core", core), ("suffix", suf), ("null", null)):
            f.writelines(f"{part}\t{form or '—'}\t{n}\n" for form, n in cnt.most_common())
    print("\n".join(lines))


if __name__ == "__main__":
    main()
