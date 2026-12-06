from scripts.lib.out import corpus

"""Одна выгрузка: четыре уцелевших утверждения о рукописи против контролей.
A adjMI  B внутрисловная/стыковая MI  C новизна словаря  D числовой слой
Запуск из корня репозитория: ./run -m scripts.analysis.numbers.claims
"""
import collections
import itertools
import math
import re

from scripts.lib.out import report as rep  # вывод
from scripts.lib.text.regexes import (  # именованные регулярки
    BRACKETS,
    LETTER_RUN,
    NOT_LETTER_DOT,
    TAGS,
)


def clean_v(t):
    t = TAGS.sub("", t)
    t = BRACKETS.sub("", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [x.lower() for x in NOT_LETTER_DOT.sub(".", t).split(".") if x]

def load_ms():
    # один загрузчик для всего проекта: те же 34 960 токенов, что в baseline.py
    return [l for l in corpus.manuscript(lines=True) if l]

def load_plain(path):
    raw = open(path, encoding="utf-8").read()
    return [w.lower() for w in LETTER_RUN.findall(raw)]

def lineify(words, lo=6, hi=12):
    out, i, n = [], 0, len(words)
    while i < n:
        k = lo + (i % (hi - lo + 1))
        out.append(words[i:i + k])
        i += k
    return out

def mi(xs, ys):
    n = len(xs)
    if n < 50:
        return 0.0
    c = collections.Counter(zip(xs, ys))
    cx = collections.Counter(xs)
    cy = collections.Counter(ys)
    m = 0.0
    for (a, b), v in c.items():
        p = v / n
        m += p * math.log2(p / ((cx[a] / n) * (cy[b] / n)))
    return m

def compute(name, lines):
    gx, gy = [], []
    for l in lines:
        for w in l:
            for a, b in itertools.pairwise(w):
                gx.append(a)
                gy.append(b)
    wmi = mi(gx, gy)
    bx, by = [], []
    for l in lines:
        for i in range(len(l) - 1):
            a, b = l[i], l[i + 1]
            if a and b:
                bx.append(a[-1])
                by.append(b[0])
    bmi = mi(bx, by)
    words = [w for l in lines for w in l]
    seen = set()
    nov = []
    for i in range(0, len(words), 170):
        ch = words[i:i + 170]
        if len(ch) < 102:
            break
        new = sum(1 for w in ch if w not in seen)
        seen.update(ch)
        nov.append(100 * new / len(ch))
    # числовой слой: только многосимвольные последовательности римских цифр
    roman = sum(1 for w in words if re.fullmatch(r"[ivxlcdm]{2,}", w))
    return {"name": name, "tok": len(words), "types": len(set(words)), "wmi": wmi, "bmi": bmi,
                "nov_avg": (sum(nov) / len(nov) if nov else 0),
                "nov_end": (sum(nov[-10:]) / min(10, len(nov)) if nov else 0),
                "roman": 1000 * roman / len(words)}

def predictive(lines, lam=0.6, K=1.0):
    tr = [l for i, l in enumerate(lines) if i % 5]
    te = [l for i, l in enumerate(lines) if i % 5 == 0]
    uni = collections.Counter(w for l in tr for w in l)
    bi = collections.Counter((l[i], l[i + 1]) for l in tr for i in range(len(l) - 1))
    V = len(uni)
    N = sum(uni.values())

    def pu(w):
        return (uni[w] + 0.5) / (N + 0.5 * V)

    def p(a, w):
        pb = (bi[(a, w)] + K * pu(w)) / (uni[a] + K)
        return lam * pb + (1 - lam) * pu(w)

    b = sum(-math.log2(p(l[i - 1], l[i])) for l in te for i in range(1, len(l)))
    bn = sum(len(l) - 1 for l in te)
    u = sum(-math.log2(pu(w)) for l in te for w in l)
    un = sum(len(l) for l in te)
    return b / bn, u / un, ((u / un) - (b / bn)) / (u / un)

def main():
    ms = load_ms()
    corpora = [("рукопись", ms)]
    for f, name in ((corpus.path(corpus.PLINY), "Плиний"), (corpus.path(corpus.CUCINA), "Cucina"),
                    (corpus.path(corpus.MARTINO_EPUB), "Martino"), (corpus.path(corpus.LATIN), "Цезарь")):
        try:
            corpora.append((name, lineify(load_plain(f))))
        except FileNotFoundError:
            pass

    rep.note("| корпус | токенов | типов | внутри, бит | стык, бит | новизна ср | новизна конец | рим.‰ |")
    rep.note("|---|---|---|---|---|---|---|---|")
    for name, lines in corpora:
        r = compute(name, lines)
        print("| %s | %d | %d | %.3f | %.3f | %.1f%% | %.1f%% | %.1f |" % (
            r["name"], r["tok"], r["types"], r["wmi"], r["bmi"],
            r["nov_avg"], r["nov_end"], r["roman"]))

    print()
    rep.note("| корпус | биграмма, бит/слово | униграмма | выигрыш, бит | выигрыш, % |")
    rep.note("|---|---|---|---|---|")
    for name, lines in corpora:
        b, u, g = predictive(lines)
        print(f"| {name} | {b:.3f} | {u:.3f} | {u - b:+.3f} | {100 * g:+.1f}% |")


if __name__ == "__main__":
    main()
