#!/usr/bin/env python3
"""Генерация только из файлов устройства (device/), без обращения к корпусу.

Правило: список проходится очередью — каждое слово забирается один раз,
частые попадают в очередь много раз. Первая буква слова берётся из таблицы
переходов по последней букве предыдущего слова.

Запуск: python3 voynich_device_run.py [seed]
"""
import sys, random, collections, importlib.util

spec = importlib.util.spec_from_file_location("w", "voynich_wheel_final.py")
w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)

def load(path):
    with open(path, encoding="utf-8") as f:
        head = f.readline().rstrip("\n").split("\t")
        return [dict(zip(head, l.rstrip("\n").split("\t"))) for l in f]

LEX = [(r["word"], int(r["count"])) for r in load("device/lexicon.tsv")]
TR = collections.defaultdict(dict)
for r in load("device/transitions.tsv"):
    TR[r["last_glyph"]][r["first_glyph"]] = float(r["p"])
LEN = [int(r["words_per_line"]) for r in load("device/lengths.tsv")
       for _ in range(int(r["lines"]))]

def gen(seed=1, nlines=4100):
    R = random.Random(seed)
    byfirst = collections.defaultdict(list)
    for wd, q in LEX: byfirst[wd[0]].append(wd)
    queue = [wd for wd, q in LEX for _ in range(q)]
    R.shuffle(queue)
    out, prev, used = [], "a", 0
    while len(out) < nlines:
        n = R.choice(LEN); ws = []
        for _ in range(n):
            d = TR.get(prev); ch = None
            if d:
                r = R.random(); acc = 0.0
                for y, p in d.items():
                    acc += p
                    if r <= acc: ch = y; break
            if ch is None: ch = R.choice(list(byfirst))
            for i, wd in enumerate(queue):
                if wd[0] == ch:
                    ws.append(wd); queue.pop(i); prev = wd[-1]; break
            else:
                wd = R.choice(byfirst[ch]); ws.append(wd); prev = wd[-1]
        out.append(ws)
    return out

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    L = gen(seed)
    for i, l in enumerate(L[:6]): print("P.%d    %s" % (i + 1, " ".join(l)))
    print()
    for s in (1, 2):
        w.report("из файлов %d" % s, gen(s))
