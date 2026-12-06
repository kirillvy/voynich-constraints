"""Слово = префикс + [гласное ядро] + суффикс.

Ядро — ровно одна гласная (a/e/i/o), может отсутствовать (chdy = ch+dy).
Считаем покрытие и инвентарь частей по травнику.

Запуск: ./run -m scripts.experiments.cribs.codes.schemes.vowel_core
"""
import collections
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "vowel_core"
VOW = set("aeio")


def main():
    toks = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if (r.get("section") or "") == "herbal":
            toks += [w for w in re.split(r"[.\s,]+", r.get("text_clean") or "") if w]
    types = set(toks)
    pre, suf, core = collections.Counter(), collections.Counter(), collections.Counter()
    cov = cov_t = 0
    for t in toks:
        hit = False
        for k in range(1, len(t) - 1):
            if t[k] in VOW:
                pre[t[:k]] += 1
                core[t[k]] += 1
                suf[t[k + 1:]] += 1
                hit = True
                break
        if hit:
            cov += 1
    cov_t = sum(1 for t in types if any(ch in VOW for ch in t[1:-1]))
    md = ["# Канон: префикс + [гласное ядро] + суффикс", "",
          f"Покрытие: токенов {cov} из {len(toks)} ({100*cov/len(toks):.0f}%),",
          f"типов с ядром — {cov_t} из {len(types)}.", "",
          "| ядро | токенов |", "|---|---|"]
    for c, n in core.most_common():
        md.append(f"| `{c}` | {n} |")
    md += ["", f"Уникальных префиксов {len(pre)}, суффиксов {len(suf)}.", "",
           "Топ префиксов: " + ", ".join(f"`{a}` {n}" for a, n in pre.most_common(10)) + ".",
           "", "Топ суффиксов: " + ", ".join(f"`-{a}` {n}" for a, n in suf.most_common(10)) + ".",
           "", "`chedy` → ch + e + dy; `chdy` → ch + dy (без ядра);",
           "`daiin` → d + a + iin; `chol` → ch + o + l.", "",
           "«Основа» из прошлого разбора распадается: `che` — это префикс `ch` + ядро `e`."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
