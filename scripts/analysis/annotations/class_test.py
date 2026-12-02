#!/usr/bin/env python3
# --- path bootstrap ---
import os as _os, sys as _sys
_SCRIPTS = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
_sys.path.insert(0, _os.path.join(_SCRIPTS, "lib"))
import corpus
"""Банки против объектов: отличаются ли подписи статистически.

Если текст — каталог названий, классы «сосуд» и «растение» должны вести себя
как обычные слова. Если это шифр связного текста, содержимое сосудов (сироп,
мазь) может давать свой морфологический класс.
"""
import random, statistics, collections

def load():
    rows = [l.rstrip("\n").split("\t") for l in open(corpus.path("labels.tsv"), encoding="utf-8")][1:]
    jar = [r[4] for r in rows if r[5] == "jar"]
    obj = [r[4] for r in rows if r[5] == "object"]
    return jar, obj

def main():
    jar, obj = load()
    def stats(xs):
        L = [len(x.replace("/", "")) for x in xs]
        ini = collections.Counter(x[0] for x in xs)
        return statistics.mean(L), ini.most_common(1)[0][1] / len(xs), len(set(xs)) / len(xs)
    mj, sj, dj = stats(jar); mo, so, do = stats(obj)
    print("банки:   длина %.2f, доля топ-начала %.2f, разнообразие %.2f (%d штук)" % (mj, sj, dj, len(jar)))
    print("объекты: длина %.2f, доля топ-начала %.2f, разнообразие %.2f (%d штук)" % (mo, so, do, len(obj)))
    allr = jar + obj; rnd = random.Random(1); obs = abs(mj - mo); cnt = 0; N = 20000
    for _ in range(N):
        rnd.shuffle(allr)
        a = statistics.mean(len(x.replace("/", "")) for x in allr[:len(jar)])
        b = statistics.mean(len(x.replace("/", "")) for x in allr[len(jar):])
        if abs(a - b) >= obs:
            cnt += 1
    print("перестановочный тест по длине: p = %.3f (разница %.2f)" % (cnt / N, obs))
    print("пересечение словаря банок и объектов: %d из %d" % (len(set(jar) & set(obj)), len(set(jar))))

if __name__ == "__main__":
    main()
