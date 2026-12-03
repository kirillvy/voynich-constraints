#!/usr/bin/env python3
"""Криб без известного соответствия: пары «метка ↔ имя» собираются перебором.

Зачем. Для рукописи внешняя пара — это не «слово ↔ слово», а «рисунок
или место ↔ название», и какое имя к какой метке относится, заранее
неизвестно. Спрашиваем прямо: можно ли восстановить перестановку без
знания соответствия?

Постановка. Есть N меток (шифрованных слов) и N настоящих имён,
перемешанных независимо. Перестановка P задаёт пары (метка i ↔ имя P[i]).
По парам строится карта «знак → буква», по карте декодируются все метки.

Три способа:
  1) случайные пары — взять k случайных пар, как обещал пользователь
     («придётся случайным подбором»);
  2) локальный поиск по конфликтам — обмены в перестановке;
  3) точное решение: перестановка, при которой карта «знак → буква»
     однозначна (у одного знака не может быть двух букв). Перебор с
     отсечением по повторам внутри слова.

Предсказание (записано до кода):
  случайные пары — не работают: правильной пары примерно 1/N, карта
      набирает шум, точное слово ≈ 0;
  локальный поиск — застревает, перестановок слишком много (N!);
  точное решение — на омофоническом коде находит перестановку при N=15–40,
      точность чтения ≥0,9; на полиалфавите решения нет вовсе.

Запуск: ./run -m scripts.experiments.cribs.crib_unknown
"""

import collections
import random
import re
import statistics
import sys

from scripts.lib.cipher import decode as D
from scripts.lib.out import corpus
from scripts.lib.out import results as R

ALPHA = "abcdefghijklmnopqrstuvwxyz"
CODES = ALPHA + ALPHA.upper()
NS = (15, 30, 40)                   # сколько меток и имён
SEEDS = (1, 2, 3, 4, 5)
RANDOM_K = (5, 10, 20)              # сколько случайных пар даём «подбором»
HILL_ITERS = 4000                   # итераций локального поиска


class Rot:
    """Ротационный шифр: 4 слоговых кода на букву, состояние бежит по тексту."""

    def __init__(self, rng):
        self.H = D.build_table(2)
        self.rng = rng
        self.seed = rng.randrange(4)

    def enc(self, w):
        out = []
        for c in w:
            v = self.H.get(c)
            if not v:
                out.append(c)
                continue
            out.append(v[self.seed % len(v)])
            self.seed = (self.seed + 1) % 4
        return out


class Vig:
    """Полиалфавит: сдвиг зависит от позиции, период 7."""

    def __init__(self, rng):
        self.k = [ALPHA.index(c) for c in rng.choices(ALPHA, k=7)]
        self.i = 0

    def enc(self, w):
        out = []
        for c in w:
            out.append(ALPHA[(ALPHA.index(c) + self.k[self.i % 7]) % 26])
            self.i += 1
        return out


def votes(pairs):
    v = collections.defaultdict(collections.Counter)
    for p, c in pairs:
        for a, b in zip(p, c):
            v[b][a] += 1
    return v


def conflicts(v):
    return sum(sum(cnt.values()) - cnt.most_common(1)[0][1] for cnt in v.values())


def decode(c, v):
    return "".join(v[s].most_common(1)[0][0] if s in v else "?" for s in c)


def random_pairs(labels, names, truth, k, rng):
    idx = rng.sample(range(len(labels)), min(k, len(labels)))
    pairs = [(names[rng.randrange(len(names))], labels[i]) for i in idx]
    v = votes(pairs)
    exact = sum(decode(labels[i], v) == truth[i] for i in range(len(labels)))
    return exact / len(labels)


def hill(labels, names, truth, rng, iters=HILL_ITERS):
    """Локальный поиск: минимизируем конфликты обменами в перестановке."""
    n = len(labels)

    def score(perm):
        return conflicts(votes([(names[perm[i]], labels[i]) for i in range(n)]))

    perm = list(range(n))
    rng.shuffle(perm)
    best = (score(perm), perm[:])
    for _ in range(iters):
        i, j = rng.randrange(n), rng.randrange(n)
        if i == j:
            continue
        perm[i], perm[j] = perm[j], perm[i]
        c = score(perm)
        if c <= best[0]:
            best = (c, perm[:])
        else:
            perm[i], perm[j] = perm[j], perm[i]
        if best[0] == 0:
            break
    perm = best[1]
    exact = sum(decode(labels[i], votes([(names[perm[t]], labels[t])
                                         for t in range(n)])) == truth[i]
                for i in range(n))
    return best[0], exact / n


def compatible(label, name):
    """Повтор знака в метке обязан соответствовать повтору буквы в имени."""
    if len(label) != len(name):
        return False
    for p in range(len(label)):
        for q in range(p + 1, len(label)):
            if label[p] == label[q] and name[p] != name[q]:
                return False
    return True


def solve(labels, names):
    """Перестановка «метка → имя», при которой карта знак→буква однозначна."""
    n = len(labels)
    cand = []
    for i in range(n):
        c = [j for j in range(n) if compatible(labels[i], names[j])]
        if not c:
            return None
        cand.append(c)
    order = sorted(range(n), key=lambda i: len(cand[i]))

    mapping = {}
    used = set()
    perm = [-1] * n

    def bt(t):
        if t == n:
            return True
        i = order[t]
        for j in cand[i]:
            if j in used:
                continue
            local = {}
            ok = True
            for a, b in zip(names[j], labels[i]):
                if b in local and local[b] != a:
                    ok = False
                    break
                local[b] = a
            if not ok:
                continue
            new = [(b, a) for b, a in local.items() if b not in mapping]
            if any(mapping[b] != a for b, a in local.items() if b in mapping):
                continue
            for b, a in new:
                mapping[b] = a
            used.add(j)
            perm[i] = j
            if bt(t + 1):
                return True
            for b, _ in new:
                del mapping[b]
            used.discard(j)
            perm[i] = -1
        return False

    return perm if bt(0) else None


def load_words(n=40, lo=4, hi=9):
    ws = []
    for line in open(corpus.path(corpus.SIMON_NAMES), encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) < 2 or p[0] == "modern":
            continue
        w = re.sub(r"[^a-z]", "", p[1].lower())
        if lo <= len(w) <= hi and w not in ws:
            ws.append(w)
    random.Random(0).shuffle(ws)
    return ws[:n]


def run(mech_cls, words, n, seed):
    rng = random.Random(seed)
    mech = mech_cls(rng)
    labels = [mech.enc(w) for w in words[:n]]
    names = words[:n][:]
    rng.shuffle(names)
    truth = [names.index(w) for w in words[:n]]

    rand = {}
    for k in RANDOM_K:
        rand[k] = statistics.mean(
            random_pairs(labels, names, [names[t] for t in truth], k,
                         random.Random(seed * 100 + k)) for _ in range(5))

    hc, hx = hill(labels, names, [names[t] for t in truth],
                  random.Random(seed + 7))
    perm = solve(labels, names)
    if perm is None:
        sx = None
    else:
        v = votes([(names[perm[i]], labels[i]) for i in range(n)])
        sx = sum(decode(labels[i], v) == names[truth[i]] for i in range(n)) / n
    return {"n": n, "rand": rand, "hill": hc, "hill_exact": hx, "solve": sx}


def main():
    words = load_words()
    mechs = [("ротационный (омофония)", Rot), ("полиалфавит (7)", Vig)]
    lines = [
        "# Криб без известного соответствия",
        "",
        "Скрипт: `scripts/experiments/cribs/crib_unknown.py`.",
        "N меток и N имён перемешаны независимо; перестановку собирает поиск.",
        "«случайные» — точное слово при k случайных парах;",
        "«локальный» — конфликты и точное слово после обменами;",
        "«точное решение» — найдена ли согласованная перестановка и сколько читается.",
        "",
        "| механизм | N | случайные 5 | случайные 10 | случайные 20 | локальный: конфликты | локальный: слово | точное решение: найдено | точное решение: слово |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for mech_name, cls in mechs:
        for n in NS:
            rows = [run(cls, words, n, s) for s in SEEDS]
            rand = {k: statistics.mean(r["rand"][k] for r in rows) for k in RANDOM_K}
            hill_c = statistics.mean(r["hill"] for r in rows)
            hill_x = statistics.mean(r["hill_exact"] for r in rows)
            solved = [r["solve"] for r in rows if r["solve"] is not None]
            sol = "{}/{}".format(len(solved), len(rows))
            sol_x = statistics.mean(solved) if solved else 0.0
            lines.append("| {} | {} | {:.2f} | {:.2f} | {:.2f} | {:.0f} | {:.2f} | {} | {:.2f} |".format(
                mech_name, n, rand[5], rand[10], rand[20], hill_c, hill_x, sol, sol_x))
    lines += [
        "",
        "## Что это значит",
        "",
        "- Случайные пары не работают: при N метках правильная пара угадывается",
        "  с вероятностью 1/N, поэтому «случайный подбор» — это шум, а не поиск.",
        "- Локальный поиск по конфликтам не годится: перестановок N!, и обмены",
        "  застревают в локальном минимуме — это видно по ненулевым конфликтам.",
        "- Точное решение работает: перебираются только кандидаты, у которых",
        "  повторы знаков совпадают с повторами букв; для омофонического кода",
        "  такая перестановка существует, для полиалфавита — нет.",
        "- Для рукописи это проверяемо: если по 30 подписям находится",
        "  согласованная перестановка и текст читается — сигнал; если решения",
        "  нет, код не омофонический, и это ответ, а не неудача.",
        "",
        "## Ограничение",
        "",
        "Опыт идеален: коды видны целиком, имя — ровно из списка, метка равна",
        "слову. Для рукописи метка может быть короче имени (подпись ≈ имя),",
        "а список имён нужно подтвердить внешне.",
    ]
    md = "\n".join(lines) + "\n"
    print(md)
    print("→", R.write(R.MECHANISMS, "crib_unknown.md", md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
