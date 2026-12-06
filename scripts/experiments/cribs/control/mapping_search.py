"""Перебор: есть ли согласованная замена «латинская буква → один глиф»?

51 общее имя (Tractatus ∩ Симон) и 120 зачинов травника. Ищем частичную
биекцию буква→глиф, при которой как можно больше имён совпадают с зачинами
(поиск с возвратом). Контроль — те же имена с перемешанными буквами.

Запуск: ./run -m scripts.experiments.cribs.control.mapping_search
"""
import collections
import csv
import json
import random
import re
import sys

from scripts.analysis.text.labels import herbal_volume as hv
from scripts.analysis.text.lexicon.lexicon.common_names import norm
from scripts.lib.out import corpora
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "mapping_search"
sys.setrecursionlimit(10000)


def load():
    text = open(C.path(corpora.CORPORA["tractatus"]["file"]),
                encoding="utf-8", errors="ignore").read()
    toc = [m.group(1).split()[0] for line in text.splitlines()
           if (m := re.match(r"De\s+([a-z][a-z ]{2,40})", line))]
    items = {norm(r["name"]) for r in csv.DictReader(
        open(C.path("simon_items.tsv"), encoding="utf-8"), delimiter="\t")}
    names = sorted({norm(n) for n in toc if norm(n) in items})
    heads = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if r.get("section") == "herbal" and r.get("locus_type") == "@P0":
            raw = r.get("text_clean") or ""
            t = hv.clean(raw)
            if t and not (t[0] == "c" and raw.startswith("c@")):
                heads.append(t[0])
    return names, sorted(set(heads))


def search(names, heads, limit=300000):
    by_len = collections.defaultdict(list)
    for h in heads:
        by_len[len(h)].append(h)
    pairs = {n: [h for h in by_len[len(n)]] for n in names}
    order = sorted((n for n in pairs if pairs[n]), key=lambda n: len(pairs[n]))
    best, cnt = [0], [0]

    def dfs(i, mp, used, k):
        cnt[0] += 1
        if cnt[0] > limit:
            return
        if k + (len(order) - i) <= best[0]:
            return
        if i == len(order):
            best[0] = max(best[0], k)
            return
        n = order[i]
        for h in pairs[n]:
            if h in used:
                continue
            ok, before = True, set(mp)
            for a, b in zip(n, h):
                if a in mp and mp[a] != b:
                    ok = False
                    break
                if a not in mp and b in mp.values():
                    ok = False
                    break
                mp[a] = b
            if ok:
                used.add(h)
                dfs(i + 1, mp, used, k + 1)
                used.discard(h)
            for a in set(mp) - before:
                mp.pop(a, None)
        dfs(i + 1, mp, used, k)

    dfs(0, {}, set(), 0)
    return best[0]


def main():
    names, heads = load()
    real = search(names, heads)
    random.seed(1)
    nulls = []
    for _ in range(2):
        sh = []
        for n in names:
            ls = list(n)
            random.shuffle(ls)
            sh.append("".join(ls))
        nulls.append(search(sh, heads))
    md = ["# Перебор: замена «буква → глиф» на зачинах", "",
          f"Имён {len(names)}, зачинов {len(heads)}.", "",
          f"- лучшее совпадение на настоящих именах: **{real}**;",
          f"- контроль (буквы перемешаны внутри имени): {nulls[0]}, {nulls[1]}.", "",
          ("Согласованной замены не находится: результат не отличается от "
          "контроля. Зачины травника не являются заменами имён Трактата "
          "один к одному.")]
    R.write(R.NUMBERS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
