#!/usr/bin/env python3
import corpus
"""Банки против объектов: отличаются ли подписи статистически.

Если текст — каталог названий, классы «сосуд» и «растение» должны вести себя
как обычные слова. Если это шифр связного текста, содержимое сосудов (сироп,
мазь) может давать свой морфологический класс.
"""
import random, statistics, collections
from repo import find_file as _repo  # пути к файлам scripts/
import record as rec  # типизированная запись

def load():
    rows = [l.rstrip("\n").split("\t") for l in open(corpus.path(corpus.LABELS), encoding="utf-8")][1:]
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
    allr = jar + obj; rnd = random.Random(1); obs = abs(mj - mo); cnt = 0; N = 20000
    for _ in range(N):
        rnd.shuffle(allr)
        a = statistics.mean(len(x.replace("/", "")) for x in allr[:len(jar)])
        b = statistics.mean(len(x.replace("/", "")) for x in allr[len(jar):])
        if abs(a - b) >= obs:
            cnt += 1
    p_value = cnt / N
    overlap = len(set(jar) & set(obj))

    r = rec.make(
        "labels_classes",
        columns=[("class", "класс", "%s"), ("n", "штук", "%d"),
                 ("length", "длина", "%.2f"), ("top_onset", "топ-начало", "%.2f"),
                 ("diversity", "разнообразие", "%.2f")],
        rows=[dict(**{"class": "банки"}, n=len(jar), length=mj, top_onset=sj, diversity=dj),
              dict(**{"class": "объекты"}, n=len(obj), length=mo, top_onset=so, diversity=do)],
        params={"подписей": len(jar) + len(obj)},
        notes=["перестановочный тест по длине: p = %.3f (разница %.2f)" % (p_value, obs),
               "пересечение словаря банок и объектов: %d из %d" % (overlap, len(set(jar)))],
        source="scripts/analysis/annotations/class_test.py")
    rec.save(r)
    rec.write_md(r)
    print(rec.render(r, md=False))


if __name__ == "__main__":
    main()
