"""Проверка механизма по базису: восемь мер против канона и травника.

Вход — файл с текстом (слова через пробел) либо stdin.
Печатает меры, относительное отклонение от канона EVA и вердикт по коридору ядра.

Запуск: ./run -m scripts.tools.mechanism_check путь/к/файлу.txt
"""
import sys

from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else None
    raw = open(path, encoding="utf-8", errors="replace").read() if path else sys.stdin.read()
    toks = [w for w in raw.split() if w]
    m = M.metrics(toks)
    print(f"слов: {len(toks)}")
    print(f"{'мера':10s} {'значение':>9s} {'канон':>8s} {'откл':>7s}   коридор ядра")
    for k in ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary"):
        band = C.CORE_BAND.get(k)
        if band:
            lo, hi = band
            mark = "ок" if lo <= m[k] <= hi else "НЕТ"
            tail = f"{lo:6.2f}-{hi:6.2f} {mark}"
        else:
            tail = "(не входит в приёмку)"
        print(f"{k:10s} {m[k]:9.3f} {C.EVA[k]:8.3f} {T.dev(m[k], k):+7.0%}   {tail}")
    r = T.check(toks)
    print("вердикт:", "в коридоре ядра" if r["ok"] else "вне ядра: " + ", ".join(r["failed"]))


if __name__ == "__main__":
    main()
