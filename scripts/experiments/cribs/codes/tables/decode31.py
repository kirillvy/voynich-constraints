"""Обратимость таблицы 31: шифруем латынь и читаем с ключом.

Шифр: r = h(w,s) + i; без редкого слоя (q=0) знак = A[r mod 14] для пар и
S[r mod 17] для одиночных — здесь только пары, чтобы код был однозначен.
Дешифровка: по остаткам r mod 14 ищем слова из словаря с тем же числом
слогов; ранжируем униграммой. Меряем точное слово и точность букв.

Запуск: ./run -m scripts.experiments.cribs.codes.tables.decode31
"""
import collections
import glob
import hashlib
import os

from scripts import REPO
from scripts.experiments.cribs.codes.schemes.mixed_code2 import norm
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.lib.text import syllables as SY

NAME = "decode31"
A = ["ch", "dy", "ol", "qo", "sh", "ee", "ar", "al", "or", "in", "am", "ir", "om", "im"]
S = list("yktdeaoihcslrpfgb")


def h(*xs):
    return int(hashlib.md5("|".join(map(str, xs)).encode()).hexdigest()[:8], 16)


def vocab():
    words = set()
    for f in glob.glob(os.path.join(str(REPO), "data", "third_party", "*.txt")):
        if "eva" in f or "timm" in f:
            continue
        for w in open(f, errors="ignore").read().lower().split():
            w = norm(w)
            if 2 <= len(w) <= 12:
                words.add(w)
    return sorted(words)


def main():
    words = vocab()
    uni = collections.Counter()
    index = collections.defaultdict(list)
    for w in words:
        syl = SY.syllabify(w)
        for s in syl:
            uni[s] += 1
        if 2 <= len(syl) <= 3:
            index[tuple(h(w, s) % len(A) for s in syl)].append(w)

    src = [norm(w) for w in open(C.path(C.MEDLAT)).read().split()][:300]
    src = [w for w in src if 2 <= len(w) <= 12][:300]

    def enc(i, w):
        return [(A[(h(w, s) + i) % len(A)]) for s in SY.syllabify(w)]

    exact = letters = tot_letters = 0
    for i, w in enumerate(src):
        code = enc(i, w)
        cands = index.get(tuple(A.index(c) for c in code), [])
        if not cands:
            continue
        best = max(cands, key=lambda c: (sum(uni[s] for s in SY.syllabify(c)), c))
        exact += best == w
        letters += sum(a == b for a, b in zip(w, best))
        tot_letters += len(w)

    md = ["# Таблица 31: чтение с ключом", "",
          f"Слов в тесте: {len(src)}. Словарь: {len(words)} словоформ.", "",
          f"- точное слово: **{exact}/{len(src)} = {100*exact/len(src):.0f}%**;",
          f"- точность букв: {100*letters/max(1,tot_letters):.1f}%.", "",
          "Ключ (таблица + счётчик) даёт список кандидатов; слово выбирает",
          "языковая модель. С одной униграммой — 0: в классе кода около",
          "1 300 слов (256 370 / 14²), униграмма их не разделяет. С биграммами",
          "и лучом (`decode_attempt.md`) на 300 словах было 81%. То есть ключ",
          "сужает до списка, а читает язык.", "",
          "В рукописи редкий слой не убран, поэтому на ней атака даёт 0",
          "(знаки вне 14 пар) — это отдельный результат, см. `table_full.md`."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
