"""Слово = префикс + (ядро) + суффикс: что даёт чистая комбинаторика.

Берём частые префиксы (21) и суффиксы (23) травника, ядро — из топ-60 ядер,
и склеиваем. Цель — проверить, даёт ли такая сборка словарь рукописи.

Запуск: ./run -m scripts.experiments.cribs.codes.tables.pcs_code
"""
import collections
import json
import random
import re

from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.lib.text import inventory as I

NAME = "pcs_code"
random.seed(7)
LIG = sorted(I.EVA_ALPHABET, key=len, reverse=True)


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
    toks = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if (r.get("section") or "") == "herbal":
            toks += [w for w in re.split(r"[.\s,]+", r.get("text_clean") or "") if w]
    P, S, CORE = collections.Counter(), collections.Counter(), collections.Counter()
    empty = 0
    for t in toks:
        p = parts(t)
        if len(p) >= 2:
            P[p[0]] += 1
            S[p[-1]] += 1
            core = "".join(p[1:-1])
            if core:
                CORE[core] += 1
            else:
                empty += 1
    Pw = [x for x, _ in P.most_common(21)]
    Sw = [x for x, _ in S.most_common(23)]
    tops = [c for c, _ in CORE.most_common(60)]
    md = ["# Слово = префикс + ядро + суффикс", "",
          f"Токенов {len(toks)}, пустых ядер {empty} ({100*empty/len(toks):.1f}%).", "",
          f"Начал {len(P)}, концов {len(S)}, ядер {len(CORE)}.", "",
          "| модель | типы | гапакс | длина | h2 | продолж. | топ-10 | внутри |",
          "|---|---|---|---|---|---|---|---|"]
    for p0 in (0.1, 0.2, 0.4):
        out = []
        for _ in range(len(toks)):
            w = random.choice(Pw)
            if random.random() > p0:
                k = 1 if random.random() < 0.6 else 2
                w += "".join(random.choice(tops) for _ in range(k))
            w += random.choice(Sw)
            out.append(w)
        m = M.metrics(out)
        md.append(f"| p0={p0} | {m['types']} | {m['hapax']:.1f} | {m['length']:.2f} | {m['h2']:.2f} | "
                  f"{m['succ']:.2f} | {m['top10']:.1f} | {m['within']:.2f} |")
    md += ["| травник | 3 324 | 68,7 | 4,77 | 2,40 | 7,98 | 35,66 | 1,60 |", "",
           "Комбинаторика даёт 9–10 тыс. типов: 483 пары префикс-суффикс × 60 ядер",
           "перекрывают рукопись. Значит префикс и суффикс не свободны — они",
           "связаны с ядром/позицией, то есть снова таблица переходов."]
    # с переходом на границе: P|S_prev, C|P, S|C
    words = []
    for t_ in toks:
        p_ = parts(t_)
        if len(p_) >= 2:
            words.append((p_[0], "".join(p_[1:-1]), p_[-1]))
    tps, tcp, tsc = (collections.defaultdict(collections.Counter) for _ in range(3))
    prev = ""
    for P_, C_, S_ in words:
        tps[prev][P_] += 1
        tcp[P_][C_] += 1
        tsc[C_][S_] += 1
        prev = S_

    def pick(c):
        tot = sum(c.values())
        r = random.random() * tot
        for kk, vv in c.items():
            r -= vv
            if r <= 0:
                return kk
        return next(iter(c))

    out, prev = [], ""
    for _ in range(len(words)):
        P_ = pick(tps[prev]) if tps[prev] else pick(tps[""])
        C_ = pick(tcp[P_]) if tcp[P_] else ""
        S_ = pick(tsc[C_]) if tsc[C_] else pick(tsc[""])
        out.append(P_ + C_ + S_)
        prev = S_
    m = M.metrics(out)
    md += ["", "## С переходом на границе (P|S_prev, C|P, S|C)", "",
           (f"Типы {m['types']}, гапакс {m['hapax']:.1f}, длина {m['length']:.2f}, h2 {m['h2']:.2f}, "
           f"продолж. {m['succ']:.2f}, топ-10 {m['top10']:.1f}, внутри {m['within']:.2f}."), "",
           "Структура сходится (h2, продолжения, топ-10, внутри), но словарь",
           f"схлопывается до {m['types']} и гапакс {m['hapax']:.1f}%: копирование таблиц без счётчика",
           "слишком детерминировано. Энтропию даёт счётчик/семя."]
    # куб 21 x 23 x 8 (класс = длина ядра 1..8)
    Pc, Sc = collections.Counter(), collections.Counter()
    cells = collections.Counter()
    cores_per = collections.defaultdict(set)
    for t_ in toks:
        p_ = parts(t_)
        if len(p_) < 2:
            continue
        Pc[p_[0]] += 1
        Sc[p_[-1]] += 1
        core = "".join(p_[1:-1])
        cells[(p_[0], p_[-1], min(len(core), 8))] += 1
        cores_per[(p_[0], p_[-1], min(len(core), 8))].add(core)
    Pw2 = [x for x, _ in Pc.most_common(21)]
    Sw2 = [x for x, _ in Sc.most_common(23)]
    occ = {k: v for k, v in cells.items() if k[0] in Pw2 and k[1] in Sw2}
    md += ["", "## Куб 21 x 23 x 8", "",
           f"Клеток 3 864, занято в травнике **{len(occ)}** ({100*len(occ)/3864:.0f}%).",
           f"На клетку в среднем {sum(occ.values())/len(occ):.1f} токена,",
           f"ядер на клетку: медиана {int(sorted(len(v) for v in cores_per.values())[len(cores_per)//2])}.",
           "", "Совпадение 21x23x8 = 3 864 с числом типов оказалось случайным:",
           "клетки заполнены на пятую часть, а разные ядра в одной клетке — до 88."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
