#!/usr/bin/env python3
"""Сравнение рукописи с корпусами при равном объёме (30 000 токенов).

Единственная точка, где строится таблица сравнения: загрузка через lib/corpus.py,
нормализация и метрики через lib/metrics.py. Раньше такие таблицы собирались
вручную и расходились по типам на 29%.

Запуск: python3 scripts/analysis/numbers/compare.py [N]
"""
import os, sys
_SCRIPTS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(_SCRIPTS, "lib"))
import metrics as C, corpus
import corpus

FILES = [("Martino (изд.)", "data/martino_clean.txt"), ("Frati (венец.)", "data/frati.txt"),
         ("Данте", "data/dante.txt"), ("Окситан", "data/occit.txt"),
         ("Cucina", "data/cucina.txt"), ("Сумма совершенства", "data/summa_perfectionis.txt"),
         ("Цезарь", "data/latin.txt"), ("Tractatus", "data/tractatus.txt"),
         ("medit", "data/medit.txt"), ("medlat", "data/medlat.txt"),
         ("Плиний", "data/pliny.txt"), ("EMLAP", "data/emlap.txt"),
         ("Суржик", "data/surzhyk.txt")]

def main(n=30000):
    rows = [("**Рукопись Войнича**", C.metrics(corpus.sample(corpus.manuscript(), n)))]
    base = rows[0][1]["within"]
    for name, f in FILES:
        p = corpus.path(f)
        if not os.path.exists(p):
            continue
        toks = corpus.sample(corpus.file(p), n)
        rows.append((name, C.metrics(toks)))
    print("| корпус | типы | гапакс | длина | h2 | продолж. | топ-10 | внутри | стык | внутри/рук. |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for name, m in rows:
        print("| %s | %d | %.1f%% | %.2f | %.2f | %.2f | %.1f%% | %.2f | %.3f | %.2f× |" % (
            name, m["types"], m["hapax"], m["length"], m["h2"], m["succ"], m["top10"],
            m["within"], m["boundary"], m["within"] / base))

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 30000)
