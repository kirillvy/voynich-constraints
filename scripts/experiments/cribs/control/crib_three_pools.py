"""Три пары пулов по 20 слов: можно ли найти согласованную замену.

1) травник (рукопись) — Tractatus;
2) звёзды/астрономия (рукопись) — Альмагест;
3) общие для всех разделов (рукопись) — общие для трёх жанров латыни.
Паросочетание 20×20 с проверкой «буква → знак — функция, длины равны».

Запуск: ./run -m scripts.experiments.cribs.control.crib_three_pools
"""
import collections
import json
import sys

from scripts.lib.out import corpora
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

sys.setrecursionlimit(10000)
NAME = "crib_three_pools"
N = 20
CAP_NODES = 400_000


def eva(sections):
    per = collections.Counter()
    for line in open(C.path(C.EVA_LINES)):
        r = json.loads(line)
        if sections and r.get("section") not in sections:
            continue
        for w in [x for x in (r.get("text_clean") or "").replace("-", "").split(".") if x]:
            per[w] += 1
    return [w for w, _ in per.most_common(N)]


def lat(keys, skip=30):
    per = collections.Counter()
    for k in keys:
        per.update(corpora.sample(k, 30000, seed=1))
    # первые skip — служебные слова; берём следующие N содержательных
    return [w for w, _ in per.most_common(skip + N)][skip:skip + N]


def matching(man, cand, cap=CAP_NODES):
    nodes = [0]
    sols = []

    def rec(i, used, m, inv, pairs):
        nodes[0] += 1
        if nodes[0] > cap or len(sols) >= 3:
            return
        if i == len(man):
            sols.append(list(pairs))
            return
        w = man[i]
        for j, a in enumerate(cand):
            if j in used or len(a) != len(w):
                continue
            m2, i2 = {}, {}
            ok = True
            for x, y in zip(a, w):
                if (x in m and m[x] != y) or (y in inv and inv[y] != x) or (m2.get(x, y) != y or i2.get(y, x) != x):
                    ok = False
                    break
                m2[x] = y
                i2[y] = x
            if not ok:
                continue
            m.update(m2)
            inv.update(i2)
            pairs.append((a, w))
            rec(i + 1, used | {j}, m, inv, pairs)
            pairs.pop()
            for x in m2:
                m.pop(x, None)
            for y in i2:
                inv.pop(y, None)

    rec(0, set(), {}, {}, [])
    return len(sols), nodes[0]


def main():
    # общие для всех разделов слова рукописи
    per = collections.Counter()
    wh = collections.defaultdict(set)
    for line in open(C.path(C.EVA_LINES)):
        r = json.loads(line)
        sec = r.get("section") or "?"
        for w in [x for x in (r.get("text_clean") or "").replace("-", "").split(".") if x]:
            per[w] += 1
            wh[w].add(sec)
    shared_man = [w for w, _ in per.most_common() if len(wh[w]) == 8][:N]

    # общие для трёх жанров латыни (минимум по 100 вхождений)
    allc = collections.Counter()
    for k in ("tractatus", "medlat", "manilius", "almagesti", "emlap", "summa"):
        allc.update(corpora.sample(k, 30000, seed=1))
    g = collections.defaultdict(set)
    for k, grp in (("tractatus", 0), ("medlat", 0), ("manilius", 1),
                   ("almagesti", 1), ("emlap", 2), ("summa", 2)):
        g.update({w: g.get(w, set()) | {grp} for w in corpora.sample(k, 30000, seed=1)})
    shared_lat = [w for w, _ in allc.most_common() if len(g.get(w, ())) == 3][:N]

    pairs = [
        ("травник — Tractatus", eva({"herbal"}), lat(("tractatus",))),
        ("звёзды+астрономия — Альмагест",
         eva({"stars", "astronomical"}), lat(("almagesti",))),
        ("общие всех разделов — общие трёх жанров", shared_man, shared_lat),
    ]
    md = ["# Три пары пулов по 20 слов", "",
          "Проверка согласованной замены: паросочетание 20×20, буква → знак —",
          "функция, длины слов равны. До трёх решений, до 400 000 узлов.", ""]
    for title, man, cand in pairs:
        n, nodes = matching(man, cand)
        md += [f"## {title}", "",
               "Рукопись: " + ", ".join(f"`{w}`" for w in man), "",
               "Латынь: " + ", ".join(f"`{w}`" for w in cand), "",
               f"Решений: **{n}**, узлов: {nodes}.", ""]
    md += ["## Вывод", "",
           "Если верных пар нет, поиск даёт 0 при тысячах узлов; если есть —",
           "согласованная карта находится. Это дешёвая проверка гипотезы",
           "«топ-слова соответствуют дословно», без перебора 1200 вариантов."]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
