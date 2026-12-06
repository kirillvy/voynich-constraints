"""Подписи банок и ближайшие слова абзацев (f88r) + статистика замен по корпусу.

Запуск: ./run -m scripts.analysis.text.labels.label_matches
"""
import collections
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "label_matches"


def lev(a, b):
    if abs(len(a) - len(b)) > 2:
        return 9
    dp = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        nd = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            nd[j] = min(dp[j] + 1, nd[j - 1] + 1, dp[j - 1] + (ca != cb))
        dp = nd
    return dp[-1]


def main():
    rows = [json.loads(l) for l in open(C.path(C.EVA_LINES))]
    par, lab, allw = collections.defaultdict(list), collections.defaultdict(list), []
    for r in rows:
        ws = [w for w in re.split(r"[^a-z]+", (r.get("text_clean") or "").lower()) if w]
        allw += ws
        if r.get("line_type") == "paragraph":
            par[r.get("page_id")] += ws
        if r.get("section") == "pharmaceutical" and r.get("line_type") == "label":
            lab[r.get("page_id")] += ws
    types = set(allw)
    sub = collections.Counter()
    for w in types:
        for i in range(len(w)):
            for ch in "abcdefghiklmnopqrstuvxy":
                if ch != w[i]:
                    v = w[:i] + ch + w[i + 1:]
                    if v in types and v > w:
                        sub[(w[i], ch)] += 1
    md = ["# Подписи банок и слова абзацев: f88r", "",
          "| подпись | ближайшие слова абзацев |", "|---|---|"]
    P = sorted(set(par["f88r"]))
    for w in lab["f88r"]:
        best = sorted((lev(w, p), p) for p in P)[:2]
        md.append(f"| `{w}` | " + ", ".join(f"`{p}` ({d})" for d, p in best) + " |")
    md += ["", "## Замены одного знака по всему корпусу", "",
           "Пары типов, различающиеся ровно одним знаком:", "",
           "| замена | пар |", "|---|---|"]
    for (a, b), n in sub.most_common(10):
        md.append(f"| {a}→{b} | {n} |")
    md += ["", (f"Всего пар: {sum(sub.values())}; типов с начальным `q`: "
           f"{sum(1 for w in types if w.startswith('q'))} из {len(types)}."), "",
           ("Вывод: подписи часто отличаются от слов абзаца одним знаком "
           "(`oldar` → `oldal`, `oram` → `otam`, `otor` → `oteor`), а по корпусу "
           "среди замен лидируют a↔o, k↔t, c↔s, l↔r, e↔o, o↔y — то есть "
           "однознаковой вариативности много, и она не обязательно «нулевая».")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
